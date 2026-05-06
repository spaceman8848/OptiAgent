import abc
from typing import Any, Optional


class AbstractInstrumentDriver(abc.ABC):
    def __init__(self, address: str, model: str = ""):
        self.address = address
        self.model = model
        self._connected = False

    @abc.abstractmethod
    def connect(self) -> bool:
        pass

    @abc.abstractmethod
    def disconnect(self):
        pass

    @abc.abstractmethod
    def send_command(self, cmd: str) -> None:
        pass

    @abc.abstractmethod
    def query(self, cmd: str) -> str:
        pass

    @property
    def is_connected(self) -> bool:
        return self._connected

    def __enter__(self):
        self.connect()
        return self

    def __exit__(self, *args):
        self.disconnect()


class AbstractModuleDriver(abc.ABC):
    @abc.abstractmethod
    def read_byte(self, address: int, register: int) -> int:
        pass

    @abc.abstractmethod
    def write_byte(self, address: int, register: int, value: int) -> bool:
        pass

    @abc.abstractmethod
    def read_block(self, address: int, register: int, length: int) -> bytes:
        pass
