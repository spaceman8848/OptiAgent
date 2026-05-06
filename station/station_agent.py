"""Station Agent — lightweight FastAPI service running on each test station."""
import asyncio
import json
import logging
import os
import subprocess
import threading
import time
from contextlib import asynccontextmanager
from typing import Any, Dict, List, Optional

import httpx
import yaml
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, BackgroundTasks, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from station.core.resource_manager import ResourceManager
from station.skill_registry import SkillRegistry

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ─── Config ─────────────────────────────────────────────────────────────────

CONFIG_PATH = os.environ.get(
    "STATION_CONFIG",
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "station_config.yaml"),
)


def load_config(path: str) -> Dict:
    try:
        with open(path) as f:
            return yaml.safe_load(f) or {}
    except Exception as e:
        logger.warning(f"Config load failed: {e}, using defaults")
        return {
            "station_id": os.environ.get("STATION_ID", "STATION-PC-A"),
            "hostname": "localhost",
            "ip": "127.0.0.1",
            "location": "Unknown",
            "server_url": os.environ.get("SERVER_URL", "http://localhost:8000"),
            "port": 8001,
            "simulation_mode": True,
        }


config = load_config(CONFIG_PATH)

# Apply env overrides
if os.environ.get("STATION_ID"):
    config["station_id"] = os.environ["STATION_ID"]
if os.environ.get("SERVER_URL"):
    config["server_url"] = os.environ["SERVER_URL"]

# ─── Global State ────────────────────────────────────────────────────────────

resource_manager: Optional[ResourceManager] = None
skill_registry: Optional[SkillRegistry] = None
_current_execution: Optional[Dict] = None
_execution_lock = threading.Lock()
_ws_clients: List[WebSocket] = []

# ─── Lifespan ────────────────────────────────────────────────────────────────


@asynccontextmanager
async def lifespan(app: FastAPI):
    global resource_manager, skill_registry
    logger.info(f"[StationAgent] Starting station: {config['station_id']}")

    resource_manager = ResourceManager(
        config_path=CONFIG_PATH,
        simulation_mode=config.get("simulation_mode", True),
    )
    resource_manager.initialize()

    skill_registry = SkillRegistry(resource_manager=resource_manager)
    n = skill_registry.auto_discover()
    logger.info(f"[StationAgent] Registered {n} skills")

    # Register with central server
    asyncio.create_task(_register_with_server())
    # Start heartbeat
    asyncio.create_task(_heartbeat_loop())

    yield

    logger.info("[StationAgent] Shutting down...")
    if resource_manager:
        resource_manager.cleanup()


app = FastAPI(
    title=f"OptiAgent Station — {config.get('station_id', 'STATION')}",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─── Pydantic Models ─────────────────────────────────────────────────────────


class SkillExecuteRequest(BaseModel):
    skill_name: str
    params: Dict[str, Any] = {}
    session_id: Optional[str] = None


class SuiteExecuteRequest(BaseModel):
    suite_name: str
    variables: Dict[str, str] = {}
    session_id: Optional[str] = None


# ─── Background Helpers ──────────────────────────────────────────────────────


async def _register_with_server():
    """Register this station with the central server."""
    server_url = config.get("server_url", "http://localhost:8000")
    capabilities = []
    for instr in config.get("instruments", []):
        capabilities.extend(instr.get("capabilities", []))
    for iface in config.get("module_interfaces", []):
        capabilities.extend(iface.get("capabilities", []))

    payload = {
        "station_id": config["station_id"],
        "hostname": config.get("hostname", "localhost"),
        "ip": config.get("ip", "127.0.0.1"),
        "location": config.get("location", ""),
        "capabilities": list(set(capabilities)),
        "instruments": config.get("instruments", []),
        "port": config.get("port", 8001),
        "status": "online",
    }
    await asyncio.sleep(2)  # Let server start
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.post(f"{server_url}/api/stations/register", json=payload)
            if resp.status_code in (200, 201):
                logger.info(f"[StationAgent] Registered with server at {server_url}")
            else:
                logger.warning(f"[StationAgent] Registration returned {resp.status_code}")
    except Exception as e:
        logger.warning(f"[StationAgent] Failed to register with server: {e}")


async def _heartbeat_loop():
    """Send heartbeat to central server every 30s."""
    server_url = config.get("server_url", "http://localhost:8000")
    station_id = config["station_id"]
    while True:
        await asyncio.sleep(30)
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                await client.post(f"{server_url}/api/stations/{station_id}/heartbeat")
        except Exception:
            pass  # Silently ignore heartbeat failures


async def _broadcast_progress(msg: Dict):
    """Send progress message to all connected WebSocket clients."""
    dead = []
    for ws in list(_ws_clients):
        try:
            await ws.send_json(msg)
        except Exception:
            dead.append(ws)
    for ws in dead:
        _ws_clients.remove(ws)


def _run_skill_in_thread(skill_name: str, params: Dict, session_id: str):
    """Run a skill in a background thread, streaming progress via WebSocket."""
    global _current_execution

    with _execution_lock:
        _current_execution = {
            "type": "skill",
            "name": skill_name,
            "status": "running",
            "session_id": session_id,
            "start_time": time.time(),
            "result": None,
        }

    # Notify start
    asyncio.run_coroutine_threadsafe(
        _broadcast_progress({
            "type": "progress",
            "data": {"skill": skill_name, "status": "started", "session_id": session_id},
        }),
        _get_event_loop(),
    )

    try:
        skill = skill_registry.get_skill(skill_name)
        if skill is None:
            raise ValueError(f"Skill '{skill_name}' not found")
        result = skill.run(session_id=session_id, **params)
        result_dict = result.model_dump()

        with _execution_lock:
            _current_execution["status"] = "done"
            _current_execution["result"] = result_dict

        asyncio.run_coroutine_threadsafe(
            _broadcast_progress({
                "type": "result",
                "data": result_dict,
            }),
            _get_event_loop(),
        )
    except Exception as e:
        logger.exception(f"[StationAgent] Skill execution error: {e}")
        with _execution_lock:
            _current_execution["status"] = "error"
            _current_execution["error"] = str(e)
        asyncio.run_coroutine_threadsafe(
            _broadcast_progress({
                "type": "error",
                "data": {"skill": skill_name, "error": str(e)},
            }),
            _get_event_loop(),
        )


_loop = None


def _get_event_loop():
    global _loop
    if _loop is None:
        try:
            _loop = asyncio.get_event_loop()
        except RuntimeError:
            _loop = asyncio.new_event_loop()
    return _loop


# ─── Routes ──────────────────────────────────────────────────────────────────


@app.get("/health")
async def health():
    return {
        "station_id": config["station_id"],
        "status": "online",
        "simulation_mode": config.get("simulation_mode", True),
        "skills_registered": len(skill_registry.list_skills()) if skill_registry else 0,
    }


@app.get("/capabilities")
async def get_capabilities():
    skills_info = skill_registry.get_skill_info() if skill_registry else []
    instruments = config.get("instruments", [])
    capabilities = []
    for instr in instruments:
        capabilities.extend(instr.get("capabilities", []))
    return {
        "station_id": config["station_id"],
        "capabilities": list(set(capabilities)),
        "skills": skills_info,
        "instruments": instruments,
    }


@app.get("/status")
async def get_status():
    with _execution_lock:
        current = dict(_current_execution) if _current_execution else None
    return {
        "station_id": config["station_id"],
        "busy": current is not None and current.get("status") == "running",
        "current_execution": current,
    }


@app.post("/execute/skill")
async def execute_skill(req: SkillExecuteRequest, background_tasks: BackgroundTasks):
    global _current_execution

    with _execution_lock:
        if _current_execution and _current_execution.get("status") == "running":
            raise HTTPException(status_code=409, detail="Station is busy with another execution")

    if skill_registry is None or skill_registry.get_skill(req.skill_name) is None:
        raise HTTPException(status_code=404, detail=f"Skill '{req.skill_name}' not found")

    session_id = req.session_id or f"session-{int(time.time())}"
    t = threading.Thread(
        target=_run_skill_in_thread,
        args=(req.skill_name, req.params, session_id),
        daemon=True,
    )
    t.start()

    return {"status": "started", "skill": req.skill_name, "session_id": session_id}


@app.post("/execute/suite")
async def execute_suite(req: SuiteExecuteRequest, background_tasks: BackgroundTasks):
    """Execute a Robot Framework test suite."""
    with _execution_lock:
        if _current_execution and _current_execution.get("status") == "running":
            raise HTTPException(status_code=409, detail="Station is busy")

    suites_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "suites")
    suite_file = os.path.join(suites_dir, f"{req.suite_name}.robot")
    if not os.path.exists(suite_file):
        # Check generated suites
        suite_file = os.path.join(suites_dir, "generated", f"{req.suite_name}.robot")
        if not os.path.exists(suite_file):
            raise HTTPException(status_code=404, detail=f"Suite '{req.suite_name}' not found")

    session_id = req.session_id or f"session-{int(time.time())}"

    def _run_suite():
        global _current_execution
        with _execution_lock:
            _current_execution = {
                "type": "suite",
                "name": req.suite_name,
                "status": "running",
                "session_id": session_id,
                "start_time": time.time(),
            }
        try:
            cmd = ["python", "-m", "robot"]
            for k, v in req.variables.items():
                cmd.extend(["--variable", f"{k}:{v}"])
            cmd.append(suite_file)
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=14400)
            status = "done" if result.returncode == 0 else "failed"
            with _execution_lock:
                _current_execution["status"] = status
                _current_execution["returncode"] = result.returncode
        except Exception as e:
            with _execution_lock:
                _current_execution["status"] = "error"
                _current_execution["error"] = str(e)

    t = threading.Thread(target=_run_suite, daemon=True)
    t.start()

    return {"status": "started", "suite": req.suite_name, "session_id": session_id}


@app.post("/abort")
async def abort_execution():
    global _current_execution
    with _execution_lock:
        if _current_execution and _current_execution.get("status") == "running":
            _current_execution["status"] = "aborted"
            return {"status": "aborted"}
    return {"status": "nothing_running"}


@app.websocket("/ws/progress")
async def ws_progress(ws: WebSocket):
    """WebSocket endpoint for real-time progress streaming."""
    await ws.accept()
    _ws_clients.append(ws)
    logger.info(f"[StationAgent] WebSocket client connected, total={len(_ws_clients)}")
    try:
        # Send current status on connect
        with _execution_lock:
            current = dict(_current_execution) if _current_execution else None
        await ws.send_json({"type": "connected", "data": {"current_execution": current}})

        while True:
            # Keep connection alive, wait for client ping
            try:
                data = await asyncio.wait_for(ws.receive_text(), timeout=30.0)
                if data == "ping":
                    await ws.send_json({"type": "pong"})
            except asyncio.TimeoutError:
                await ws.send_json({"type": "heartbeat"})
    except WebSocketDisconnect:
        logger.info("[StationAgent] WebSocket client disconnected")
    finally:
        if ws in _ws_clients:
            _ws_clients.remove(ws)
