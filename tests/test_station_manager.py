"""Tests for StationManager (Registry, LockManager, CapabilityChecker)."""
import asyncio
import pytest
from datetime import datetime

from shared.models.station_info import StationInfo, StationStatus


class TestStationRegistry:
    @pytest.fixture(autouse=True)
    def registry(self):
        from server.station_manager.registry import StationRegistry
        self._reg = StationRegistry()

    def test_register_station(self, sample_station):
        self._reg.register(sample_station)
        s = self._reg.get_station("STATION-PC-A")
        assert s is not None
        assert s.hostname == "STATION-PC-A"

    def test_get_nonexistent_station(self):
        s = self._reg.get_station("DOES-NOT-EXIST")
        assert s is None

    def test_list_stations_empty(self):
        stations = self._reg.list_stations()
        assert isinstance(stations, list)

    def test_list_stations_after_register(self, sample_station, sample_station_b):
        self._reg.register(sample_station)
        self._reg.register(sample_station_b)
        stations = self._reg.list_stations()
        assert len(stations) >= 2

    def test_register_updates_existing(self, sample_station):
        self._reg.register(sample_station)
        updated = sample_station.model_copy(update={"ip": "192.168.1.200"})
        self._reg.register(updated)
        s = self._reg.get_station("STATION-PC-A")
        assert s.ip == "192.168.1.200"

    def test_deregister(self, sample_station):
        self._reg.register(sample_station)
        self._reg.deregister("STATION-PC-A")
        assert self._reg.get_station("STATION-PC-A") is None

    def test_update_heartbeat(self, sample_station):
        self._reg.register(sample_station)
        self._reg.update_heartbeat("STATION-PC-A")
        s = self._reg.get_station("STATION-PC-A")
        assert s.last_heartbeat is not None

    def test_find_capable_stations(self, sample_station, sample_station_b):
        self._reg.register(sample_station)
        self._reg.register(sample_station_b)
        # Both have tx_power_test
        capable = self._reg.find_capable_stations(["tx_power_test"])
        assert len(capable) >= 2
        # Only A has tdecq_test
        capable_tdecq = self._reg.find_capable_stations(["tdecq_test"])
        ids = [s.station_id for s in capable_tdecq]
        assert "STATION-PC-A" in ids
        assert "STATION-PC-B" not in ids

    def test_find_capable_stations_empty_list(self, sample_station):
        self._reg.register(sample_station)
        capable = self._reg.find_capable_stations([])
        # All stations match empty requirements
        assert len(capable) >= 1


class TestLockManager:
    @pytest.fixture(autouse=True)
    def lock_mgr(self):
        from server.station_manager.lock_manager import LockManager
        self._lm = LockManager()

    def test_acquire_lock(self):
        result = self._lm.acquire_lock("STATION-PC-A", "user_01")
        assert result is True

    def test_acquire_lock_same_user(self):
        self._lm.acquire_lock("STATION-PC-A", "user_01")
        result = self._lm.acquire_lock("STATION-PC-A", "user_01")
        assert result is True  # Re-entrant for same user

    def test_acquire_lock_different_user_fails(self):
        self._lm.acquire_lock("STATION-PC-A", "user_01")
        result = self._lm.acquire_lock("STATION-PC-A", "user_02")
        assert result is False

    def test_release_lock(self):
        self._lm.acquire_lock("STATION-PC-A", "user_01")
        self._lm.release_lock("STATION-PC-A", "user_01")
        holder = self._lm.get_lock_holder("STATION-PC-A")
        assert holder is None

    def test_get_lock_holder(self):
        self._lm.acquire_lock("STATION-PC-A", "user_01")
        holder = self._lm.get_lock_holder("STATION-PC-A")
        assert holder == "user_01"

    def test_get_lock_holder_unlocked(self):
        holder = self._lm.get_lock_holder("STATION-PC-X")
        assert holder is None

    def test_list_locks(self):
        self._lm.acquire_lock("STATION-PC-A", "user_01")
        self._lm.acquire_lock("STATION-PC-B", "user_02")
        locks = self._lm.list_locks()
        assert "STATION-PC-A" in locks
        assert "STATION-PC-B" in locks

    def test_release_by_wrong_user_fails(self):
        self._lm.acquire_lock("STATION-PC-A", "user_01")
        # user_02 tries to release — should not release
        self._lm.release_lock("STATION-PC-A", "user_02")
        holder = self._lm.get_lock_holder("STATION-PC-A")
        assert holder == "user_01"


class TestCapabilityChecker:
    @pytest.fixture(autouse=True)
    def setup(self, sample_station, sample_station_b):
        from server.station_manager.registry import StationRegistry
        from server.station_manager.capability_checker import CapabilityChecker
        self._reg = StationRegistry()
        self._reg.register(sample_station)
        self._reg.register(sample_station_b)
        self._cc = CapabilityChecker(registry=self._reg)

    def test_check_existing_capability(self):
        assert self._cc.check_capability("STATION-PC-A", "tdecq_test") is True

    def test_check_missing_capability(self):
        assert self._cc.check_capability("STATION-PC-B", "tdecq_test") is False

    def test_check_unknown_station(self):
        assert self._cc.check_capability("UNKNOWN", "tx_power_test") is False

    def test_find_best_station_for_capability(self):
        station_id = self._cc.find_best_station(["tdecq_test"])
        assert station_id == "STATION-PC-A"

    def test_find_best_station_no_match(self):
        station_id = self._cc.find_best_station(["impossible_skill_xyz"])
        assert station_id is None

    def test_suggest_alternatives(self):
        alts = self._cc.suggest_alternatives("STATION-PC-B", "tdecq_test")
        assert isinstance(alts, list)
        # Should suggest STATION-PC-A as it has tdecq_test
        station_ids = [a.get("station_id") for a in alts]
        assert "STATION-PC-A" in station_ids
