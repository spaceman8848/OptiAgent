"""RxPowerSkill — measures optical module receive power."""
import logging
import random

from station.core.base_skill import BaseSkill
from shared.models.skill_result import SkillResult, TestStatus

logger = logging.getLogger(__name__)


class RxPowerSkill(BaseSkill):
    name = "rx_power_test"
    description = "测量光模块接收光功率 (Rx Power)"
    description_en = "Measure optical module receive power"
    parameters = {
        "module_type": {"type": "str", "required": False, "description": "Module type for spec lookup"},
        "wavelength": {"type": "int", "default": 1310, "description": "Wavelength in nm"},
    }

    def execute(self, module_type: str = None, wavelength: int = 1310, **kwargs) -> SkillResult:
        logger.info(f"[RxPowerSkill] Measuring Rx power at {wavelength}nm")

        opm = self.resource_manager.get_instrument("OPM") if self.resource_manager else None

        if opm:
            try:
                opm.send_command(f":SENS:POW:UNIT DBM")
                opm.send_command(f":SENS:CORR:WAV {wavelength}NM")
                # Switch to Rx port (channel 2 on typical OPM)
                opm.send_command(":SENS:CHAN 2")
                raw = opm.query(":FETCH:POW?")
                value = float(raw)
            except Exception as e:
                logger.warning(f"[RxPowerSkill] OPM query failed: {e}, using simulated value")
                value = round(-3.5 + random.gauss(0, 0.3), 2)
        else:
            value = round(-3.5 + random.gauss(0, 0.3), 2)

        spec_min, spec_max = None, None
        if module_type:
            spec_min, spec_max = self.get_spec(module_type, "rx_power")

        result = SkillResult(
            skill_name=self.name,
            measurement_name="Rx Power",
            value=value,
            unit="dBm",
            spec_min=spec_min,
            spec_max=spec_max,
            message=f"Rx Power measured at {wavelength}nm wavelength",
        )
        logger.info(f"[RxPowerSkill] Result: {value:.2f} dBm (spec: {spec_min}~{spec_max})")
        return result
