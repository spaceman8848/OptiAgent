"""Tests for BaseSkill framework."""
import pytest
from unittest.mock import MagicMock, patch

from shared.models.skill_result import SkillResult, TestStatus
from station.core.base_skill import BaseSkill


class ConcreteSkill(BaseSkill):
    """Minimal concrete skill for testing."""
    name = "concrete_test"
    description = "测试用Skill"

    def __init__(self, return_value=None, raise_error=False, **kwargs):
        super().__init__(**kwargs)
        self._return_value = return_value
        self._raise_error = raise_error

    def execute(self, **kwargs) -> SkillResult:
        if self._raise_error:
            raise RuntimeError("Simulated instrument error")
        if self._return_value is not None:
            return self._return_value
        return SkillResult(
            skill_name=self.name,
            measurement_name="Test Measurement",
            value=kwargs.get("value", 1.23),
            unit=kwargs.get("unit", "dBm"),
            spec_min=kwargs.get("spec_min"),
            spec_max=kwargs.get("spec_max"),
        )


class TestBaseSkillExecution:
    def test_run_calls_execute(self):
        skill = ConcreteSkill()
        result = skill.run()
        assert result.skill_name == "concrete_test"
        assert result.value == 1.23

    def test_run_passes_kwargs_to_execute(self):
        skill = ConcreteSkill()
        result = skill.run(value=5.5, unit="V")
        assert result.value == 5.5
        assert result.unit == "V"

    def test_run_handles_exception(self):
        skill = ConcreteSkill(raise_error=True)
        result = skill.run()
        assert result.status == TestStatus.ERROR
        assert "Simulated instrument error" in result.message

    def test_run_saves_to_db_when_session_given(self, mock_db_client):
        skill = ConcreteSkill(db_client=mock_db_client)
        skill.run(session_id="sess-001")
        mock_db_client.save_result.assert_called_once()
        call_args = mock_db_client.save_result.call_args
        assert call_args[0][0] == "sess-001"

    def test_run_no_db_save_without_session(self, mock_db_client):
        skill = ConcreteSkill(db_client=mock_db_client)
        skill.run()  # no session_id
        mock_db_client.save_result.assert_not_called()

    def test_session_id_is_set(self):
        skill = ConcreteSkill()
        skill.run(session_id="sess-abc")
        assert skill.session_id == "sess-abc"


class TestSpecComparison:
    def test_pass_when_value_in_range(self):
        skill = ConcreteSkill()
        result = skill.run(value=-2.5, spec_min=-8.0, spec_max=3.0)
        assert result.passed is True
        assert result.status == TestStatus.PASS

    def test_fail_when_value_below_min(self):
        skill = ConcreteSkill()
        result = skill.run(value=-9.0, spec_min=-8.0, spec_max=3.0)
        assert result.passed is False
        assert result.status == TestStatus.FAIL

    def test_fail_when_value_above_max(self):
        skill = ConcreteSkill()
        result = skill.run(value=5.0, spec_min=-8.0, spec_max=3.0)
        assert result.passed is False
        assert result.status == TestStatus.FAIL

    def test_no_judgment_without_spec(self):
        skill = ConcreteSkill()
        result = skill.run(value=-2.5)
        # When no spec provided, passed should be None
        assert result.passed is None

    def test_pass_at_boundary_min(self):
        skill = ConcreteSkill()
        result = skill.run(value=-8.0, spec_min=-8.0, spec_max=3.0)
        assert result.passed is True

    def test_pass_at_boundary_max(self):
        skill = ConcreteSkill()
        result = skill.run(value=3.0, spec_min=-8.0, spec_max=3.0)
        assert result.passed is True


class TestSkillResult:
    def test_result_has_timestamp(self, sample_result_pass):
        assert sample_result_pass.timestamp is not None

    def test_result_model_fields(self, sample_result_pass):
        assert sample_result_pass.skill_name == "tx_power_test"
        assert sample_result_pass.value == -2.5
        assert sample_result_pass.unit == "dBm"

    def test_result_serialization(self, sample_result_pass):
        d = sample_result_pass.model_dump()
        assert "skill_name" in d
        assert "value" in d
        assert "status" in d

    def test_error_result_has_no_value(self, sample_result_error):
        assert sample_result_error.value is None
        assert sample_result_error.status == TestStatus.ERROR
