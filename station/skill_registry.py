"""SkillRegistry — auto-discovers and manages all BaseSkill subclasses."""
import importlib
import inspect
import logging
import os
import pkgutil
from typing import Dict, List, Optional

from station.core.base_skill import BaseSkill

logger = logging.getLogger(__name__)

SKILLS_ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "skills")


class SkillRegistry:
    """Registry that auto-discovers all BaseSkill subclasses in the skills/ directory."""

    def __init__(self, resource_manager=None, db_client=None):
        self._skills: Dict[str, BaseSkill] = {}
        self._resource_manager = resource_manager
        self._db_client = db_client

    def auto_discover(self) -> int:
        """Scan skills/ directory and register all BaseSkill subclasses.
        Returns number of skills registered."""
        count = 0
        skills_package = "station.skills"

        # Walk through all subpackages of station.skills
        skills_dir = SKILLS_ROOT
        for pkg_info in pkgutil.walk_packages(
            path=[skills_dir],
            prefix=skills_package + ".",
            onerror=lambda x: None,
        ):
            module_name = pkg_info.name
            try:
                module = importlib.import_module(module_name)
                for name, obj in inspect.getmembers(module, inspect.isclass):
                    if (
                        issubclass(obj, BaseSkill)
                        and obj is not BaseSkill
                        and obj.__module__ == module_name
                        and hasattr(obj, "name")
                        and obj.name
                    ):
                        skill_name = obj.name
                        instance = obj(
                            resource_manager=self._resource_manager,
                            db_client=self._db_client,
                        )
                        self._skills[skill_name] = instance
                        logger.debug(f"[SkillRegistry] Registered: {skill_name} ({name})")
                        count += 1
            except Exception as e:
                logger.warning(f"[SkillRegistry] Failed to load module {module_name}: {e}")

        logger.info(f"[SkillRegistry] Auto-discovered {count} skills: {list(self._skills.keys())}")
        return count

    def register(self, skill_class: type) -> None:
        """Manually register a skill class."""
        instance = skill_class(
            resource_manager=self._resource_manager,
            db_client=self._db_client,
        )
        self._skills[skill_class.name] = instance
        logger.info(f"[SkillRegistry] Manually registered: {skill_class.name}")

    def get_skill(self, name: str) -> Optional[BaseSkill]:
        """Get a skill instance by name."""
        return self._skills.get(name)

    def list_skills(self) -> List[str]:
        """Return list of all registered skill names."""
        return list(self._skills.keys())

    def get_skill_info(self) -> List[Dict]:
        """Return metadata for all registered skills."""
        result = []
        for name, skill in self._skills.items():
            result.append({
                "name": name,
                "description": skill.description,
                "description_en": skill.description_en,
                "parameters": skill.parameters,
            })
        return result
