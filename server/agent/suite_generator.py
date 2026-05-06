"""SuiteGenerator — generates Robot Framework suites from natural language using Ollama."""
import logging
import os
import re
from typing import List, Optional

import httpx

logger = logging.getLogger(__name__)

OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://localhost:11434")
OLLAMA_MODEL = os.environ.get("OLLAMA_MODEL", "qwen2.5:14b")

AVAILABLE_KEYWORDS = [
    "Setup Test Environment",
    "Teardown Test Environment",
    "Run Skill And Check",
    "Set Temperature And Wait",
    "Measure Optical Parameters",
    "Measure Electrical Parameters",
    "Log Test Result",
]

AVAILABLE_SKILLS = [
    "tx_power_test", "rx_power_test", "extinction_ratio_test", "tdecq_test",
    "eye_diagram_test", "sensitivity_test", "ddm_read", "module_info_read",
    "voltage_test", "current_test", "power_consumption_test",
    "register_read", "set_temperature", "wait_temperature_stable",
]


class SuiteGenerator:
    """Generates Robot Framework .robot files from natural language descriptions."""

    def __init__(self, ollama_url: str = None, model: str = None):
        self._ollama_url = ollama_url or OLLAMA_URL
        self._model = model or OLLAMA_MODEL

    async def generate(
        self,
        description: str,
        station_capabilities: List[str] = None,
        available_keywords: List[str] = None,
    ) -> str:
        """Generate a .robot suite file from a natural language description.

        Returns the Robot Framework file content as a string.
        """
        station_capabilities = station_capabilities or AVAILABLE_SKILLS
        available_keywords = available_keywords or AVAILABLE_KEYWORDS

        prompt = self._build_prompt(description, station_capabilities, available_keywords)

        # Try Ollama
        try:
            content = await self._call_ollama(prompt)
            if content and self.validate(content):
                return content
        except Exception as e:
            logger.warning(f"[SuiteGenerator] Ollama call failed: {e}, generating template")

        # Fallback: generate template
        return self._generate_template(description, station_capabilities)

    def validate(self, robot_content: str) -> bool:
        """Basic validation of generated .robot content."""
        required_sections = ["*** Settings ***", "*** Test Cases ***"]
        for section in required_sections:
            if section not in robot_content:
                logger.warning(f"[SuiteGenerator] Missing required section: {section}")
                return False
        # Check for at least one test case
        if not re.search(r"^\S.*\n(\s+\[|    )", robot_content, re.MULTILINE):
            logger.warning("[SuiteGenerator] No test cases found")
            return False
        return True

    def _build_prompt(
        self, description: str, capabilities: List[str], keywords: List[str]
    ) -> str:
        return f"""你是Robot Framework测试套件生成专家，为光模块测试平台生成测试套件。

## 任务描述
{description}

## 可用技能 (可在 Run Skill And Check 中使用)
{', '.join(capabilities)}

## 可用关键字 (来自 common_keywords.robot)
{chr(10).join(f'- {kw}' for kw in keywords)}

## 要求
1. 生成完整的 .robot 文件，包含 *** Settings ***, *** Variables ***, *** Test Cases ***
2. 必须引用 resources/common_keywords.robot
3. 每个测试用例必须有 [Documentation] 和 [Tags]
4. 变量名用 ${{大写_下划线}} 格式
5. 只使用上述可用关键字和技能

请直接输出 .robot 文件内容，不要其他说明。"""

    async def _call_ollama(self, prompt: str) -> Optional[str]:
        """Call Ollama to generate suite content."""
        async with httpx.AsyncClient(timeout=60.0) as client:
            resp = await client.post(
                f"{self._ollama_url}/api/generate",
                json={
                    "model": self._model,
                    "prompt": prompt,
                    "stream": False,
                },
            )
            resp.raise_for_status()
            data = resp.json()
        content = data.get("response", "")
        # Strip markdown code fences if present
        content = re.sub(r"^```(?:robot|robotframework)?\n?", "", content, flags=re.MULTILINE)
        content = re.sub(r"\n?```$", "", content, flags=re.MULTILINE)
        return content.strip()

    def _generate_template(self, description: str, capabilities: List[str]) -> str:
        """Generate a basic template when Ollama is unavailable."""
        suite_name = description[:50].replace("\n", " ")
        skills_str = "\n".join([
            f"    ${{result}}=    Run Skill And Check    {skill}"
            for skill in capabilities[:5]
        ])
        return f"""*** Settings ***
Documentation    Generated suite: {suite_name}
Resource         resources/common_keywords.robot
Suite Setup      Setup Test Environment    ${{MODULE_TYPE}}
Suite Teardown   Teardown Test Environment
Test Timeout     2 hours

*** Variables ***
${{MODULE_TYPE}}    SFP28-100G-SR

*** Test Cases ***
Generated Test
    [Documentation]    {suite_name}
    [Tags]    generated
    ${{info}}=    Run Skill And Check    module_info_read
    Log    Module: ${{info['extra']['vendor_name']}} ${{info['extra']['vendor_pn']}}    INFO
{skills_str}
"""
