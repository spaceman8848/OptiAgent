"""Robot Framework library that wraps Python skill execution."""
import json
import logging
from typing import Optional, Dict, Any

from station.core.resource_manager import ResourceManager
from station.skill_registry import SkillRegistry

logger = logging.getLogger(__name__)


class RFSkillLibrary:
    """Robot Framework keyword library for executing OptiAgent skills."""

    ROBOT_LIBRARY_SCOPE = "SUITE"
    ROBOT_LIBRARY_VERSION = "1.0.0"

    def __init__(self):
        self._resource_manager: Optional[ResourceManager] = None
        self._registry: Optional[SkillRegistry] = None

    def initialize(self, simulation_mode: bool = True) -> None:
        """Initialize the resource manager and skill registry."""
        self._resource_manager = ResourceManager(simulation_mode=simulation_mode)
        self._resource_manager.initialize()
        self._registry = SkillRegistry(resource_manager=self._resource_manager)
        self._registry.auto_discover()
        logger.info(f"[RFSkillLibrary] Initialized with {len(self._registry.list_skills())} skills")

    def cleanup(self) -> None:
        """Cleanup resources."""
        if self._resource_manager:
            self._resource_manager.cleanup()
        logger.info("[RFSkillLibrary] Cleaned up")

    def run_skill(self, skill_name: str, params: Any = None) -> Dict[str, Any]:
        """Execute a skill by name with optional parameters dict.

        Returns a dict representation of SkillResult.
        """
        if self._registry is None:
            self.initialize()

        # Parse params if string (Robot Framework may pass JSON string)
        if isinstance(params, str):
            try:
                params = json.loads(params)
            except Exception:
                params = {}
        if params is None:
            params = {}

        skill = self._registry.get_skill(skill_name)
        if skill is None:
            raise RuntimeError(f"Skill '{skill_name}' not found. Available: {self._registry.list_skills()}")

        result = skill.run(**params)
        return result.model_dump()

    def list_available_skills(self):
        """Return list of available skill names."""
        if self._registry is None:
            self.initialize()
        return self._registry.list_skills()
