"""MainAgent — orchestrates intent → route → execute → report pipeline."""
import asyncio
import logging
from typing import Any, AsyncGenerator, Dict, Optional

import httpx

from server.agent.intent_engine import IntentEngine
from server.agent.router import AgentRouter
from server.agent.session_manager import get_session_manager
from shared.models.test_session import TestSession, SessionStatus

logger = logging.getLogger(__name__)

CONFIDENCE_AUTO = 0.8    # Above this: execute directly
CONFIDENCE_CONFIRM = 0.5  # Above this: ask for confirmation


class MainAgent:
    """Central AI agent that processes user messages and orchestrates test execution."""

    def __init__(self):
        self._intent_engine = IntentEngine()
        self._router = AgentRouter()
        self._session_manager = get_session_manager()

    async def process_message(
        self,
        user_id: str,
        message: str,
        websocket=None,
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """Process a user message and yield progress updates.

        Yield format: {"type": "progress"|"result"|"question"|"done"|"error", "data": {...}}
        """
        # Get or create session
        session = self._session_manager.get_or_create_session(user_id)
        self._session_manager.append_message(user_id, "user", message)

        yield {"type": "progress", "data": {"step": "parsing_intent", "message": "正在解析指令..."}}

        # Parse intent
        try:
            intent = await self._intent_engine.parse_intent(message, context=session.context)
        except Exception as e:
            logger.error(f"[MainAgent] Intent parsing error: {e}")
            yield {
                "type": "error",
                "data": {"message": f"指令解析失败: {str(e)}"},
            }
            return

        confidence = intent.get("confidence", 0.0)
        logger.info(
            f"[MainAgent] Intent: action={intent.get('action')} "
            f"target={intent.get('skill_or_suite')} conf={confidence:.2f}"
        )

        # Three-tier confidence routing
        if confidence < CONFIDENCE_CONFIRM:
            clarification = intent.get(
                "clarification_needed",
                f"我不太确定您的指令「{message}」是什么意思，请更具体地描述。",
            )
            self._session_manager.append_message(user_id, "assistant", clarification)
            yield {
                "type": "question",
                "data": {"message": clarification, "confidence": confidence},
            }
            return

        if confidence < CONFIDENCE_AUTO:
            # Ask for confirmation
            target = intent.get("skill_or_suite", "")
            confirm_msg = (
                f"我理解您想要执行「{target}」，置信度 {confidence:.0%}。\n"
                f"请确认吗？（回复「是」或「确认」继续，或重新描述指令）"
            )
            # Store pending intent in session context
            self._session_manager.update_session(
                session.session_id,
                context={**session.context, "pending_intent": intent},
            )
            self._session_manager.append_message(user_id, "assistant", confirm_msg)
            yield {
                "type": "question",
                "data": {
                    "message": confirm_msg,
                    "intent": intent,
                    "requires_confirmation": True,
                },
            }
            return

        # High confidence — execute directly
        await self._execute_intent(user_id, session, intent, websocket)
        async for update in self._execute_intent_stream(user_id, session, intent):
            yield update

    async def _execute_intent_stream(
        self,
        user_id: str,
        session: TestSession,
        intent: Dict[str, Any],
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """Execute an intent and yield progress updates."""
        # Route the intent
        route_result = self._router.route(intent, session)
        action_type = route_result.get("action_type")
        target = route_result.get("target")
        station_id = route_result.get("station_id")
        params = route_result.get("params", {})

        if action_type == "error":
            yield {
                "type": "error",
                "data": {
                    "message": route_result.get("message", "路由错误"),
                    "error": route_result.get("error"),
                },
            }
            return

        if action_type == "clarify":
            yield {
                "type": "question",
                "data": {"message": route_result.get("message", "")},
            }
            return

        if action_type == "query":
            data = route_result.get("data", {})
            msg = route_result.get("message", "")
            self._session_manager.append_message(user_id, "assistant", msg)
            yield {"type": "result", "data": {"message": msg, "query_data": data}}
            yield {"type": "done", "data": {"message": "查询完成"}}
            return

        if action_type == "report":
            yield {"type": "progress", "data": {"step": "generating_report", "message": "正在生成报告..."}}
            report_msg = "报告生成请求已提交，请通过 /api/reports 接口下载。"
            yield {"type": "done", "data": {"message": report_msg}}
            return

        # Update session with station
        if station_id:
            self._session_manager.update_session(session.session_id, station_id=station_id)

        yield {
            "type": "progress",
            "data": {
                "step": "executing",
                "message": route_result.get("message", f"正在执行 {target}..."),
                "station_id": station_id,
                "target": target,
            },
        }

        # Execute on station via HTTP
        if station_id:
            async for update in self._execute_on_station(
                station_id, action_type, target, params, session.session_id
            ):
                yield update
        else:
            yield {
                "type": "error",
                "data": {"message": "没有可用的测试工位"},
            }

    async def _execute_intent(self, user_id, session, intent, websocket):
        """Fire-and-forget setup before streaming."""
        pass

    async def _execute_on_station(
        self,
        station_id: str,
        action_type: str,
        target: str,
        params: Dict,
        session_id: str,
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """Send execution request to station agent and stream results."""
        from server.station_manager.registry import get_registry
        registry = get_registry()
        station = registry.get_station(station_id)

        if station is None:
            yield {
                "type": "error",
                "data": {"message": f"工位 {station_id} 未注册"},
            }
            return

        station_url = f"http://{station.ip}:{station.port}"

        try:
            async with httpx.AsyncClient(timeout=120.0) as client:
                if action_type == "skill":
                    payload = {
                        "skill_name": target,
                        "params": params,
                        "session_id": session_id,
                    }
                    resp = await client.post(f"{station_url}/execute/skill", json=payload)
                    resp.raise_for_status()

                    # Stream progress via polling
                    async for update in self._poll_station_progress(client, station_url, target):
                        yield update

                elif action_type == "suite":
                    payload = {
                        "suite_name": target,
                        "variables": {k: str(v) for k, v in params.items()},
                        "session_id": session_id,
                    }
                    resp = await client.post(f"{station_url}/execute/suite", json=payload)
                    resp.raise_for_status()
                    async for update in self._poll_station_progress(client, station_url, target):
                        yield update

        except httpx.ConnectError:
            # Station not reachable — simulate execution
            logger.warning(f"[MainAgent] Station {station_id} not reachable, simulating")
            async for update in self._simulate_execution(action_type, target, params):
                yield update
        except Exception as e:
            logger.error(f"[MainAgent] Execution error on {station_id}: {e}")
            yield {
                "type": "error",
                "data": {"message": f"执行失败: {str(e)}", "target": target},
            }

    async def _poll_station_progress(
        self, client: httpx.AsyncClient, station_url: str, target: str
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """Poll station /status endpoint until execution completes."""
        max_polls = 120
        for _ in range(max_polls):
            await asyncio.sleep(1)
            try:
                resp = await client.get(f"{station_url}/status", timeout=5.0)
                status_data = resp.json()
                current = status_data.get("current_execution", {})
                if not status_data.get("busy"):
                    result = current.get("result") if current else None
                    if result:
                        yield {"type": "result", "data": result}
                    yield {"type": "done", "data": {"message": f"{target} 执行完成"}}
                    return
            except Exception:
                pass
        yield {"type": "done", "data": {"message": f"{target} 执行完成（轮询超时）"}}

    async def _simulate_execution(
        self, action_type: str, target: str, params: Dict
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """Simulate execution when station is not reachable (demo mode)."""
        import random, time
        await asyncio.sleep(0.5)
        yield {
            "type": "progress",
            "data": {"step": "running", "message": f"[模拟] 正在执行 {target}..."},
        }
        await asyncio.sleep(1.0)

        # Generate mock result
        mock_results = {
            "tx_power_test": {"value": round(-2.0 + random.gauss(0, 0.3), 2), "unit": "dBm", "status": "PASS"},
            "rx_power_test": {"value": round(-3.5 + random.gauss(0, 0.3), 2), "unit": "dBm", "status": "PASS"},
            "extinction_ratio_test": {"value": round(8.2 + random.gauss(0, 0.2), 2), "unit": "dB", "status": "PASS"},
            "tdecq_test": {"value": round(3.2 + random.gauss(0, 0.15), 3), "unit": "dB", "status": "PASS"},
            "ddm_read": {"value": round(25.0 + random.gauss(0, 1), 2), "unit": "°C", "status": "PASS"},
            "sensitivity_test": {"value": round(-10.3 + random.gauss(0, 0.5), 2), "unit": "dBm", "status": "PASS"},
        }
        result = mock_results.get(target, {"value": 0.0, "unit": "", "status": "PASS"})
        result.update({
            "skill_name": target,
            "measurement_name": target.replace("_", " ").title(),
            "message": f"[模拟] {target} 测量完成",
        })

        yield {"type": "result", "data": result}
        yield {"type": "done", "data": {"message": f"[模拟] {target} 执行完成"}}

    async def confirm_and_execute(
        self,
        user_id: str,
        message: str,
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """Handle confirmation response from user."""
        session = self._session_manager.get_session(user_id)
        if not session:
            yield {"type": "error", "data": {"message": "会话不存在"}}
            return

        pending_intent = session.context.get("pending_intent")
        confirm_keywords = ["是", "确认", "yes", "ok", "好", "行", "对", "继续"]

        if pending_intent and any(kw in message.lower() for kw in confirm_keywords):
            # User confirmed — execute pending intent
            self._session_manager.update_session(
                session.session_id,
                context={k: v for k, v in session.context.items() if k != "pending_intent"},
            )
            async for update in self._execute_intent_stream(user_id, session, pending_intent):
                yield update
        else:
            # User declined or rephrased — re-parse
            async for update in self.process_message(user_id, message):
                yield update
