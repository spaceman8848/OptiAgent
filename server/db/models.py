"""SQLAlchemy 2.x async models for OptiAgent server."""
from datetime import datetime
from typing import Optional

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
)
from sqlalchemy.orm import DeclarativeBase, relationship


class Base(DeclarativeBase):
    pass


class TestSessionModel(Base):
    __tablename__ = "test_sessions"

    session_id = Column(String(36), primary_key=True)
    user_id = Column(String(100), nullable=False, index=True)
    station_id = Column(String(100), nullable=True)
    module_id = Column(String(200), nullable=True)
    module_type = Column(String(100), nullable=True)
    start_time = Column(DateTime, nullable=False, default=datetime.utcnow)
    end_time = Column(DateTime, nullable=True)
    status = Column(String(20), nullable=False, default="active")
    operator = Column(String(100), nullable=False, default="")
    context_data = Column(JSON, nullable=True, default=dict)
    conversation_history = Column(JSON, nullable=True, default=list)

    results = relationship("TestResultModel", back_populates="session", lazy="selectin")
    checkpoints = relationship("CheckpointModel", back_populates="session", lazy="selectin")

    __table_args__ = (
        Index("ix_test_sessions_user_status", "user_id", "status"),
        Index("ix_test_sessions_station", "station_id"),
        Index("ix_test_sessions_start_time", "start_time"),
    )


class TestResultModel(Base):
    __tablename__ = "test_results"

    result_id = Column(Integer, primary_key=True, autoincrement=True)
    session_id = Column(String(36), ForeignKey("test_sessions.session_id"), nullable=False)
    skill_name = Column(String(100), nullable=False)
    measurement_name = Column(String(200), nullable=False)
    value = Column(Float, nullable=True)
    unit = Column(String(20), nullable=False, default="")
    spec_min = Column(Float, nullable=True)
    spec_max = Column(Float, nullable=True)
    passed = Column(Boolean, nullable=True)
    status = Column(String(20), nullable=False, default="PASS")
    message = Column(Text, nullable=False, default="")
    timestamp = Column(DateTime, nullable=False, default=datetime.utcnow)
    extra_data = Column(JSON, nullable=True, default=dict)

    session = relationship("TestSessionModel", back_populates="results")

    __table_args__ = (
        Index("ix_test_results_session_id", "session_id"),
        Index("ix_test_results_skill_name", "skill_name"),
        Index("ix_test_results_timestamp", "timestamp"),
        Index("ix_test_results_passed", "passed"),
    )


class CheckpointModel(Base):
    __tablename__ = "checkpoints"

    id = Column(Integer, primary_key=True, autoincrement=True)
    session_id = Column(String(36), ForeignKey("test_sessions.session_id"), nullable=False)
    suite_name = Column(String(200), nullable=False)
    last_step = Column(String(500), nullable=False)
    completed_conditions = Column(JSON, nullable=True, default=dict)
    saved_state = Column(JSON, nullable=True, default=dict)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)

    session = relationship("TestSessionModel", back_populates="checkpoints")

    __table_args__ = (
        Index("ix_checkpoints_session_id", "session_id"),
    )


class ModuleSpecModel(Base):
    __tablename__ = "module_specs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    module_type = Column(String(100), nullable=False, index=True)
    test_item = Column(String(100), nullable=False)
    spec_min = Column(Float, nullable=True)
    spec_max = Column(Float, nullable=True)
    unit = Column(String(20), nullable=False, default="")
    standard_ref = Column(String(200), nullable=True)
    condition = Column(String(200), nullable=True)

    __table_args__ = (
        Index("ix_module_specs_module_type_item", "module_type", "test_item"),
    )


class TerminologyModel(Base):
    __tablename__ = "terminology"

    id = Column(Integer, primary_key=True, autoincrement=True)
    term = Column(String(100), nullable=False, unique=True, index=True)
    aliases = Column(JSON, nullable=True, default=list)
    full_name = Column(String(500), nullable=False, default="")
    description = Column(Text, nullable=False, default="")
    related_skills = Column(JSON, nullable=True, default=list)


class StationRegistryModel(Base):
    __tablename__ = "station_registry"

    station_id = Column(String(100), primary_key=True)
    hostname = Column(String(200), nullable=False)
    ip = Column(String(50), nullable=False, default="")
    location = Column(String(200), nullable=False, default="")
    capabilities = Column(JSON, nullable=True, default=list)
    instruments = Column(JSON, nullable=True, default=list)
    status = Column(String(20), nullable=False, default="online")
    last_heartbeat = Column(DateTime, nullable=True)
    current_user = Column(String(100), nullable=True)
    port = Column(Integer, nullable=False, default=8001)

    __table_args__ = (
        Index("ix_station_registry_status", "status"),
    )
