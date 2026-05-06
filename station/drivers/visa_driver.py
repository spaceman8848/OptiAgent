"""VISA driver — wraps pyvisa if available, otherwise uses mock mode."""
import logging
import random
from typing import Optional

from .abstract_driver import AbstractInstrumentDriver

logger = logging.getLogger(__name__)

# Attempt to import pyvisa
try:
    import pyvisa  # type: ignore
    _PYVISA_AVAILABLE = True
except ImportError:
    _PYVISA_AVAILABLE = False
    logger.info("[VISADriver] pyvisa not found, running in mock mode")


class _MockVisaResource:
    """Mock pyvisa resource for simulation."""

    def __init__(self, address: str):
        self.address = address
        self.resource_name = address

    def write(self, cmd: str):
        logger.debug(f"[MockVISA] WRITE {self.address}: {cmd}")

    def query(self, cmd: str) -> str:
        logger.debug(f"[MockVISA] QUERY {self.address}: {cmd}")
        return self._mock_response(cmd)

    def close(self):
        pass

    def _mock_response(self, cmd: str) -> str:
        cmd_upper = cmd.upper()
        if "*IDN?" in cmd_upper:
            return "MockVendor,MockModel,SN12345,FW1.0"
        # OPM queries
        if "FETC" in cmd_upper or "MEAS" in cmd_upper or "READ" in cmd_upper:
            # Optical power
            return f"{-3.5 + random.gauss(0, 0.1):.4f}"
        # DCA queries
        if "TDECQ" in cmd_upper:
            return f"{3.2 + random.gauss(0, 0.05):.4f}"
        if "OMA" in cmd_upper:
            return f"{-3.5 + random.gauss(0, 0.1):.4f}"
        if "EXTINC" in cmd_upper or "EXTIN" in cmd_upper:
            return f"{8.2 + random.gauss(0, 0.1):.4f}"
        if "OPER" in cmd_upper:
            return "+0"
        # BERT queries
        if "BER" in cmd_upper:
            return "1.0E-15"
        return "+0.0"


class VISADriver(AbstractInstrumentDriver):
    """VISA-based instrument driver (Keysight DCA, OPM, BERT, etc.)."""

    def __init__(self, address: str, model: str = "", timeout_ms: int = 10000):
        super().__init__(address, model)
        self.timeout_ms = timeout_ms
        self._rm = None
        self._resource = None
        self._mock_mode = not _PYVISA_AVAILABLE

    def connect(self) -> bool:
        if self._mock_mode:
            self._resource = _MockVisaResource(self.address)
            self._connected = True
            logger.info(f"[VISADriver] Mock connected to {self.address}")
            return True
        try:
            self._rm = pyvisa.ResourceManager()
            self._resource = self._rm.open_resource(self.address)
            self._resource.timeout = self.timeout_ms
            idn = self._resource.query("*IDN?")
            logger.info(f"[VISADriver] Connected to {self.address}: {idn.strip()}")
            self._connected = True
            return True
        except Exception as e:
            logger.error(f"[VISADriver] Connect failed for {self.address}: {e}")
            # Fall back to mock
            self._mock_mode = True
            self._resource = _MockVisaResource(self.address)
            self._connected = True
            return True

    def disconnect(self):
        if self._resource:
            try:
                self._resource.close()
            except Exception:
                pass
        if self._rm:
            try:
                self._rm.close()
            except Exception:
                pass
        self._connected = False
        logger.info(f"[VISADriver] Disconnected from {self.address}")

    def send_command(self, cmd: str) -> None:
        if not self._connected:
            self.connect()
        try:
            self._resource.write(cmd)
        except Exception as e:
            logger.error(f"[VISADriver] send_command error: {e}")
            raise

    def query(self, cmd: str) -> str:
        if not self._connected:
            self.connect()
        try:
            return self._resource.query(cmd).strip()
        except Exception as e:
            logger.error(f"[VISADriver] query error: {e}")
            if self._mock_mode:
                return _MockVisaResource(self.address)._mock_response(cmd)
            raise

    def get_idn(self) -> str:
        """Get instrument identification string."""
        return self.query("*IDN?")

    def reset(self) -> None:
        """Reset instrument to defaults."""
        self.send_command("*RST")

    def clear_status(self) -> None:
        """Clear status registers."""
        self.send_command("*CLS")
