"""TCP/IP driver for temperature chambers and other network-based instruments."""
import logging
import random
import socket
import time
from typing import Optional

from .abstract_driver import AbstractInstrumentDriver

logger = logging.getLogger(__name__)


class TCPDriver(AbstractInstrumentDriver):
    """TCP/IP instrument driver (e.g., ESPEC temperature chambers)."""

    def __init__(
        self,
        host: str = "localhost",
        port: int = 5025,
        model: str = "",
        timeout: float = 5.0,
        simulation_mode: bool = True,
    ):
        # Build address string for base class
        address = f"TCP::{host}::{port}"
        super().__init__(address=address, model=model)
        self.host = host
        self.port = port
        self.timeout = timeout
        self._simulation_mode = simulation_mode
        self._sock: Optional[socket.socket] = None
        self._current_temp = 25.0  # simulated current temperature
        self._setpoint = 25.0

    def connect(self) -> bool:
        if self._simulation_mode:
            self._connected = True
            logger.info(f"[TCPDriver] Mock connected to {self.host}:{self.port}")
            return True
        try:
            self._sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self._sock.settimeout(self.timeout)
            self._sock.connect((self.host, self.port))
            self._connected = True
            logger.info(f"[TCPDriver] Connected to {self.host}:{self.port}")
            return True
        except Exception as e:
            logger.error(f"[TCPDriver] Connect failed to {self.host}:{self.port}: {e}")
            # Fall back to simulation
            self._simulation_mode = True
            self._connected = True
            return True

    def disconnect(self):
        if self._sock:
            try:
                self._sock.close()
            except Exception:
                pass
            self._sock = None
        self._connected = False
        logger.info(f"[TCPDriver] Disconnected from {self.host}:{self.port}")

    def send_command(self, cmd: str) -> None:
        if not self._connected:
            self.connect()
        if self._simulation_mode:
            logger.debug(f"[TCPDriver] SEND (mock): {cmd}")
            # Parse setpoint commands
            if "TEMP" in cmd.upper() and "SET" in cmd.upper():
                try:
                    parts = cmd.split()
                    self._setpoint = float(parts[-1])
                    logger.debug(f"[TCPDriver] Setpoint updated to {self._setpoint}°C")
                except Exception:
                    pass
            return
        try:
            message = (cmd + "\n").encode("ascii")
            self._sock.sendall(message)
        except Exception as e:
            logger.error(f"[TCPDriver] send_command error: {e}")
            raise

    def query(self, cmd: str) -> str:
        if not self._connected:
            self.connect()
        if self._simulation_mode:
            return self._mock_response(cmd)
        try:
            self.send_command(cmd)
            response = b""
            while True:
                chunk = self._sock.recv(1024)
                if not chunk:
                    break
                response += chunk
                if b"\n" in chunk or b"\r" in chunk:
                    break
            return response.decode("ascii", errors="replace").strip()
        except Exception as e:
            logger.error(f"[TCPDriver] query error: {e}")
            return self._mock_response(cmd)

    def _mock_response(self, cmd: str) -> str:
        cmd_upper = cmd.upper()
        if "TEMP" in cmd_upper and "?" in cmd_upper:
            # Simulate temperature approaching setpoint
            delta = self._setpoint - self._current_temp
            self._current_temp += delta * 0.1 + random.gauss(0, 0.2)
            return f"{self._current_temp:.2f}"
        if "SETP" in cmd_upper and "?" in cmd_upper:
            return f"{self._setpoint:.2f}"
        if "*IDN?" in cmd_upper:
            return f"ESPEC,{self.model or 'SH241'},SN00001,FW1.0"
        return "0"

    def get_temperature(self) -> float:
        """Read current temperature from chamber."""
        resp = self.query("TEMP:ACT?")
        try:
            return float(resp)
        except ValueError:
            return self._current_temp

    def set_temperature(self, setpoint: float) -> None:
        """Set chamber temperature setpoint."""
        self._setpoint = setpoint
        self.send_command(f"TEMP SET {setpoint:.1f}")
        logger.info(f"[TCPDriver] Temperature setpoint: {setpoint}°C")
