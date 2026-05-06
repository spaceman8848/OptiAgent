"""pytest fixtures shared across all tests."""
import pytest
from datetime import datetime
from unittest.mock import MagicMock

from shared.models.skill_result import SkillResult, TestStatus
from shared.models.station_info import StationInfo, StationStatus, InstrumentInfo
from shared.models.test_session import TestSession, SessionStatus


@pytest.fixture
def sample_result_pass():
    return SkillResult(
        skill_name="tx_power_test",
        measurement_name="Tx Power",
        value=-2.5,
        unit="dBm",
        spec_min=-8.0,
        spec_max=3.0,
        status=TestStatus.PASS,
        passed=True,
        message="Measurement OK",
        timestamp=datetime(2025, 1, 1, 12, 0, 0),
    )


@pytest.fixture
def sample_result_fail():
    return SkillResult(
        skill_name="tx_power_test",
        measurement_name="Tx Power",
        value=-10.0,
        unit="dBm",
        spec_min=-8.0,
        spec_max=3.0,
        status=TestStatus.FAIL,
        passed=False,
        message="Value below spec",
        timestamp=datetime(2025, 1, 1, 12, 0, 1),
    )


@pytest.fixture
def sample_result_error():
    return SkillResult(
        skill_name="tdecq_test",
        measurement_name="TDECQ",
        status=TestStatus.ERROR,
        message="Instrument not connected",
        timestamp=datetime(2025, 1, 1, 12, 0, 2),
    )


@pytest.fixture
def sample_station():
    return StationInfo(
        station_id="STATION-PC-A",
        hostname="STATION-PC-A",
        ip="192.168.1.101",
        location="Lab1-工位1",
        capabilities=[
            "tx_power_test", "rx_power_test", "extinction_ratio_test",
            "tdecq_test", "eye_diagram_test", "ddm_read", "module_info_read",
            "set_temperature", "wait_temperature_stable",
        ],
        instruments=[
            InstrumentInfo(type="OPM", model="Keysight_8163B", address="GPIB0::20::INSTR",
                           capabilities=["tx_power_test", "rx_power_test"]),
            InstrumentInfo(type="DCA", model="Keysight_86100D", address="GPIB0::7::INSTR",
                           capabilities=["tdecq_test", "eye_diagram_test"]),
        ],
        status=StationStatus.ONLINE,
        last_heartbeat=datetime(2025, 1, 1, 12, 0, 0),
        port=8001,
    )


@pytest.fixture
def sample_station_b():
    return StationInfo(
        station_id="STATION-PC-B",
        hostname="STATION-PC-B",
        ip="192.168.1.102",
        location="Lab1-工位2",
        capabilities=["tx_power_test", "rx_power_test", "ddm_read", "module_info_read"],
        instruments=[
            InstrumentInfo(type="OPM", model="Keysight_8163B", address="GPIB0::20::INSTR",
                           capabilities=["tx_power_test", "rx_power_test"]),
        ],
        status=StationStatus.ONLINE,
        last_heartbeat=datetime(2025, 1, 1, 12, 0, 0),
        port=8002,
    )


@pytest.fixture
def sample_session():
    return TestSession(
        session_id="test-session-0001",
        user_id="engineer_01",
        station_id="STATION-PC-A",
        module_type="SFP28-100G-SR",
        module_id="SN123456",
        operator="Zhang Wei",
        start_time=datetime(2025, 1, 1, 9, 0, 0),
    )


@pytest.fixture
def mock_resource_manager():
    rm = MagicMock()
    opm = MagicMock()
    opm.query.return_value = "-3.50"
    rm.get_instrument.return_value = opm
    dca = MagicMock()
    dca.query.return_value = "3.20"
    rm.get_instrument.side_effect = lambda t: dca if t == "DCA" else opm
    return rm


@pytest.fixture
def mock_db_client():
    db = MagicMock()
    db.save_result.return_value = True
    return db
