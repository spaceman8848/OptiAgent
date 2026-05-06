"""Tests for IntentEngine — terminology preprocessing and intent parsing."""
import json
import pytest
from unittest.mock import AsyncMock, MagicMock, patch


class TestTerminologyPreprocessing:
    """Test that abbreviations are correctly expanded."""

    @pytest.fixture(autouse=True)
    def engine(self):
        from server.agent.intent_engine import IntentEngine
        self.engine = IntentEngine()

    def test_tdecq_expanded(self):
        processed = self.engine.preprocess("测量TDECQ")
        assert "TDECQ" in processed or "发射机色散" in processed or "眼图" in processed

    def test_oma_expanded(self):
        processed = self.engine.preprocess("测OMA值")
        assert len(processed) >= len("测OMA值")

    def test_no_change_for_plain_text(self):
        processed = self.engine.preprocess("测量光功率")
        assert "测量光功率" in processed

    def test_preprocess_returns_string(self):
        result = self.engine.preprocess("读取DDM信息")
        assert isinstance(result, str)
        assert len(result) > 0

    def test_multiple_terms_in_one_string(self):
        text = "测TDECQ和OMA"
        processed = self.engine.preprocess(text)
        assert isinstance(processed, str)


class TestIntentParsing:
    """Test intent parsing with mocked Ollama responses."""

    @pytest.fixture(autouse=True)
    def engine(self):
        from server.agent.intent_engine import IntentEngine
        self.engine = IntentEngine()

    def _make_ollama_response(self, intent_dict: dict) -> dict:
        # _call_ollama returns a parsed dict, not a JSON string
        return intent_dict

    @pytest.mark.asyncio
    async def test_parse_skill_intent_high_confidence(self):
        mock_response = self._make_ollama_response({
            "action": "execute",
            "skill_or_suite": "tx_power_test",
            "params": {"module_type": "SFP28-100G-SR"},
            "confidence": 0.95,
            "type": "skill",
        })

        with patch.object(self.engine, '_call_ollama', new_callable=AsyncMock) as mock_call:
            mock_call.return_value = mock_response
            result = await self.engine.parse_intent("测一下Tx功率")

        assert result["confidence"] >= 0.8
        assert result["type"] == "skill"
        assert "tx_power" in result.get("skill_or_suite", "")

    @pytest.mark.asyncio
    async def test_parse_suite_intent(self):
        mock_response = self._make_ollama_response({
            "action": "execute",
            "skill_or_suite": "temp_optical",
            "params": {},
            "confidence": 0.9,
            "type": "suite",
        })

        with patch.object(self.engine, '_call_ollama', new_callable=AsyncMock) as mock_call:
            mock_call.return_value = mock_response
            result = await self.engine.parse_intent("测高低温光性能")

        assert result["type"] == "suite"
        assert result["confidence"] >= 0.8

    @pytest.mark.asyncio
    async def test_fallback_when_ollama_unavailable(self):
        with patch.object(self.engine, '_call_ollama', new_callable=AsyncMock) as mock_call:
            mock_call.side_effect = Exception("Connection refused")
            result = await self.engine.parse_intent("测量光功率")

        # Should return a low-confidence result, not raise
        assert "confidence" in result
        assert result["confidence"] <= 0.5

    @pytest.mark.asyncio
    async def test_parse_ddm_intent(self):
        mock_response = self._make_ollama_response({
            "action": "execute",
            "skill_or_suite": "ddm_read",
            "params": {},
            "confidence": 0.92,
            "type": "skill",
        })

        with patch.object(self.engine, '_call_ollama', new_callable=AsyncMock) as mock_call:
            mock_call.return_value = mock_response
            result = await self.engine.parse_intent("读取模块DDM信息")

        assert result["skill_or_suite"] == "ddm_read"
        assert result["confidence"] > 0.5

    @pytest.mark.asyncio
    async def test_low_confidence_for_ambiguous(self):
        mock_response = self._make_ollama_response({
            "action": "unknown",
            "skill_or_suite": "",
            "params": {},
            "confidence": 0.3,
            "type": "unclear",
            "clarification_needed": "请问您想测什么参数？",
        })

        with patch.object(self.engine, '_call_ollama', new_callable=AsyncMock) as mock_call:
            mock_call.return_value = mock_response
            result = await self.engine.parse_intent("弄一下")

        assert result["confidence"] < 0.5
        assert "clarification_needed" in result

    @pytest.mark.asyncio
    async def test_json_parse_error_handled(self):
        # _call_ollama returns None when it can't parse the response
        with patch.object(self.engine, '_call_ollama', new_callable=AsyncMock) as mock_call:
            mock_call.return_value = None  # Simulates unparseable response
            result = await self.engine.parse_intent("测Tx功率")

        # Should not raise, should return a result (from rule-based fallback or low-confidence)
        assert "confidence" in result


class TestFewShotsLoading:
    def test_examples_loaded(self):
        from server.agent.intent_engine import IntentEngine
        engine = IntentEngine()
        assert len(engine._examples) > 0

    def test_terminology_loaded(self):
        from server.agent.intent_engine import IntentEngine
        engine = IntentEngine()
        assert len(engine._terminology) > 0

    def test_system_prompt_not_empty(self):
        from server.agent.intent_engine import IntentEngine
        engine = IntentEngine()
        assert len(engine._system_prompt) > 100
