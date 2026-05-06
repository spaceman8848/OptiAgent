"""BaseSkill — all skills inherit from this"""
import abc
import logging
import time
from datetime import datetime
from typing import Optional, Dict, Any, List
from shared.models.skill_result import SkillResult, TestStatus

logger = logging.getLogger(__name__)


class BaseSkill(abc.ABC):
    name: str = ""
    description: str = ""
    description_en: str = ""
    parameters: Dict[str, Any] = {}

    def __init__(self, resource_manager=None, db_client=None):
        self.resource_manager = resource_manager
        self.db_client = db_client
        self._start_time = None
        self.session_id: Optional[str] = None

    @abc.abstractmethod
    def execute(self, **kwargs) -> SkillResult:
        pass

    def run(self, session_id: str = None, **kwargs) -> SkillResult:
        self.session_id = session_id
        self._start_time = time.time()
        logger.info(f"[{self.name}] Starting with params: {kwargs}")
        try:
            result = self.execute(**kwargs)
            elapsed = time.time() - self._start_time
            logger.info(
                f"[{self.name}] Completed in {elapsed:.2f}s — {result.status} {result.value}{result.unit}"
            )
            if self.db_client and session_id:
                self._save_result(result, session_id)
            return result
        except Exception as e:
            logger.exception(f"[{self.name}] Error: {e}")
            return SkillResult(
                skill_name=self.name,
                measurement_name=self.name,
                status=TestStatus.ERROR,
                message=str(e),
            )

    def _save_result(self, result: SkillResult, session_id: str):
        try:
            self.db_client.save_result(session_id, result)
        except Exception as e:
            logger.warning(f"[{self.name}] Failed to save result to DB: {e}")

    def get_spec(self, module_type: str, test_item: str) -> tuple:
        """Return (spec_min, spec_max) for a given module type and test item.
        Returns (None, None) if not found."""
        import json
        import os

        specs_dir = os.path.join(os.path.dirname(__file__), "../../../shared/specs")
        # normalize path
        specs_dir = os.path.normpath(specs_dir)
        if not os.path.isdir(specs_dir):
            # try relative to this file
            specs_dir = os.path.join(
                os.path.dirname(os.path.abspath(__file__)), "..", "..", "shared", "specs"
            )
            specs_dir = os.path.normpath(specs_dir)

        if not os.path.isdir(specs_dir):
            logger.warning(f"[{self.name}] Specs directory not found: {specs_dir}")
            return None, None

        for fname in os.listdir(specs_dir):
            if not fname.endswith(".json"):
                continue
            fpath = os.path.join(specs_dir, fname)
            try:
                with open(fpath) as f:
                    data = json.load(f)
                if isinstance(data, list):
                    for entry in data:
                        if entry.get("module_type") == module_type:
                            for spec in entry.get("specs", []):
                                if spec["test_item"] == test_item:
                                    return spec.get("spec_min"), spec.get("spec_max")
                else:
                    if data.get("module_type") == module_type:
                        for spec in data.get("specs", []):
                            if spec["test_item"] == test_item:
                                return spec.get("spec_min"), spec.get("spec_max")
            except Exception as e:
                logger.warning(f"[{self.name}] Error reading spec file {fpath}: {e}")

        return None, None
