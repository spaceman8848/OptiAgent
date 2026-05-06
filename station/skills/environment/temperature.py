"""SetTemperatureSkill — sends temperature setpoint to chamber."""
import logging

from station.core.base_skill import BaseSkill
from shared.models.skill_result import SkillResult, TestStatus

logger = logging.getLogger(__name__)


class SetTemperatureSkill(BaseSkill):
    name = "set_temperature"
    description = "设置温箱温度 (Set Temperature Chamber Setpoint)"
    description_en = "Set temperature chamber setpoint"
    parameters = {
        "setpoint": {"type": "float", "required": True, "description": "Target temperature in °C"},
    }

    def execute(self, setpoint: float = 25.0, **kwargs) -> SkillResult:
        logger.info(f"[SetTemperatureSkill] Setting temperature to {setpoint}°C")

        success = False

        if self.resource_manager:
            chamber = self.resource_manager.get_instrument("TEMP_CHAMBER")
            try:
                if hasattr(chamber, "set_temperature"):
                    chamber.set_temperature(setpoint)
                else:
                    chamber.send_command(f"TEMP SET {setpoint:.1f}")
                success = True
                logger.info(f"[SetTemperatureSkill] Setpoint sent: {setpoint}°C")
            except Exception as e:
                logger.error(f"[SetTemperatureSkill] Failed to set temperature: {e}")
        else:
            logger.info(f"[SetTemperatureSkill] No resource manager, simulating setpoint: {setpoint}°C")
            success = True

        return SkillResult(
            skill_name=self.name,
            measurement_name="Temperature Setpoint",
            value=setpoint,
            unit="°C",
            status=TestStatus.PASS if success else TestStatus.ERROR,
            message=f"Temperature setpoint {'sent' if success else 'failed'}: {setpoint}°C",
            extra={"setpoint": setpoint, "success": success},
        )
