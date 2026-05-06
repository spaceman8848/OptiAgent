"""CheckpointManager — saves/loads test checkpoints to local JSON."""
import json
import logging
import os
from datetime import datetime
from typing import Dict, Optional, Any, List

logger = logging.getLogger(__name__)

DEFAULT_CHECKPOINT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".checkpoints")


class CheckpointManager:
    """Saves checkpoint data to local JSON files as fallback when DB is unavailable."""

    def __init__(self, checkpoint_dir: Optional[str] = None):
        self._dir = checkpoint_dir or DEFAULT_CHECKPOINT_DIR
        os.makedirs(self._dir, exist_ok=True)
        logger.debug(f"[CheckpointManager] Using checkpoint dir: {self._dir}")

    def _path(self, session_id: str) -> str:
        safe_id = session_id.replace("/", "_").replace("\\", "_")
        return os.path.join(self._dir, f"{safe_id}.json")

    def save_checkpoint(
        self,
        session_id: str,
        suite_name: str,
        last_step: str,
        state: Dict[str, Any],
    ) -> None:
        """Save checkpoint data for the given session."""
        data = {
            "session_id": session_id,
            "suite_name": suite_name,
            "last_step": last_step,
            "state": state,
            "saved_at": datetime.utcnow().isoformat(),
        }
        path = self._path(session_id)
        try:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            logger.info(f"[CheckpointManager] Saved checkpoint: {session_id} @ {last_step}")
        except Exception as e:
            logger.error(f"[CheckpointManager] Failed to save checkpoint {session_id}: {e}")

    def load_checkpoint(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Load checkpoint for the given session. Returns None if not found."""
        path = self._path(session_id)
        if not os.path.exists(path):
            return None
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            logger.info(f"[CheckpointManager] Loaded checkpoint: {session_id}")
            return data
        except Exception as e:
            logger.error(f"[CheckpointManager] Failed to load checkpoint {session_id}: {e}")
            return None

    def clear_checkpoint(self, session_id: str) -> bool:
        """Delete the checkpoint file for the given session."""
        path = self._path(session_id)
        if os.path.exists(path):
            try:
                os.remove(path)
                logger.info(f"[CheckpointManager] Cleared checkpoint: {session_id}")
                return True
            except Exception as e:
                logger.error(f"[CheckpointManager] Failed to clear checkpoint {session_id}: {e}")
                return False
        return False

    def list_checkpoints(self) -> List[Dict[str, Any]]:
        """List all saved checkpoints."""
        results = []
        try:
            for fname in os.listdir(self._dir):
                if fname.endswith(".json"):
                    fpath = os.path.join(self._dir, fname)
                    try:
                        with open(fpath, "r", encoding="utf-8") as f:
                            data = json.load(f)
                        results.append({
                            "session_id": data.get("session_id"),
                            "suite_name": data.get("suite_name"),
                            "last_step": data.get("last_step"),
                            "saved_at": data.get("saved_at"),
                        })
                    except Exception:
                        pass
        except Exception as e:
            logger.error(f"[CheckpointManager] Failed to list checkpoints: {e}")
        return results
