from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime
from enum import Enum


class StationStatus(str, Enum):
    ONLINE = "online"
    OFFLINE = "offline"
    BUSY = "busy"
    ERROR = "error"


class InstrumentInfo(BaseModel):
    type: str  # DCA, OPM, BERT, TEMP_CHAMBER
    model: str
    address: str
    capabilities: List[str]


class StationInfo(BaseModel):
    station_id: str
    hostname: str
    ip: str
    location: str = ""
    capabilities: List[str] = []
    instruments: List[InstrumentInfo] = []
    status: StationStatus = StationStatus.ONLINE
    last_heartbeat: Optional[datetime] = None
    current_user: Optional[str] = None
    port: int = 8001
