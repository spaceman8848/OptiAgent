from pydantic import BaseModel
from typing import Optional, Any, Dict
from datetime import datetime
from enum import Enum


class TestStatus(str, Enum):
    PASS = "PASS"
    FAIL = "FAIL"
    ERROR = "ERROR"
    SKIP = "SKIP"
    RUNNING = "RUNNING"


class SkillResult(BaseModel):
    skill_name: str
    measurement_name: str
    value: Optional[float] = None
    raw_value: Optional[Any] = None
    unit: str = ""
    spec_min: Optional[float] = None
    spec_max: Optional[float] = None
    passed: Optional[bool] = None
    status: TestStatus = TestStatus.PASS
    message: str = ""
    timestamp: Optional[datetime] = None
    extra: Dict[str, Any] = {}

    def model_post_init(self, __context):
        if self.timestamp is None:
            self.timestamp = datetime.utcnow()
        if self.value is not None and self.spec_min is not None and self.spec_max is not None:
            self.passed = self.spec_min <= self.value <= self.spec_max
            self.status = TestStatus.PASS if self.passed else TestStatus.FAIL
