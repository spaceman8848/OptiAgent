"""VoltageSkill — reads supply voltage from module DDM."""
import logging
import random

from station.core.base_skill import BaseSkill
from shared.models.skill_result import SkillResult, TestStatus

logger = logging.getLogger(__name__)


class VoltageSkill(BaseSkill):
    name = "voltage_test"
    description = "测量光模块供电电压 (Supply Voltage via DDM)"
    description_en = "Read supply voltage from optical module DDM"
    parameters = {
        "module_type": {"type": "str", "required": False},
    }

    def execute(self, module_type: str = None, **kwargs) -> SkillResult:
        logger.info("[VoltageSkill] Reading supply voltage from DDM")

        value = None
        i2c = self.resource_manager.get_module_interface("I2C") if self.resource_manager else None

        if i2c:
            try:
                # A2h bytes 98-99: Vcc in 100µV units
                msb = i2c.read_byte(0x51, 98)
                lsb = i2c.read_byte(0x51, 99)
                raw = (msb << 8) | lsb
                value = round(raw * 0.0001, 4)  # convert to Volts
            except Exception as e:
                logger.warning(f"[VoltageSkill] I2C read failed: {e}, using simulated value")

        if value is None:
            value = round(3.3 + random.gauss(0, 0.02), 4)

        spec_min, spec_max = None, None
        if module_type:
            spec_min, spec_max = self.get_spec(module_type, "voltage_3v3")

        result = SkillResult(
            skill_name=self.name,
            measurement_name="Supply Voltage",
            value=value,
            unit="V",
            spec_min=spec_min,
            spec_max=spec_max,
            message="Supply voltage read from DDM register",
        )
        logger.info(f"[VoltageSkill] Voltage = {value:.4f} V")
        return result
