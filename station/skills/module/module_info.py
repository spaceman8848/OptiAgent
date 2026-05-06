"""ModuleInfoSkill — reads MSA A0h information via I2C."""
import logging

from station.core.base_skill import BaseSkill
from shared.models.skill_result import SkillResult, TestStatus

logger = logging.getLogger(__name__)

# SFF-8472 A0h field offsets
VENDOR_NAME_OFFSET = 20
VENDOR_NAME_LEN = 16
VENDOR_PN_OFFSET = 40
VENDOR_PN_LEN = 16
VENDOR_SN_OFFSET = 68
VENDOR_SN_LEN = 16
DATE_CODE_OFFSET = 84
DATE_CODE_LEN = 8
IDENTIFIER_OFFSET = 0


class ModuleInfoSkill(BaseSkill):
    name = "module_info_read"
    description = "读取光模块基本信息 (MSA A0h: 厂商、型号、序列号等)"
    description_en = "Read optical module base info from MSA A0h registers"
    parameters = {}

    def execute(self, **kwargs) -> SkillResult:
        logger.info("[ModuleInfoSkill] Reading module info from A0h registers")

        i2c = self.resource_manager.get_module_interface("I2C") if self.resource_manager else None

        identifier = 0x03
        vendor_name = "Unknown"
        vendor_pn = "Unknown"
        vendor_sn = "Unknown"
        date_code = "Unknown"

        if i2c:
            try:
                identifier = i2c.read_byte(0x50, IDENTIFIER_OFFSET)

                vendor_bytes = i2c.read_block(0x50, VENDOR_NAME_OFFSET, VENDOR_NAME_LEN)
                vendor_name = vendor_bytes.decode("ascii", errors="replace").strip()

                pn_bytes = i2c.read_block(0x50, VENDOR_PN_OFFSET, VENDOR_PN_LEN)
                vendor_pn = pn_bytes.decode("ascii", errors="replace").strip()

                sn_bytes = i2c.read_block(0x50, VENDOR_SN_OFFSET, VENDOR_SN_LEN)
                vendor_sn = sn_bytes.decode("ascii", errors="replace").strip()

                date_bytes = i2c.read_block(0x50, DATE_CODE_OFFSET, DATE_CODE_LEN)
                date_code = date_bytes.decode("ascii", errors="replace").strip()

            except Exception as e:
                logger.warning(f"[ModuleInfoSkill] I2C read failed: {e}")

        # Map identifier byte
        id_map = {0x03: "SFP/SFP+", 0x0C: "QSFP", 0x0D: "QSFP+", 0x11: "QSFP28", 0x18: "QSFP-DD", 0x19: "OSFP"}
        module_type_str = id_map.get(identifier, f"Unknown(0x{identifier:02X})")

        result = SkillResult(
            skill_name=self.name,
            measurement_name="Module Info",
            value=None,
            unit="",
            message=f"{vendor_name} {vendor_pn}",
            extra={
                "identifier": hex(identifier),
                "module_type": module_type_str,
                "vendor_name": vendor_name,
                "vendor_pn": vendor_pn,
                "vendor_sn": vendor_sn,
                "date_code": date_code,
            },
        )
        logger.info(f"[ModuleInfoSkill] Module: {vendor_name} {vendor_pn} SN={vendor_sn}")
        return result
