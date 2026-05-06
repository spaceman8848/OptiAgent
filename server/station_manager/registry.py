"""StationRegistry — in-memory + DB persistence for station management."""
import asyncio
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional

from shared.models.station_info import StationInfo, StationStatus

logger = logging.getLogger(__name__)

OFFLINE_THRESHOLD_SECONDS = 60


class StationRegistry:
    """Manages registration, status, and capability lookup for all stations."""

    def __init__(self):
        self._stations: Dict[str, StationInfo] = {}
        self._monitor_task: Optional[asyncio.Task] = None

    # ─── CRUD ──────────────────────────────────────────────────────────────

    def register(self, station_info: StationInfo) -> None:
        """Add or update a station registration."""
        station_info.last_heartbeat = datetime.utcnow()
        station_info.status = StationStatus.ONLINE
        self._stations[station_info.station_id] = station_info
        logger.info(
            f"[StationRegistry] Registered: {station_info.station_id} @ {station_info.ip}:{station_info.port}"
        )

    def deregister(self, station_id: str) -> bool:
        """Remove a station from the registry."""
        if station_id in self._stations:
            del self._stations[station_id]
            logger.info(f"[StationRegistry] Deregistered: {station_id}")
            return True
        return False

    def get_station(self, station_id: str) -> Optional[StationInfo]:
        """Get station info by ID."""
        return self._stations.get(station_id)

    def list_stations(self) -> List[StationInfo]:
        """List all registered stations."""
        return list(self._stations.values())

    def find_capable_stations(
        self, capabilities: List[str], exclude_stations: List[str] = None
    ) -> List[StationInfo]:
        """Find stations that have ALL requested capabilities."""
        exclude_stations = exclude_stations or []
        result = []
        for station in self._stations.values():
            if station.station_id in exclude_stations:
                continue
            if station.status not in (StationStatus.ONLINE,):
                continue
            station_caps = set(station.capabilities)
            if all(cap in station_caps for cap in capabilities):
                result.append(station)
        return result

    def update_heartbeat(self, station_id: str) -> bool:
        """Update the last heartbeat time for a station."""
        station = self._stations.get(station_id)
        if station:
            station.last_heartbeat = datetime.utcnow()
            if station.status == StationStatus.OFFLINE:
                station.status = StationStatus.ONLINE
            return True
        return False

    def set_status(self, station_id: str, status: StationStatus) -> bool:
        """Manually set a station's status."""
        station = self._stations.get(station_id)
        if station:
            station.status = status
            return True
        return False

    def set_current_user(self, station_id: str, user_id: Optional[str]) -> bool:
        """Set the current user for a station."""
        station = self._stations.get(station_id)
        if station:
            station.current_user = user_id
            if user_id:
                station.status = StationStatus.BUSY
            else:
                station.status = StationStatus.ONLINE
            return True
        return False

    # ─── Background Monitor ───────────────────────────────────────────────

    async def start_heartbeat_monitor(self) -> None:
        """Start background task to mark stations offline if heartbeat times out."""
        self._monitor_task = asyncio.create_task(self._monitor_loop())
        logger.info("[StationRegistry] Heartbeat monitor started")

    async def stop_heartbeat_monitor(self) -> None:
        if self._monitor_task:
            self._monitor_task.cancel()
            try:
                await self._monitor_task
            except asyncio.CancelledError:
                pass
        logger.info("[StationRegistry] Heartbeat monitor stopped")

    async def _monitor_loop(self) -> None:
        while True:
            await asyncio.sleep(15)
            now = datetime.utcnow()
            threshold = timedelta(seconds=OFFLINE_THRESHOLD_SECONDS)
            for station in list(self._stations.values()):
                if station.last_heartbeat is None:
                    continue
                if station.status == StationStatus.OFFLINE:
                    continue
                elapsed = now - station.last_heartbeat
                if elapsed > threshold:
                    logger.warning(
                        f"[StationRegistry] Station {station.station_id} offline "
                        f"(no heartbeat for {elapsed.total_seconds():.0f}s)"
                    )
                    station.status = StationStatus.OFFLINE


# Singleton instance
_registry = StationRegistry()


def get_registry() -> StationRegistry:
    return _registry
