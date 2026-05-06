"""Tests for SessionManager."""
import pytest
from datetime import datetime

from shared.models.skill_result import SkillResult, TestStatus
from shared.models.test_session import SessionStatus


class TestSessionManager:
    @pytest.fixture(autouse=True)
    def sm(self):
        from server.agent.session_manager import SessionManager
        self._sm = SessionManager()

    def test_create_session(self):
        s = self._sm.create_session("user_01")
        assert s is not None
        assert s.user_id == "user_01"
        assert s.session_id is not None

    def test_get_session(self):
        self._sm.create_session("user_01")
        s = self._sm.get_session("user_01")
        assert s is not None
        assert s.user_id == "user_01"

    def test_get_nonexistent_session(self):
        s = self._sm.get_session("ghost_user")
        assert s is None

    def test_sessions_isolated_between_users(self):
        s1 = self._sm.create_session("user_01")
        s2 = self._sm.create_session("user_02")
        assert s1.session_id != s2.session_id
        assert self._sm.get_session("user_01").session_id == s1.session_id
        assert self._sm.get_session("user_02").session_id == s2.session_id

    def test_get_or_create_creates_new(self):
        s = self._sm.get_or_create_session("user_new")
        assert s is not None

    def test_get_or_create_returns_existing(self):
        s1 = self._sm.get_or_create_session("user_01")
        s2 = self._sm.get_or_create_session("user_01")
        assert s1.session_id == s2.session_id

    def test_get_or_create_new_after_completed(self):
        s1 = self._sm.create_session("user_01")
        self._sm.close_session("user_01", SessionStatus.COMPLETED)
        s2 = self._sm.get_or_create_session("user_01")
        assert s2.session_id != s1.session_id

    def test_update_session(self):
        s = self._sm.create_session("user_01")
        self._sm.update_session(s.session_id, station_id="STATION-PC-A")
        updated = self._sm.get_session("user_01")
        assert updated.station_id == "STATION-PC-A"

    def test_append_message(self):
        self._sm.create_session("user_01")
        self._sm.append_message("user_01", "user", "测一下Tx功率")
        self._sm.append_message("user_01", "assistant", "正在执行...")
        s = self._sm.get_session("user_01")
        assert len(s.conversation_history) == 2
        assert s.conversation_history[0]["role"] == "user"
        assert s.conversation_history[1]["role"] == "assistant"

    def test_close_session(self):
        self._sm.create_session("user_01")
        result = self._sm.close_session("user_01", SessionStatus.COMPLETED)
        assert result is True
        s = self._sm.get_session("user_01")
        assert s.status == SessionStatus.COMPLETED
        assert s.end_time is not None

    def test_delete_session(self):
        self._sm.create_session("user_01")
        self._sm.delete_session("user_01")
        assert self._sm.get_session("user_01") is None

    def test_get_session_by_id(self):
        s = self._sm.create_session("user_01")
        found = self._sm.get_session_by_id(s.session_id)
        assert found is not None
        assert found.session_id == s.session_id

    def test_get_session_by_nonexistent_id(self):
        found = self._sm.get_session_by_id("00000000-0000-0000-0000-000000000000")
        assert found is None

    def test_list_sessions(self):
        self._sm.create_session("user_01")
        self._sm.create_session("user_02")
        sessions = self._sm.list_sessions()
        assert len(sessions) >= 2

    def test_save_and_get_results(self):
        s = self._sm.create_session("user_01")
        r1 = SkillResult(skill_name="tx_power_test", measurement_name="Tx Power",
                         value=-2.5, unit="dBm", status=TestStatus.PASS)
        r2 = SkillResult(skill_name="rx_power_test", measurement_name="Rx Power",
                         value=-3.0, unit="dBm", status=TestStatus.PASS)
        self._sm.save_result(s.session_id, r1)
        self._sm.save_result(s.session_id, r2)
        results = self._sm.get_results(s.session_id)
        assert len(results) == 2
        assert results[0].skill_name == "tx_power_test"

    def test_results_isolated_between_sessions(self):
        s1 = self._sm.create_session("user_01")
        s2 = self._sm.create_session("user_02")
        r = SkillResult(skill_name="tx_power_test", measurement_name="Tx Power",
                        value=-2.5, unit="dBm", status=TestStatus.PASS)
        self._sm.save_result(s1.session_id, r)
        results_s2 = self._sm.get_results(s2.session_id)
        assert len(results_s2) == 0

    def test_get_results_empty_for_new_session(self):
        s = self._sm.create_session("user_01")
        results = self._sm.get_results(s.session_id)
        assert results == []
