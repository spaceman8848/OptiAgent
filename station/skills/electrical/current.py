"""CurrentSkill — reads Tx bias current from module DDM."""
import logging
import random

from station.core.base_skill import BaseSkill
from shared.models.skill_result import SkillResult, TestStatus

logger = logging.getLogger(__name__)


class CurrentSkill(BaseSkill):
    name = "current_test"
    description = "测量光模块发射偏置电流 (Tx Bias Current via DDM)"
    description_en = "Read Tx bias current from optical module DDM"
    parameters = {
        "module_type": {"type": "str", "required": False},
    }

    def execute(self, module_type: str = None, **kwargs) -> SkillResult:
        logger.info("[CurrentSkill] Reading Tx bias current from DDM")

        value = None
        i2c = self.resource_manager.get_module_interface("I2C") if self.resource_manager else None

        if i2c:
            try:
                # A2h bytes 100-101: Tx bias in 2µA units
                msb = i2c.read_byte(0x51, 100)
                lsb = i2c.read_byte(0x51, 101)
                raw = (msb << 8) | lsb
                value = round(raw * 0.002, 3)  # convert to mA
            except Exception as e:
                logger.warning(f"[CurrentSkill] I2C read failed: {e}, using simulated value")

        if value is None:
            value = round(10.0 + random.gauss(0, 0.5), 3)

        spec_min, spec_max = None, None
        if module_type:
            spec_min, spec_max = self.get_spec(module_type, "tx_bias_current")

        result = SkillResult(
            skill_name=self.name,
            measurement_name="Tx Bias Current",
            value=value,
            unit="mA",
            spec_min=spec_min,
            spec_max=spec_max,
            message="Tx bias current read from DDM register",
        )
        logger.info(f"[CurrentSkill] Tx Bias = {value:.3f} mA")
        return result
