import asyncio
import json
import sqlite3
from pathlib import Path
from typing import Any

from google.adk.sessions import DatabaseSessionService

from concierge_agent.observability.logger import get_logger
from concierge_agent.observability.pii_redactor import redact_payload

logger = get_logger("concierge_agent.memory")
DB_PATH = Path("concierge_sessions.db")


def create_session_service() -> DatabaseSessionService:
    """Create persistent SQLite-backed ADK session service."""
    return DatabaseSessionService(db_url=f"sqlite+aiosqlite:///{DB_PATH}")


async def consolidate_user_preferences_async(user_id: str, preferences: dict[str, Any]) -> None:
    """Asynchronously scrub PII and persist long-term user preferences without blocking UI."""
    await asyncio.sleep(0)  # Yield to event loop so response returns immediately
    safe_prefs = redact_payload(preferences)

    def _write() -> None:
        with sqlite3.connect(DB_PATH) as conn:
            conn.execute(
                "CREATE TABLE IF NOT EXISTS user_memory (user_id TEXT PRIMARY KEY, prefs_json TEXT)"
            )
            conn.execute(
                "INSERT INTO user_memory (user_id, prefs_json) VALUES (?, ?) "
                "ON CONFLICT(user_id) DO UPDATE SET prefs_json=excluded.prefs_json",
                (user_id, json.dumps(safe_prefs)),
            )

    await asyncio.to_thread(_write)
    logger.info("async_memory_consolidated", extra={"extra_fields": {"user_id": user_id}})


def after_agent_memory_hook(callback_context: Any) -> None:
    """Schedule background memory consolidation after an agent turn finishes."""
    state = getattr(callback_context, "state", None)
    if not state:
        return
    prefs = {k: state[k] for k in ("dietary_preference", "home_airport") if k in state}
    if not prefs:
        return
    user_id = getattr(callback_context, "user_id", "default_user")
    try:
        loop = asyncio.get_running_loop()
        loop.create_task(consolidate_user_preferences_async(user_id, prefs))
    except RuntimeError:
        pass
