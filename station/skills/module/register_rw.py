"""RegisterRWSkill — read/write arbitrary I2C register."""
import logging

from station.core.base_skill import BaseSkill
from shared.models.skill_result import SkillResult, TestStatus

logger = logging.getLogger(__name__)


class RegisterRWSkill(BaseSkill):
    name = "register_read"
    description = "读写光模块I2C寄存器 (Register Read/Write)"
    description_en = "Read or write optical module I2C register"
    parameters = {
        "i2c_address": {"type": "int", "default": 0x50, "description": "I2C address (0x50 or 0x51)"},
        "register": {"type": "int", "required": True, "description": "Register offset (0-255)"},
        "write_value": {"type": "int", "required": False, "description": "Value to write; if None, perform read"},
        "length": {"type": "int", "default": 1, "description": "Number of bytes to read"},
    }

    def execute(
        self,
        i2c_address: int = 0x50,
        register: int = 0,
        write_value: int = None,
        length: int = 1,
        **kwargs,
    ) -> SkillResult:
        # Support hex string inputs
        if isinstance(i2c_address, str):
            i2c_address = int(i2c_address, 16) if i2c_address.startswith("0x") else int(i2c_address)
        if isinstance(register, str):
            register = int(register, 16) if register.startswith("0x") else int(register)

        i2c = self.resource_manager.get_module_interface("I2C") if self.resource_manager else None

        is_write = write_value is not None

        if i2c:
            try:
                if is_write:
                    if isinstance(write_value, str):
                        write_value = int(write_value, 16) if write_value.startswith("0x") else int(write_value)
                    success = i2c.write_byte(i2c_address, register, write_value)
                    msg = f"WRITE addr=0x{i2c_address:02X} reg=0x{register:02X} val=0x{write_value:02X}"
                    logger.info(f"[RegisterRWSkill] {msg}")
                    return SkillResult(
                        skill_name=self.name,
                        measurement_name="Register Write",
                        value=float(write_value),
                        unit="",
                        message=msg,
                        extra={"address": hex(i2c_address), "register": hex(register), "written_value": hex(write_value), "success": success},
                    )
                else:
                    if length == 1:
                        raw_val = i2c.read_byte(i2c_address, register)
                        hex_val = [hex(raw_val)]
                    else:
                        raw_bytes = i2c.read_block(i2c_address, register, length)
                        raw_val = raw_bytes[0]
                        hex_val = [hex(b) for b in raw_bytes]

                    msg = f"READ addr=0x{i2c_address:02X} reg=0x{register:02X} = {hex_val}"
                    logger.info(f"[RegisterRWSkill] {msg}")
                    return SkillResult(
                        skill_name=self.name,
                        measurement_name="Register Read",
                        value=float(raw_val),
                        unit="",
                        message=msg,
                        extra={"address": hex(i2c_address), "register": hex(register), "value": hex_val},
                    )
            except Exception as e:
                logger.error(f"[RegisterRWSkill] I2C error: {e}")
                return SkillResult(
                    skill_name=self.name,
                    measurement_name="Register RW",
                    status=TestStatus.ERROR,
                    message=str(e),
                )
        else:
            # No I2C
            mock_val = 0xAB
            return SkillResult(
                skill_name=self.name,
                measurement_name="Register Read",
                value=float(mock_val),
                unit="",
                message=f"Mock READ addr=0x{i2c_address:02X} reg=0x{register:02X} = 0x{mock_val:02X}",
                extra={"address": hex(i2c_address), "register": hex(register), "value": hex(mock_val)},
            )
