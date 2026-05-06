"""ResourceManager — manages instrument drivers and module interfaces."""
import logging
import os
from typing import Dict, Optional, Any

import yaml

logger = logging.getLogger(__name__)


class MockDriver:
    """Generic mock driver that returns sensible fake values."""

    def __init__(self, instrument_type: str, model: str = "MockDevice"):
        self.instrument_type = instrument_type
        self.model = model
        self._connected = True
        logger.debug(f"[MockDriver] Created mock {instrument_type} ({model})")

    def connect(self) -> bool:
        self._connected = True
        return True

    def disconnect(self):
        self._connected = False

    def send_command(self, cmd: str) -> None:
        logger.debug(f"[MockDriver:{self.instrument_type}] SEND: {cmd}")

    def query(self, cmd: str) -> str:
        logger.debug(f"[MockDriver:{self.instrument_type}] QUERY: {cmd}")
        # Return plausible values based on instrument type and command
        if self.instrument_type == "OPM":
            return "-3.50"
        elif self.instrument_type == "DCA":
            if "TDECQ" in cmd.upper():
                return "3.20"
            elif "OMA" in cmd.upper():
                return "-3.50"
            elif "ER" in cmd.upper():
                return "8.20"
            return "0.00"
        elif self.instrument_type == "TEMP_CHAMBER":
            return "25.0"
        elif self.instrument_type == "BERT":
            return "1e-15"
        return "+0.00"

    @property
    def is_connected(self) -> bool:
        return self._connected

    def __enter__(self):
        self.connect()
        return self

    def __exit__(self, *args):
        self.disconnect()


class MockModuleDriver:
    """Mock I2C/MDIO driver returning realistic SFP DDM data."""

    # Simulated SFP28 A0h registers (partial)
    _A0H_DATA = {
        0: 0x03,   # identifier: SFP
        1: 0x04,   # ext identifier
        2: 0x07,   # connector: LC
        # vendor name at bytes 20-35
        20: ord('M'), 21: ord('o'), 22: ord('c'), 23: ord('k'),
        24: ord('V'), 25: ord('e'), 26: ord('n'), 27: ord('d'),
        28: ord('o'), 29: ord('r'), 30: 0x20, 31: 0x20,
        32: 0x20, 33: 0x20, 34: 0x20, 35: 0x20,
        # vendor PN at bytes 40-55
        40: ord('S'), 41: ord('F'), 42: ord('P'), 43: ord('2'),
        44: ord('8'), 45: ord('-'), 46: ord('1'), 47: ord('0'),
        48: ord('0'), 49: ord('G'), 50: ord('-'), 51: ord('S'),
        52: ord('R'), 53: 0x20, 54: 0x20, 55: 0x20,
        # vendor SN at bytes 68-83
        68: ord('S'), 69: ord('N'), 70: ord('1'), 71: ord('2'),
        72: ord('3'), 73: ord('4'), 74: ord('5'), 75: ord('6'),
        76: ord('7'), 77: ord('8'), 78: 0x20, 79: 0x20,
    }

    # Simulated A2h DDM registers
    _A2H_DATA = {
        # Temperature: 0x0190 = 25.0°C (MSB=0x19, LSB=0x00 → 25.0)
        96: 0x19, 97: 0x00,
        # Voltage: 0x823C = 3.3V (0x823C * 100µV = 33340 µV ≈ 3.334V)
        98: 0x82, 99: 0x3C,
        # Tx Bias: 0x1388 = 5mA (0x1388 = 5000, * 2µA = 10000µA = 10mA)
        100: 0x13, 101: 0x88,
        # Tx Power: 0x019A ≈ -2dBm
        102: 0x01, 103: 0x9A,
        # Rx Power: 0x012C ≈ -3dBm
        104: 0x01, 105: 0x2C,
    }

    def read_byte(self, address: int, register: int) -> int:
        if address == 0x50:  # A0h page
            return self._A0H_DATA.get(register, 0x00)
        elif address == 0x51:  # A2h page
            return self._A2H_DATA.get(register, 0x00)
        return 0x00

    def write_byte(self, address: int, register: int, value: int) -> bool:
        logger.debug(f"[MockModuleDriver] WRITE addr=0x{address:02X} reg=0x{register:02X} val=0x{value:02X}")
        return True

    def read_block(self, address: int, register: int, length: int) -> bytes:
        data = []
        for i in range(length):
            data.append(self.read_byte(address, register + i))
        return bytes(data)


class ResourceManager:
    """Manages all instrument drivers and module interfaces."""

    def __init__(self, config_path: Optional[str] = None, simulation_mode: bool = True):
        self._instruments: Dict[str, Any] = {}
        self._module_interfaces: Dict[str, Any] = {}
        self._simulation_mode = simulation_mode
        self._config: Dict = {}
        self._config_path = config_path or os.path.join(
            os.path.dirname(os.path.abspath(__file__)), "..", "station_config.yaml"
        )
        self._initialized = False

    def initialize(self) -> None:
        """Load config and initialize all drivers."""
        self._load_config()
        self._simulation_mode = self._config.get("simulation_mode", True)
        logger.info(f"[ResourceManager] Initializing (simulation={self._simulation_mode})")

        for instr_cfg in self._config.get("instruments", []):
            instr_type = instr_cfg["type"]
            model = instr_cfg.get("model", "Unknown")
            address = instr_cfg.get("address", "")
            driver = self._create_instrument_driver(instr_type, model, address)
            self._instruments[instr_type] = driver
            logger.info(f"[ResourceManager] Registered instrument: {instr_type} ({model}) @ {address}")

        for iface_cfg in self._config.get("module_interfaces", []):
            iface_type = iface_cfg["type"]
            driver = self._create_module_driver(iface_type, iface_cfg)
            self._module_interfaces[iface_type] = driver
            logger.info(f"[ResourceManager] Registered module interface: {iface_type}")

        self._initialized = True

    def _load_config(self) -> None:
        try:
            config_path = os.path.normpath(self._config_path)
            if os.path.exists(config_path):
                with open(config_path) as f:
                    self._config = yaml.safe_load(f) or {}
            else:
                logger.warning(f"[ResourceManager] Config not found at {config_path}, using defaults")
                self._config = {"simulation_mode": True}
        except Exception as e:
            logger.warning(f"[ResourceManager] Config load error: {e}, using defaults")
            self._config = {"simulation_mode": True}

    def _create_instrument_driver(self, instr_type: str, model: str, address: str):
        if self._simulation_mode:
            return MockDriver(instr_type, model)

        try:
            if "TCP" in address.upper():
                from station.drivers.tcp_driver import TCPDriver
                parts = address.split("::")
                host = parts[1] if len(parts) > 1 else "localhost"
                port = int(parts[2]) if len(parts) > 2 else 5025
                return TCPDriver(host=host, port=port, model=model)
            else:
                from station.drivers.visa_driver import VISADriver
                return VISADriver(address=address, model=model)
        except Exception as e:
            logger.warning(f"[ResourceManager] Failed to create real driver for {instr_type}: {e}, falling back to mock")
            return MockDriver(instr_type, model)

    def _create_module_driver(self, iface_type: str, cfg: dict):
        if self._simulation_mode:
            return MockModuleDriver()
        try:
            if iface_type == "I2C":
                from station.drivers.i2c_driver import I2CDriver
                return I2CDriver(bus=cfg.get("bus", 1))
            elif iface_type == "MDIO":
                from station.drivers.mdio_driver import MDIODriver
                return MDIODriver()
            else:
                return MockModuleDriver()
        except Exception as e:
            logger.warning(f"[ResourceManager] Failed to create real module driver {iface_type}: {e}, falling back to mock")
            return MockModuleDriver()

    def get_instrument(self, instrument_type: str):
        """Get instrument driver by type (OPM, DCA, BERT, TEMP_CHAMBER)."""
        if not self._initialized:
            self.initialize()
        driver = self._instruments.get(instrument_type)
        if driver is None:
            logger.warning(f"[ResourceManager] Instrument {instrument_type} not found, returning mock")
            driver = MockDriver(instrument_type)
            self._instruments[instrument_type] = driver
        return driver

    def get_module_interface(self, interface_type: str = "I2C"):
        """Get module interface driver by type."""
        if not self._initialized:
            self.initialize()
        driver = self._module_interfaces.get(interface_type)
        if driver is None:
            logger.warning(f"[ResourceManager] Module interface {interface_type} not found, returning mock")
            driver = MockModuleDriver()
            self._module_interfaces[interface_type] = driver
        return driver

    def health_check(self) -> Dict[str, bool]:
        """Ping all instruments and return status dict."""
        results = {}
        for name, driver in self._instruments.items():
            try:
                if hasattr(driver, "query"):
                    resp = driver.query("*IDN?")
                    results[name] = resp is not None
                else:
                    results[name] = driver.is_connected
            except Exception as e:
                logger.warning(f"[ResourceManager] Health check failed for {name}: {e}")
                results[name] = False
        return results

    def cleanup(self) -> None:
        """Disconnect all instruments."""
        for name, driver in self._instruments.items():
            try:
                if hasattr(driver, "disconnect"):
                    driver.disconnect()
                    logger.info(f"[ResourceManager] Disconnected {name}")
            except Exception as e:
                logger.warning(f"[ResourceManager] Error disconnecting {name}: {e}")
        self._instruments.clear()
        self._module_interfaces.clear()
        self._initialized = False

    def __enter__(self):
        self.initialize()
        return self

    def __exit__(self, *args):
        self.cleanup()
