"""AgentRouter — routes parsed intents to appropriate actions."""
import logging
from typing import Any, Dict, Optional

from server.station_manager.capability_checker import get_capability_checker
from server.station_manager.registry import get_registry
from shared.models.test_session import TestSession

logger = logging.getLogger(__name__)

# Map skill names to the capabilities they require
SKILL_CAPABILITY_MAP: Dict[str, str] = {
    "tx_power_test": "tx_power_test",
    "rx_power_test": "rx_power_test",
    "extinction_ratio_test": "extinction_ratio_test",
    "tdecq_test": "tdecq_test",
    "eye_diagram_test": "eye_diagram_test",
    "oma_test": "oma_test",
    "sensitivity_test": "sensitivity_test",
    "ber_test": "ber_test",
    "voltage_test": "ddm_read",
    "current_test": "ddm_read",
    "power_consumption_test": "ddm_read",
    "module_info_read": "module_info_read",
    "ddm_read": "ddm_read",
    "register_read": "register_read",
    "register_write": "register_write",
    "set_temperature": "set_temperature",
    "wait_temperature_stable": "wait_temperature_stable",
}

SUITE_CAPABILITY_MAP: Dict[str, list] = {
    "temp_optical": ["tx_power_test", "rx_power_test", "set_temperature"],
    "temp_electrical": ["ddm_read", "set_temperature"],
    "temp_full": ["tx_power_test", "rx_power_test", "ddm_read", "set_temperature"],
    "sensitivity_sweep": ["sensitivity_test"],
    "power_sweep": ["tx_power_test", "extinction_ratio_test"],
    "burn_in": ["ddm_read"],
}


class AgentRouter:
    """Routes intents to appropriate station actions."""

    def __init__(self, registry=None, capability_checker=None):
        self._registry = registry or get_registry()
        self._checker = capability_checker or get_capability_checker()

    def route(self, intent: Dict[str, Any], session: TestSession) -> Dict[str, Any]:
        """Route an intent to an action dict.

        Returns:
            {
                "action_type": "skill" | "suite" | "query" | "report" | "clarify",
                "target": skill/suite name,
                "params": {...},
                "station_id": selected station ID,
                "message": human-readable description,
                "error": error message if routing failed,
            }
        """
        action = intent.get("action", "unclear")
        intent_type = intent.get("type", "unclear")
        target = intent.get("skill_or_suite")
        params = intent.get("params", {})
        confidence = intent.get("confidence", 0.0)

        if action == "unclear" or confidence < 0.3:
            return {
                "action_type": "clarify",
                "target": None,
                "params": {},
                "station_id": None,
                "message": intent.get(
                    "clarification_needed",
                    "请更具体地描述您想要执行的测试内容。",
                ),
            }

        if action == "query":
            return self._route_query(intent, session)

        if action == "generate_report":
            return {
                "action_type": "report",
                "target": "generate",
                "params": {"session_id": session.session_id},
                "station_id": session.station_id,
                "message": "正在生成测试报告...",
            }

        # Select station
        station_id = session.station_id
        if not station_id:
            station_id = self._select_station(target, intent_type)
            if not station_id:
                return {
                    "action_type": "error",
                    "target": target,
                    "params": params,
                    "station_id": None,
                    "error": f"没有可用的测试工位支持 {target}",
                    "message": f"无法找到支持「{target}」的在线工位。",
                }

        # Verify station has the capability
        if not self._verify_capability(station_id, target, intent_type):
            alternatives = self._checker.suggest_alternatives(station_id, target)
            msg = f"工位 {station_id} 不支持 {target}。"
            if alternatives:
                alt_names = [a["station_id"] for a in alternatives[:3]]
                msg += f" 可尝试: {', '.join(alt_names)}"
            return {
                "action_type": "error",
                "target": target,
                "params": params,
                "station_id": station_id,
                "error": f"Capability not available: {target}",
                "message": msg,
            }

        # Add module type from session context if not in params
        if session.module_type and "module_type" not in params:
            params["module_type"] = session.module_type

        return {
            "action_type": intent_type,
            "target": target,
            "params": params,
            "station_id": station_id,
            "message": f"正在 {station_id} 执行: {target}",
        }

    def _route_query(self, intent: Dict[str, Any], session: TestSession) -> Dict[str, Any]:
        """Route query intents."""
        query_type = intent.get("params", {}).get("query_type", "general")
        if query_type == "station_status":
            stations = self._registry.list_stations()
            online = [s for s in stations if s.status.value == "online"]
            return {
                "action_type": "query",
                "target": "station_list",
                "params": {"query_type": "station_status"},
                "station_id": None,
                "message": f"当前有 {len(online)}/{len(stations)} 个工位在线。",
                "data": [{"station_id": s.station_id, "status": s.status.value} for s in stations],
            }
        return {
            "action_type": "query",
            "target": query_type,
            "params": intent.get("params", {}),
            "station_id": session.station_id,
            "message": "正在查询...",
        }

    def _select_station(self, target: str, intent_type: str) -> Optional[str]:
        """Select best station for the target."""
        if intent_type == "skill":
            cap = SKILL_CAPABILITY_MAP.get(target, target)
            return self._checker.find_best_station([cap])
        elif intent_type == "suite":
            caps = SUITE_CAPABILITY_MAP.get(target, [target])
            return self._checker.find_best_station(caps)
        return None

    def _verify_capability(self, station_id: str, target: str, intent_type: str) -> bool:
        """Verify station supports the required capability."""
        if intent_type == "skill":
            cap = SKILL_CAPABILITY_MAP.get(target, target)
            return self._checker.check_capability(station_id, cap)
        elif intent_type == "suite":
            caps = SUITE_CAPABILITY_MAP.get(target, [])
            if not caps:
                return True  # Unknown suite, allow
            return all(self._checker.check_capability(station_id, c) for c in caps)
        return True
