"""LockManager — station acquisition locks to prevent concurrent test conflicts."""
import logging
from datetime import datetime, timedelta
from typing import Dict, Optional, Tuple

logger = logging.getLogger(__name__)

LOCK_TIMEOUT_HOURS = 4
LOCK_TIMEOUT = timedelta(hours=LOCK_TIMEOUT_HOURS)


class LockManager:
    """Manages exclusive locks on test stations."""

    def __init__(self):
        # station_id -> (user_id, acquired_at)
        self._locks: Dict[str, Tuple[str, datetime]] = {}

    def acquire_lock(self, station_id: str, user_id: str) -> bool:
        """Attempt to acquire a lock on a station.

        Returns True if lock was acquired, False if station is already locked
        by a different user.
        """
        existing = self._locks.get(station_id)
        if existing:
            holder, acquired_at = existing
            # Check if lock has expired
            if datetime.utcnow() - acquired_at > LOCK_TIMEOUT:
                logger.warning(
                    f"[LockManager] Force-releasing expired lock on {station_id} "
                    f"(held by {holder} for >{LOCK_TIMEOUT_HOURS}h)"
                )
                del self._locks[station_id]
            elif holder == user_id:
                # Same user re-acquires — refresh timestamp
                self._locks[station_id] = (user_id, datetime.utcnow())
                return True
            else:
                logger.info(
                    f"[LockManager] Lock denied: {station_id} is held by {holder}"
                )
                return False

        self._locks[station_id] = (user_id, datetime.utcnow())
        logger.info(f"[LockManager] Lock acquired: {station_id} by {user_id}")
        return True

    def release_lock(self, station_id: str, user_id: str) -> bool:
        """Release a lock on a station.

        Only the lock holder (or an admin passing None) can release.
        Returns True if released.
        """
        existing = self._locks.get(station_id)
        if not existing:
            return False
        holder, _ = existing
        if holder != user_id and user_id != "admin":
            logger.warning(
                f"[LockManager] Release denied: {user_id} tried to release lock held by {holder}"
            )
            return False
        del self._locks[station_id]
        logger.info(f"[LockManager] Lock released: {station_id} by {user_id}")
        return True

    def get_lock_holder(self, station_id: str) -> Optional[str]:
        """Return the user_id of the current lock holder, or None."""
        existing = self._locks.get(station_id)
        if not existing:
            return None
        holder, acquired_at = existing
        if datetime.utcnow() - acquired_at > LOCK_TIMEOUT:
            del self._locks[station_id]
            return None
        return holder

    def list_locks(self) -> Dict[str, Dict]:
        """Return all active locks."""
        result = {}
        now = datetime.utcnow()
        expired = []
        for station_id, (user_id, acquired_at) in self._locks.items():
            if now - acquired_at > LOCK_TIMEOUT:
                expired.append(station_id)
            else:
                result[station_id] = {
                    "user_id": user_id,
                    "acquired_at": acquired_at.isoformat(),
                    "age_minutes": round((now - acquired_at).total_seconds() / 60, 1),
                }
        for station_id in expired:
            logger.info(f"[LockManager] Auto-releasing expired lock: {station_id}")
            del self._locks[station_id]
        return result

    def force_release(self, station_id: str) -> bool:
        """Admin force release a lock."""
        if station_id in self._locks:
            del self._locks[station_id]
            logger.info(f"[LockManager] Force-released lock: {station_id}")
            return True
        return False


# Singleton instance
_lock_manager = LockManager()


def get_lock_manager() -> LockManager:
    return _lock_manager
