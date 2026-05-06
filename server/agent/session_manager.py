"""SessionManager — in-memory session store (Redis-replaceable)."""
import logging
from datetime import datetime
from typing import Dict, List, Optional

from shared.models.skill_result import SkillResult
from shared.models.test_session import TestSession, SessionStatus

logger = logging.getLogger(__name__)


class SessionManager:
    """Manages user test sessions in memory."""

    def __init__(self):
        # user_id -> TestSession
        self._sessions: Dict[str, TestSession] = {}
        # session_id -> List[SkillResult]
        self._results: Dict[str, List[SkillResult]] = {}

    def create_session(self, user_id: str, **kwargs) -> TestSession:
        """Create a new session for a user (replaces existing)."""
        session = TestSession(user_id=user_id, **kwargs)
        self._sessions[user_id] = session
        logger.info(f"[SessionManager] Created session {session.session_id} for user {user_id}")
        return session

    def get_session(self, user_id: str) -> Optional[TestSession]:
        """Get the current session for a user."""
        return self._sessions.get(user_id)

    def get_or_create_session(self, user_id: str) -> TestSession:
        """Get existing session or create a new one."""
        session = self._sessions.get(user_id)
        if session is None or session.status in (
            SessionStatus.COMPLETED,
            SessionStatus.FAILED,
            SessionStatus.INTERRUPTED,
        ):
            session = self.create_session(user_id)
        return session

    def get_session_by_id(self, session_id: str) -> Optional[TestSession]:
        """Look up a session by session_id (slower, iterates all)."""
        for session in self._sessions.values():
            if session.session_id == session_id:
                return session
        return None

    def update_session(self, session_id: str, **kwargs) -> bool:
        """Update session attributes."""
        for session in self._sessions.values():
            if session.session_id == session_id:
                for key, value in kwargs.items():
                    if hasattr(session, key):
                        setattr(session, key, value)
                logger.debug(f"[SessionManager] Updated session {session_id}: {list(kwargs.keys())}")
                return True
        return False

    def update_session_by_user(self, user_id: str, **kwargs) -> bool:
        """Update session attributes by user_id."""
        session = self._sessions.get(user_id)
        if session:
            for key, value in kwargs.items():
                if hasattr(session, key):
                    setattr(session, key, value)
            return True
        return False

    def append_message(self, user_id: str, role: str, content: str) -> bool:
        """Append a message to the conversation history."""
        session = self._sessions.get(user_id)
        if session:
            session.conversation_history.append({"role": role, "content": content})
            return True
        return False

    def close_session(self, user_id: str, status: SessionStatus = SessionStatus.COMPLETED) -> bool:
        """Mark a session as closed."""
        session = self._sessions.get(user_id)
        if session:
            session.status = status
            session.end_time = datetime.utcnow()
            logger.info(f"[SessionManager] Closed session {session.session_id} (status={status})")
            return True
        return False

    def delete_session(self, user_id: str) -> bool:
        """Delete a session."""
        if user_id in self._sessions:
            session_id = self._sessions[user_id].session_id
            del self._sessions[user_id]
            logger.info(f"[SessionManager] Deleted session {session_id} for user {user_id}")
            return True
        return False

    def save_result(self, session_id: str, result: SkillResult) -> None:
        """Save a skill result for a session."""
        if session_id not in self._results:
            self._results[session_id] = []
        self._results[session_id].append(result)

    def get_results(self, session_id: str) -> List[SkillResult]:
        """Get all results for a session."""
        return self._results.get(session_id, [])

    def list_sessions(self) -> list:
        """List all active sessions."""
        return list(self._sessions.values())


# Singleton
_session_manager = SessionManager()


def get_session_manager() -> SessionManager:
    return _session_manager
