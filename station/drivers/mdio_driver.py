"""MDIO driver for optical module management register access."""
import logging
from typing import Optional, Dict

from .abstract_driver import AbstractModuleDriver

logger = logging.getLogger(__name__)


class MDIODriver(AbstractModuleDriver):
    """MDIO register access driver (mock mode only)."""

    # Simulated MDIO register space (PHY address -> register -> value)
    _REGISTERS: Dict[int, Dict[int, int]] = {
        0: {  # PHY addr 0
            0x0000: 0x0140,  # Control: 1Gbps, auto-neg enabled
            0x0001: 0x796D,  # Status: link up, auto-neg complete
            0x0002: 0x0141,  # PHY ID 1
            0x0003: 0x0DD0,  # PHY ID 2
            0x0004: 0x01E1,  # Auto-neg advertisement
            0x0005: 0x0000,  # Link partner ability
        },
        1: {  # PHY addr 1 (CDR)
            0x0000: 0x0000,  # CDR locked
            0x0001: 0x0001,  # Signal detect OK
        },
    }

    def __init__(self, phy_addr: int = 0):
        self._phy_addr = phy_addr
        logger.info(f"[MDIODriver] Initialized (mock mode, PHY addr={phy_addr})")

    def read_byte(self, address: int, register: int) -> int:
        """For compatibility with AbstractModuleDriver — reads lower byte of register."""
        val = self._read_register(address, register)
        return val & 0xFF

    def write_byte(self, address: int, register: int, value: int) -> bool:
        """For compatibility — writes byte to register."""
        current = self._read_register(address, register)
        new_val = (current & 0xFF00) | (value & 0xFF)
        return self._write_register(address, register, new_val)

    def read_block(self, address: int, register: int, length: int) -> bytes:
        """Read multiple registers."""
        result = bytearray()
        for i in range(0, length, 2):
            val = self._read_register(address, register + i // 2)
            result.append((val >> 8) & 0xFF)
            if i + 1 < length:
                result.append(val & 0xFF)
        return bytes(result)

    def read_register(self, phy_addr: int, reg_addr: int) -> int:
        """Read a 16-bit MDIO register."""
        return self._read_register(phy_addr, reg_addr)

    def write_register(self, phy_addr: int, reg_addr: int, value: int) -> bool:
        """Write a 16-bit MDIO register."""
        return self._write_register(phy_addr, reg_addr, value)

    def _read_register(self, phy_addr: int, reg_addr: int) -> int:
        val = self._REGISTERS.get(phy_addr, {}).get(reg_addr, 0x0000)
        logger.debug(f"[MDIODriver] READ phy=0x{phy_addr:02X} reg=0x{reg_addr:04X} -> 0x{val:04X}")
        return val

    def _write_register(self, phy_addr: int, reg_addr: int, value: int) -> bool:
        if phy_addr not in self._REGISTERS:
            self._REGISTERS[phy_addr] = {}
        self._REGISTERS[phy_addr][reg_addr] = value & 0xFFFF
        logger.debug(f"[MDIODriver] WRITE phy=0x{phy_addr:02X} reg=0x{reg_addr:04X} val=0x{value:04X}")
        return True

    def get_link_status(self, phy_addr: int = 0) -> bool:
        """Check if link is up."""
        status_reg = self._read_register(phy_addr, 0x0001)
        return bool(status_reg & 0x0004)  # bit 2: link status
