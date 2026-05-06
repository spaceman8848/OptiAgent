"""WaitStableSkill — polls temperature until stable."""
import logging
import time

from station.core.base_skill import BaseSkill
from shared.models.skill_result import SkillResult, TestStatus

logger = logging.getLogger(__name__)


class WaitStableSkill(BaseSkill):
    name = "wait_temperature_stable"
    description = "等待温箱温度稳定 (Wait Until Temperature Stable)"
    description_en = "Poll temperature chamber until temperature is within tolerance"
    parameters = {
        "target_temp": {"type": "float", "required": True, "description": "Target temperature in °C"},
        "tolerance": {"type": "float", "default": 2.0, "description": "Acceptable tolerance in °C"},
        "timeout_minutes": {"type": "float", "default": 30.0, "description": "Maximum wait time in minutes"},
        "stable_duration_s": {"type": "float", "default": 60.0, "description": "Duration to hold stable before passing"},
        "poll_interval_s": {"type": "float", "default": 10.0, "description": "Polling interval in seconds"},
    }

    def execute(
        self,
        target_temp: float = 25.0,
        tolerance: float = 2.0,
        timeout_minutes: float = 30.0,
        stable_duration_s: float = 60.0,
        poll_interval_s: float = 10.0,
        **kwargs,
    ) -> SkillResult:
        logger.info(
            f"[WaitStableSkill] Waiting for {target_temp}°C ±{tolerance}°C "
            f"(timeout={timeout_minutes}min, stable={stable_duration_s}s)"
        )

        deadline = time.time() + timeout_minutes * 60
        stable_since = None
        current_temp = None

        if self.resource_manager:
            chamber = self.resource_manager.get_instrument("TEMP_CHAMBER")
        else:
            chamber = None

        while time.time() < deadline:
            try:
                if chamber:
                    raw = chamber.query("TEMP:ACT?")
                    current_temp = float(raw)
                else:
                    # Simulate temperature ramping toward target
                    if current_temp is None:
                        current_temp = 25.0
                    current_temp += (target_temp - current_temp) * 0.15
                    import random
                    current_temp += random.gauss(0, 0.1)
                    current_temp = round(current_temp, 2)

                in_range = abs(current_temp - target_temp) <= tolerance
                logger.debug(
                    f"[WaitStableSkill] T={current_temp:.2f}°C target={target_temp}°C {'OK' if in_range else 'OUT'}"
                )

                if in_range:
                    if stable_since is None:
                        stable_since = time.time()
                    elif time.time() - stable_since >= stable_duration_s:
                        logger.info(
                            f"[WaitStableSkill] Temperature stable at {current_temp:.2f}°C for {stable_duration_s}s"
                        )
                        return SkillResult(
                            skill_name=self.name,
                            measurement_name="Temperature Stable",
                            value=current_temp,
                            unit="°C",
                            status=TestStatus.PASS,
                            message=f"Temperature stable at {current_temp:.2f}°C",
                            extra={"target": target_temp, "actual": current_temp, "tolerance": tolerance},
                        )
                else:
                    stable_since = None

            except Exception as e:
                logger.warning(f"[WaitStableSkill] Poll error: {e}")

            time.sleep(poll_interval_s)

        logger.warning(f"[WaitStableSkill] Timeout waiting for {target_temp}°C, last reading: {current_temp}°C")
        return SkillResult(
            skill_name=self.name,
            measurement_name="Temperature Stable",
            value=current_temp,
            unit="°C",
            status=TestStatus.FAIL,
            message=f"Timeout: temperature did not stabilize at {target_temp}°C within {timeout_minutes} min",
            extra={"target": target_temp, "actual": current_temp, "tolerance": tolerance},
        )
