"""CapabilityChecker — checks and matches station capabilities."""
import logging
from typing import Dict, List, Optional

from server.station_manager.registry import get_registry
from shared.models.station_info import StationInfo, StationStatus

logger = logging.getLogger(__name__)


class CapabilityChecker:
    """Checks station capabilities and finds best matching stations."""

    def __init__(self, registry=None):
        self._registry = registry or get_registry()

    def check_capability(self, station_id: str, capability: str) -> bool:
        """Check if a specific station has a given capability."""
        station = self._registry.get_station(station_id)
        if station is None:
            return False
        return capability in station.capabilities

    def check_all_capabilities(self, station_id: str, capabilities: List[str]) -> bool:
        """Check if a station has ALL listed capabilities."""
        station = self._registry.get_station(station_id)
        if station is None:
            return False
        station_caps = set(station.capabilities)
        return all(cap in station_caps for cap in capabilities)

    def find_best_station(
        self,
        capabilities: List[str],
        exclude_stations: List[str] = None,
    ) -> Optional[str]:
        """Find the best available station that has all requested capabilities.

        Prefers online (not busy) stations. Returns station_id or None.
        """
        exclude_stations = exclude_stations or []
        capable = self._registry.find_capable_stations(capabilities, exclude_stations)

        if not capable:
            return None

        # Sort: prefer online over busy
        def sort_key(s: StationInfo):
            status_priority = {
                StationStatus.ONLINE: 0,
                StationStatus.BUSY: 1,
                StationStatus.ERROR: 2,
                StationStatus.OFFLINE: 3,
            }
            return (status_priority.get(s.status, 99), s.station_id)

        capable.sort(key=sort_key)
        best = capable[0]
        logger.info(
            f"[CapabilityChecker] Best station for {capabilities}: {best.station_id} (status={best.status})"
        )
        return best.station_id

    def suggest_alternatives(
        self, station_id: str, missing_capability: str
    ) -> List[Dict]:
        """Suggest alternative stations that have the missing capability."""
        alternatives = []
        for station in self._registry.list_stations():
            if station.station_id == station_id:
                continue
            if missing_capability in station.capabilities:
                alternatives.append({
                    "station_id": station.station_id,
                    "hostname": station.hostname,
                    "location": station.location,
                    "status": station.status.value,
                    "has_capability": missing_capability,
                })
        return alternatives

    def get_station_capability_matrix(self) -> Dict[str, List[str]]:
        """Return a mapping of station_id -> capabilities."""
        return {
            s.station_id: s.capabilities
            for s in self._registry.list_stations()
        }


# Singleton
_checker = CapabilityChecker()


def get_capability_checker() -> CapabilityChecker:
    return _checker
