"""IntentEngine — parses natural language into structured intents using Ollama."""
import json
import logging
import os
from typing import Any, Dict, List, Optional

import httpx

logger = logging.getLogger(__name__)

OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://localhost:11434")
OLLAMA_MODEL = os.environ.get("OLLAMA_MODEL", "qwen2.5:14b")

TERMS_PATH = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..", "..", "shared", "terminology", "optics_terms.json"
)
EXAMPLES_PATH = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..", "..", "shared", "few_shots", "examples.json"
)


class IntentEngine:
    """Parses Chinese natural language inputs into skill/suite invocation intents."""

    def __init__(
        self,
        ollama_url: str = None,
        model: str = None,
        terms_path: str = None,
        examples_path: str = None,
    ):
        self._ollama_url = ollama_url or OLLAMA_URL
        self._model = model or OLLAMA_MODEL
        self._terminology: Dict[str, Any] = {}
        self._examples: List[Dict] = []
        self._system_prompt: str = ""
        self._load_resources(terms_path or TERMS_PATH, examples_path or EXAMPLES_PATH)

    def _load_resources(self, terms_path: str, examples_path: str) -> None:
        """Load terminology and few-shot examples."""
        try:
            with open(os.path.normpath(terms_path), encoding="utf-8") as f:
                data = json.load(f)
            for term_entry in data.get("terms", []):
                term = term_entry["term"].upper()
                self._terminology[term] = term_entry
                for alias in term_entry.get("aliases", []):
                    self._terminology[alias.upper()] = term_entry
            logger.info(f"[IntentEngine] Loaded {len(data.get('terms', []))} terminology entries")
        except Exception as e:
            logger.warning(f"[IntentEngine] Failed to load terminology: {e}")

        try:
            with open(os.path.normpath(examples_path), encoding="utf-8") as f:
                data = json.load(f)
            self._examples = data.get("examples", [])
            logger.info(f"[IntentEngine] Loaded {len(self._examples)} few-shot examples")
        except Exception as e:
            logger.warning(f"[IntentEngine] Failed to load examples: {e}")

        self._build_system_prompt()

    def _build_system_prompt(self) -> None:
        """Build the system prompt for Ollama."""
        available_skills = [
            "tx_power_test", "rx_power_test", "extinction_ratio_test", "tdecq_test",
            "eye_diagram_test", "sensitivity_test", "voltage_test", "current_test",
            "power_consumption_test", "module_info_read", "ddm_read", "register_read",
            "set_temperature", "wait_temperature_stable",
        ]
        available_suites = [
            "temp_optical", "temp_electrical", "temp_full", "sensitivity_sweep",
            "power_sweep", "burn_in",
        ]

        few_shot_text = "\n".join([
            f'输入: "{ex["input"]}"\n输出: {json.dumps(ex["intent"], ensure_ascii=False)}'
            for ex in self._examples[:10]
        ])

        self._system_prompt = f"""你是一个光模块测试平台的AI助手，专门解析中文测试指令并将其转换为结构化的测试意图。

## 可用技能 (Skills)
{json.dumps(available_skills, ensure_ascii=False)}

## 可用测试套件 (Test Suites)
{json.dumps(available_suites, ensure_ascii=False)}

## 输出格式
返回JSON格式，字段如下：
- action: "execute_skill" | "execute_suite" | "query" | "generate_report" | "unclear"
- skill_or_suite: 技能名或套件名 (如果不适用则为null)
- params: 参数字典 (如 {{"module_type": "SFP28-100G-SR", "wavelength": 850}})
- confidence: 置信度 0.0-1.0
- type: "skill" | "suite" | "query" | "unclear"
- clarification_needed: 需要澄清的问题 (如果confidence < 0.5)

## 光学术语
- Tx = 发射 = 发送 → tx_power_test
- Rx = 接收 → rx_power_test
- TDECQ = PAM4眼图质量 → tdecq_test
- DDM/DOM = 数字诊断监控 → ddm_read
- 消光比 = ER (Extinction Ratio) → extinction_ratio_test
- 灵敏度 → sensitivity_test
- 高低温/温度测试 → temp_optical suite
- 老化 = 烧机 → burn_in suite

## 示例
{few_shot_text}

只输出JSON，不要其他文字。"""

    def preprocess(self, text: str) -> str:
        """Expand abbreviations and standardize terminology in input text."""
        result = text
        # Sort by length descending to match longer terms first
        for key in sorted(self._terminology.keys(), key=len, reverse=True):
            entry = self._terminology[key]
            full_name = entry.get("full_name", "")
            if key.lower() in result.lower() and full_name:
                # Don't modify, just log the expansion
                logger.debug(f"[IntentEngine] Found term: {key} → {full_name}")
        return result

    async def parse_intent(self, text: str, context: Dict[str, Any] = None) -> Dict[str, Any]:
        """Parse user intent from natural language text.

        Returns dict with: action, skill_or_suite, params, confidence, type
        """
        context = context or {}
        preprocessed = self.preprocess(text)

        # First try rule-based matching for high-confidence cases
        rule_result = self._rule_based_match(preprocessed)
        if rule_result and rule_result.get("confidence", 0) >= 0.9:
            logger.info(f"[IntentEngine] Rule-based match: {rule_result['skill_or_suite']} (conf={rule_result['confidence']})")
            return rule_result

        # Try Ollama
        try:
            intent = await self._call_ollama(preprocessed, context)
            if intent:
                return intent
        except Exception as e:
            logger.warning(f"[IntentEngine] Ollama call failed: {e}, falling back to rule-based")

        # Fallback to rule-based with lower confidence
        if rule_result:
            return rule_result

        return {
            "action": "unclear",
            "skill_or_suite": None,
            "params": {},
            "confidence": 0.3,
            "type": "unclear",
            "clarification_needed": f"我不太理解您的指令「{text}」，请更具体地描述您想要测试的内容，例如：「测Tx功率」、「做高低温光测试」等。",
        }

    def _rule_based_match(self, text: str) -> Optional[Dict[str, Any]]:
        """Simple keyword-based intent matching as fallback."""
        text_lower = text.lower()

        rules = [
            (["tx功率", "发射功率", "发送功率", "tx power", "txpower"], "tx_power_test", "skill"),
            (["rx功率", "接收功率", "rx power", "rxpower"], "rx_power_test", "skill"),
            (["tdecq", "发射机色散"], "tdecq_test", "skill"),
            (["消光比", "extinction ratio", " er "], "extinction_ratio_test", "skill"),
            (["眼图", "eye diagram", "eye pattern"], "eye_diagram_test", "skill"),
            (["灵敏度", "sensitivity", "接收灵敏度"], "sensitivity_test", "skill"),
            (["ddm", "dom", "数字诊断", "实时监控"], "ddm_read", "skill"),
            (["模块信息", "基本信息", "module info", "厂商", "型号", "序列号"], "module_info_read", "skill"),
            (["电压", "voltage", "供电电压"], "voltage_test", "skill"),
            (["电流", "bias", "偏置电流", "偏流"], "current_test", "skill"),
            (["功耗", "power consumption", "耗电"], "power_consumption_test", "skill"),
            (["读寄存器", "写寄存器", "register", "寄存器"], "register_read", "skill"),
            (["高低温", "温度测试", "温变光", "低温高温"], "temp_optical", "suite"),
            (["全温", "全温度"], "temp_full", "suite"),
            (["电气", "电性", "高低温电"], "temp_electrical", "suite"),
            (["灵敏度扫描", "sensitivity sweep"], "sensitivity_sweep", "suite"),
            (["功率扫描", "power sweep"], "power_sweep", "suite"),
            (["老化", "burn in", "burn-in", "烧机", "aging"], "burn_in", "suite"),
            (["设置温度", "设温", "set temperature"], "set_temperature", "skill"),
            (["等待稳定", "温度稳定", "wait stable"], "wait_temperature_stable", "skill"),
        ]

        for keywords, target, intent_type in rules:
            for kw in keywords:
                if kw in text_lower:
                    action = "execute_suite" if intent_type == "suite" else "execute_skill"
                    return {
                        "action": action,
                        "skill_or_suite": target,
                        "params": {},
                        "confidence": 0.88,
                        "type": intent_type,
                    }

        # Query patterns
        for kw in ["工位", "站点", "可用", "状态", "哪些"]:
            if kw in text_lower:
                return {
                    "action": "query",
                    "skill_or_suite": None,
                    "params": {"query_type": "station_status"},
                    "confidence": 0.85,
                    "type": "query",
                }

        for kw in ["报告", "report"]:
            if kw in text_lower:
                return {
                    "action": "generate_report",
                    "skill_or_suite": None,
                    "params": {},
                    "confidence": 0.85,
                    "type": "query",
                }

        return None

    async def _call_ollama(self, text: str, context: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Call Ollama API to parse intent."""
        messages = [
            {"role": "system", "content": self._system_prompt},
        ]

        # Add context if available
        if context.get("module_type"):
            messages.append({
                "role": "user",
                "content": f"当前模块类型: {context['module_type']}",
            })
            messages.append({"role": "assistant", "content": "已了解当前模块类型。"})

        messages.append({"role": "user", "content": text})

        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(
                f"{self._ollama_url}/api/chat",
                json={
                    "model": self._model,
                    "messages": messages,
                    "stream": False,
                    "format": "json",
                },
            )
            resp.raise_for_status()
            data = resp.json()

        content = data.get("message", {}).get("content", "")
        logger.debug(f"[IntentEngine] Ollama response: {content[:200]}")

        # Parse JSON response
        try:
            intent = json.loads(content)
            # Validate required fields
            if "action" not in intent:
                intent["action"] = "unclear"
            if "confidence" not in intent:
                intent["confidence"] = 0.5
            if "type" not in intent:
                intent["type"] = "unclear"
            if "params" not in intent:
                intent["params"] = {}
            return intent
        except json.JSONDecodeError as e:
            logger.warning(f"[IntentEngine] Failed to parse Ollama JSON response: {e}")
            return None
