"""Common async database query functions."""
import logging
from datetime import datetime
from typing import Any, Dict, List, Optional

from sqlalchemy import select, update, delete
from sqlalchemy.ext.asyncio import AsyncSession

from server.db.models import (
    TestSessionModel,
    TestResultModel,
    CheckpointModel,
    ModuleSpecModel,
    TerminologyModel,
    StationRegistryModel,
)
from shared.models.skill_result import SkillResult
from shared.models.station_info import StationInfo, StationStatus, InstrumentInfo
from shared.models.test_session import TestSession, SessionStatus

logger = logging.getLogger(__name__)


# ─── Test Sessions ────────────────────────────────────────────────────────────


async def get_session(db: AsyncSession, session_id: str) -> Optional[TestSession]:
    """Get a test session by ID."""
    result = await db.execute(
        select(TestSessionModel).where(TestSessionModel.session_id == session_id)
    )
    row = result.scalar_one_or_none()
    if row is None:
        return None
    return _row_to_session(row)


async def create_session(db: AsyncSession, session: TestSession) -> TestSession:
    """Create a new test session."""
    row = TestSessionModel(
        session_id=session.session_id,
        user_id=session.user_id,
        station_id=session.station_id,
        module_id=session.module_id,
        module_type=session.module_type,
        start_time=session.start_time,
        status=session.status.value,
        operator=session.operator,
        context_data=session.context,
        conversation_history=session.conversation_history,
    )
    db.add(row)
    await db.commit()
    await db.refresh(row)
    return session


async def update_session(db: AsyncSession, session_id: str, **kwargs) -> bool:
    """Update session fields."""
    update_data = {}
    if "status" in kwargs and hasattr(kwargs["status"], "value"):
        kwargs["status"] = kwargs["status"].value
    if "context" in kwargs:
        update_data["context_data"] = kwargs.pop("context")
    update_data.update(kwargs)

    result = await db.execute(
        update(TestSessionModel)
        .where(TestSessionModel.session_id == session_id)
        .values(**update_data)
    )
    await db.commit()
    return result.rowcount > 0


# ─── Test Results ─────────────────────────────────────────────────────────────


async def save_result(db: AsyncSession, session_id: str, result: SkillResult) -> None:
    """Save a skill result to the database."""
    row = TestResultModel(
        session_id=session_id,
        skill_name=result.skill_name,
        measurement_name=result.measurement_name,
        value=result.value,
        unit=result.unit,
        spec_min=result.spec_min,
        spec_max=result.spec_max,
        passed=result.passed,
        status=result.status.value,
        message=result.message,
        timestamp=result.timestamp or datetime.utcnow(),
        extra_data=result.extra,
    )
    db.add(row)
    await db.commit()


async def get_results_by_session(db: AsyncSession, session_id: str) -> List[Dict[str, Any]]:
    """Get all test results for a session."""
    result = await db.execute(
        select(TestResultModel)
        .where(TestResultModel.session_id == session_id)
        .order_by(TestResultModel.timestamp)
    )
    rows = result.scalars().all()
    return [_result_row_to_dict(r) for r in rows]


# ─── Stations ─────────────────────────────────────────────────────────────────


async def get_station(db: AsyncSession, station_id: str) -> Optional[StationInfo]:
    """Get station info by ID."""
    result = await db.execute(
        select(StationRegistryModel).where(StationRegistryModel.station_id == station_id)
    )
    row = result.scalar_one_or_none()
    if row is None:
        return None
    return _row_to_station(row)


async def list_stations(db: AsyncSession) -> List[StationInfo]:
    """List all registered stations."""
    result = await db.execute(select(StationRegistryModel))
    rows = result.scalars().all()
    return [_row_to_station(r) for r in rows]


async def upsert_station(db: AsyncSession, station: StationInfo) -> None:
    """Insert or update a station registration."""
    existing = await db.execute(
        select(StationRegistryModel).where(StationRegistryModel.station_id == station.station_id)
    )
    row = existing.scalar_one_or_none()

    instruments_data = [i.model_dump() for i in station.instruments]

    if row is None:
        row = StationRegistryModel(
            station_id=station.station_id,
            hostname=station.hostname,
            ip=station.ip,
            location=station.location,
            capabilities=station.capabilities,
            instruments=instruments_data,
            status=station.status.value,
            last_heartbeat=station.last_heartbeat or datetime.utcnow(),
            current_user=station.current_user,
            port=station.port,
        )
        db.add(row)
    else:
        row.hostname = station.hostname
        row.ip = station.ip
        row.location = station.location
        row.capabilities = station.capabilities
        row.instruments = instruments_data
        row.status = station.status.value
        row.last_heartbeat = datetime.utcnow()
        row.port = station.port

    await db.commit()


async def update_heartbeat(db: AsyncSession, station_id: str) -> bool:
    """Update station heartbeat timestamp."""
    result = await db.execute(
        update(StationRegistryModel)
        .where(StationRegistryModel.station_id == station_id)
        .values(last_heartbeat=datetime.utcnow(), status="online")
    )
    await db.commit()
    return result.rowcount > 0


# ─── Checkpoints ──────────────────────────────────────────────────────────────


async def save_checkpoint(
    db: AsyncSession,
    session_id: str,
    suite_name: str,
    last_step: str,
    state: Dict[str, Any],
) -> None:
    """Save or update a checkpoint."""
    existing = await db.execute(
        select(CheckpointModel).where(
            CheckpointModel.session_id == session_id,
            CheckpointModel.suite_name == suite_name,
        )
    )
    row = existing.scalar_one_or_none()

    if row is None:
        row = CheckpointModel(
            session_id=session_id,
            suite_name=suite_name,
            last_step=last_step,
            saved_state=state,
            created_at=datetime.utcnow(),
        )
        db.add(row)
    else:
        row.last_step = last_step
        row.saved_state = state
        row.created_at = datetime.utcnow()

    await db.commit()


async def get_checkpoint(
    db: AsyncSession, session_id: str, suite_name: str = None
) -> Optional[Dict[str, Any]]:
    """Get checkpoint for a session, optionally filtered by suite."""
    query = select(CheckpointModel).where(CheckpointModel.session_id == session_id)
    if suite_name:
        query = query.where(CheckpointModel.suite_name == suite_name)
    query = query.order_by(CheckpointModel.created_at.desc())

    result = await db.execute(query)
    row = result.scalar_one_or_none()
    if row is None:
        return None
    return {
        "session_id": row.session_id,
        "suite_name": row.suite_name,
        "last_step": row.last_step,
        "state": row.saved_state,
        "created_at": row.created_at.isoformat() if row.created_at else None,
    }


# ─── Module Specs ─────────────────────────────────────────────────────────────


async def get_specs_for_module(
    db: AsyncSession, module_type: str
) -> List[Dict[str, Any]]:
    """Get all specs for a module type."""
    result = await db.execute(
        select(ModuleSpecModel).where(ModuleSpecModel.module_type == module_type)
    )
    rows = result.scalars().all()
    return [
        {
            "test_item": r.test_item,
            "spec_min": r.spec_min,
            "spec_max": r.spec_max,
            "unit": r.unit,
            "standard_ref": r.standard_ref,
            "condition": r.condition,
        }
        for r in rows
    ]


# ─── Terminology ──────────────────────────────────────────────────────────────


async def search_terminology(db: AsyncSession, query: str) -> List[Dict[str, Any]]:
    """Search terminology by term or alias."""
    result = await db.execute(
        select(TerminologyModel).where(
            TerminologyModel.term.ilike(f"%{query}%")
        )
    )
    rows = result.scalars().all()
    return [
        {
            "term": r.term,
            "aliases": r.aliases,
            "full_name": r.full_name,
            "description": r.description,
            "related_skills": r.related_skills,
        }
        for r in rows
    ]


# ─── Helpers ──────────────────────────────────────────────────────────────────


def _row_to_session(row: TestSessionModel) -> TestSession:
    return TestSession(
        session_id=row.session_id,
        user_id=row.user_id,
        station_id=row.station_id,
        module_id=row.module_id,
        module_type=row.module_type,
        start_time=row.start_time,
        end_time=row.end_time,
        status=SessionStatus(row.status),
        operator=row.operator or "",
        context=row.context_data or {},
        conversation_history=row.conversation_history or [],
    )


def _row_to_station(row: StationRegistryModel) -> StationInfo:
    instruments = []
    for i in (row.instruments or []):
        instruments.append(InstrumentInfo(**i) if isinstance(i, dict) else i)
    return StationInfo(
        station_id=row.station_id,
        hostname=row.hostname,
        ip=row.ip or "",
        location=row.location or "",
        capabilities=row.capabilities or [],
        instruments=instruments,
        status=StationStatus(row.status),
        last_heartbeat=row.last_heartbeat,
        current_user=row.current_user,
        port=row.port,
    )


def _result_row_to_dict(row: TestResultModel) -> Dict[str, Any]:
    return {
        "result_id": row.result_id,
        "session_id": row.session_id,
        "skill_name": row.skill_name,
        "measurement_name": row.measurement_name,
        "value": row.value,
        "unit": row.unit,
        "spec_min": row.spec_min,
        "spec_max": row.spec_max,
        "passed": row.passed,
        "status": row.status,
        "message": row.message,
        "timestamp": row.timestamp.isoformat() if row.timestamp else None,
        "extra": row.extra_data or {},
    }
