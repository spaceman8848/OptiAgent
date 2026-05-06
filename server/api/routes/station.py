"""Station management API routes."""
import logging
from typing import List, Optional

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

from server.station_manager.capability_checker import get_capability_checker
from server.station_manager.lock_manager import get_lock_manager
from server.station_manager.registry import get_registry
from shared.models.station_info import StationInfo, StationStatus, InstrumentInfo

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/stations", tags=["stations"])

_registry = get_registry()
_lock_manager = get_lock_manager()
_capability_checker = get_capability_checker()


class RegisterStationRequest(BaseModel):
    station_id: str
    hostname: str
    ip: str = "127.0.0.1"
    location: str = ""
    capabilities: List[str] = []
    instruments: List[dict] = []
    port: int = 8001
    status: str = "online"


class LockRequest(BaseModel):
    user_id: str


@router.get("", response_model=List[dict])
async def list_stations(
    status: Optional[str] = Query(None, description="Filter by status"),
    capability: Optional[str] = Query(None, description="Filter by capability"),
):
    """List all registered stations."""
    stations = _registry.list_stations()

    if status:
        stations = [s for s in stations if s.status.value == status]
    if capability:
        stations = [s for s in stations if capability in s.capabilities]

    return [s.model_dump() for s in stations]


@router.get("/{station_id}")
async def get_station(station_id: str):
    """Get station details by ID."""
    station = _registry.get_station(station_id)
    if not station:
        raise HTTPException(status_code=404, detail=f"Station '{station_id}' not found")
    lock_holder = _lock_manager.get_lock_holder(station_id)
    data = station.model_dump()
    data["lock_holder"] = lock_holder
    return data


@router.post("/register", status_code=201)
async def register_station(req: RegisterStationRequest):
    """Station self-registration endpoint."""
    instruments = []
    for instr in req.instruments:
        if isinstance(instr, dict):
            try:
                instruments.append(InstrumentInfo(**instr))
            except Exception as e:
                logger.warning(f"[StationRoute] Invalid instrument data: {e}")

    station = StationInfo(
        station_id=req.station_id,
        hostname=req.hostname,
        ip=req.ip,
        location=req.location,
        capabilities=req.capabilities,
        instruments=instruments,
        port=req.port,
        status=StationStatus.ONLINE,
    )
    _registry.register(station)
    logger.info(f"[StationRoute] Registered station: {req.station_id}")
    return {"status": "registered", "station_id": req.station_id}


@router.delete("/{station_id}")
async def deregister_station(station_id: str):
    """Deregister a station."""
    success = _registry.deregister(station_id)
    if not success:
        raise HTTPException(status_code=404, detail=f"Station '{station_id}' not found")
    return {"status": "deregistered", "station_id": station_id}


@router.post("/{station_id}/heartbeat")
async def station_heartbeat(station_id: str):
    """Receive heartbeat from a station."""
    success = _registry.update_heartbeat(station_id)
    if not success:
        raise HTTPException(status_code=404, detail=f"Station '{station_id}' not found")
    return {"status": "ok", "station_id": station_id}


@router.get("/{station_id}/capabilities")
async def get_station_capabilities(station_id: str):
    """Get capabilities for a specific station."""
    station = _registry.get_station(station_id)
    if not station:
        raise HTTPException(status_code=404, detail=f"Station '{station_id}' not found")
    return {
        "station_id": station_id,
        "capabilities": station.capabilities,
        "instruments": [i.model_dump() for i in station.instruments],
    }


@router.post("/{station_id}/lock")
async def acquire_lock(station_id: str, req: LockRequest):
    """Acquire exclusive lock on a station."""
    station = _registry.get_station(station_id)
    if not station:
        raise HTTPException(status_code=404, detail=f"Station '{station_id}' not found")
    if station.status == StationStatus.OFFLINE:
        raise HTTPException(status_code=409, detail="Station is offline")

    success = _lock_manager.acquire_lock(station_id, req.user_id)
    if not success:
        holder = _lock_manager.get_lock_holder(station_id)
        raise HTTPException(
            status_code=409,
            detail=f"Station is locked by user '{holder}'",
        )

    _registry.set_current_user(station_id, req.user_id)
    return {"status": "locked", "station_id": station_id, "user_id": req.user_id}


@router.delete("/{station_id}/lock")
async def release_lock(station_id: str, user_id: str = Query(...)):
    """Release lock on a station."""
    success = _lock_manager.release_lock(station_id, user_id)
    if not success:
        raise HTTPException(
            status_code=409,
            detail="Cannot release lock — not held or held by another user",
        )
    _registry.set_current_user(station_id, None)
    return {"status": "released", "station_id": station_id}


@router.get("/{station_id}/locks")
async def get_all_locks():
    """List all active locks."""
    return _lock_manager.list_locks()
