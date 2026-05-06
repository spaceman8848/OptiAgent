"""I2C driver for optical module register access."""
import logging
from typing import Optional

from .abstract_driver import AbstractModuleDriver

logger = logging.getLogger(__name__)

# Try to import smbus2
try:
    import smbus2  # type: ignore
    _SMBUS_AVAILABLE = True
except ImportError:
    _SMBUS_AVAILABLE = False
    logger.info("[I2CDriver] smbus2 not found, running in mock mode")


class I2CDriver(AbstractModuleDriver):
    """I2C driver for reading/writing optical module registers via SMBus."""

    # Realistic SFP28 A0h/A2h simulation data
    _SFP_A0H = bytearray(256)
    _SFP_A2H = bytearray(256)

    @classmethod
    def _init_mock_data(cls):
        """Initialize simulated SFP28 register data."""
        # A0h: identifier = 0x03 (SFP)
        cls._SFP_A0H[0] = 0x03
        cls._SFP_A0H[1] = 0x04
        cls._SFP_A0H[2] = 0x07  # LC connector

        # Transceiver type
        cls._SFP_A0H[3] = 0x00

        # Vendor name "MockVendor  " at bytes 20-35
        vendor = b"MockVendor      "
        cls._SFP_A0H[20:36] = vendor

        # Vendor OUI: 00-00-00
        cls._SFP_A0H[37:40] = bytes([0x00, 0x00, 0x00])

        # Vendor PN "SFP28-100G-SR   " at bytes 40-55
        pn = b"SFP28-100G-SR   "
        cls._SFP_A0H[40:56] = pn

        # Vendor rev at 56-59
        cls._SFP_A0H[56:60] = b"01  "

        # Vendor SN "SN12345678  " at 68-83
        sn = b"SN12345678      "
        cls._SFP_A0H[68:84] = sn

        # Date code at 84-91
        cls._SFP_A0H[84:92] = b"240101  "

        # A2h DDM data
        # Temperature: 25.0°C → 0x1900
        cls._SFP_A2H[96] = 0x19
        cls._SFP_A2H[97] = 0x00

        # Voltage: 3.334V → 0x823C (33340 * 100µV units)
        cls._SFP_A2H[98] = 0x82
        cls._SFP_A2H[99] = 0x3C

        # Tx Bias: 10mA → 0x1388 (5000 counts * 2µA = 10000µA = 10mA)
        cls._SFP_A2H[100] = 0x13
        cls._SFP_A2H[101] = 0x88

        # Tx Power: ≈-2.0 dBm → 0x019A (410 counts * 0.1µW = 41µW ≈ -3.87 dBm)
        cls._SFP_A2H[102] = 0x01
        cls._SFP_A2H[103] = 0x9A

        # Rx Power: ≈-3.0 dBm → 0x012C (300 counts * 0.1µW = 30µW ≈ -5.2 dBm)
        cls._SFP_A2H[104] = 0x01
        cls._SFP_A2H[105] = 0x2C

        # Status/alarm bytes
        cls._SFP_A2H[110] = 0x00  # no alarms
        cls._SFP_A2H[111] = 0x00

    def __init__(self, bus: int = 1, simulation_mode: bool = None):
        self._bus_num = bus
        self._bus = None
        self._simulation_mode = (not _SMBUS_AVAILABLE) if simulation_mode is None else simulation_mode
        self.__class__._init_mock_data()

        if not self._simulation_mode:
            try:
                self._bus = smbus2.SMBus(bus)
                logger.info(f"[I2CDriver] Opened I2C bus {bus}")
            except Exception as e:
                logger.warning(f"[I2CDriver] Failed to open I2C bus {bus}: {e}, falling back to mock")
                self._simulation_mode = True

    def read_byte(self, address: int, register: int) -> int:
        if self._simulation_mode:
            return self._mock_read_byte(address, register)
        try:
            return self._bus.read_byte_data(address, register)
        except Exception as e:
            logger.error(f"[I2CDriver] read_byte error addr=0x{address:02X} reg=0x{register:02X}: {e}")
            return 0x00

    def write_byte(self, address: int, register: int, value: int) -> bool:
        if self._simulation_mode:
            logger.debug(f"[I2CDriver] Mock WRITE addr=0x{address:02X} reg=0x{register:02X} val=0x{value:02X}")
            if address == 0x50:
                self._SFP_A0H[register] = value & 0xFF
            elif address == 0x51:
                self._SFP_A2H[register] = value & 0xFF
            return True
        try:
            self._bus.write_byte_data(address, register, value)
            return True
        except Exception as e:
            logger.error(f"[I2CDriver] write_byte error: {e}")
            return False

    def read_block(self, address: int, register: int, length: int) -> bytes:
        if self._simulation_mode:
            result = bytearray()
            for i in range(length):
                result.append(self._mock_read_byte(address, register + i))
            return bytes(result)
        try:
            return bytes(self._bus.read_i2c_block_data(address, register, length))
        except Exception as e:
            logger.error(f"[I2CDriver] read_block error: {e}")
            return bytes(length)

    def _mock_read_byte(self, address: int, register: int) -> int:
        if address == 0x50 and 0 <= register < 256:
            return self._SFP_A0H[register]
        elif address == 0x51 and 0 <= register < 256:
            return self._SFP_A2H[register]
        return 0x00

    def close(self):
        if self._bus and not self._simulation_mode:
            try:
                self._bus.close()
            except Exception:
                pass
