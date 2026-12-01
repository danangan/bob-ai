from ..plugins.base import PluginStatus
from .sqlite import SQLiteStore, now


class PluginStore(SQLiteStore):
    """Stores the user's plugin settings. Plugins are disabled by default."""

    schema = """
    CREATE TABLE IF NOT EXISTS plugins (
        plugin_id TEXT PRIMARY KEY,
        status TEXT NOT NULL CHECK (status IN ('enabled', 'disabled')),
        updated_at TEXT NOT NULL
    )
    """

    def get_status(self, plugin_id: str) -> PluginStatus:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT status FROM plugins WHERE plugin_id = ?", (plugin_id,)
            ).fetchone()
        return PluginStatus(row["status"]) if row else PluginStatus.DISABLED

    def save_status(self, plugin_id: str, status: PluginStatus):
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO plugins (plugin_id, status, updated_at) VALUES (?, ?, ?)"
                " ON CONFLICT (plugin_id) DO UPDATE SET status = excluded.status,"
                " updated_at = excluded.updated_at",
                (plugin_id, status, now()),
            )
