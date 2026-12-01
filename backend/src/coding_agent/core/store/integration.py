from ..integrations.base import IntegrationStatus
from .sqlite import SQLiteStore, now


class IntegrationStore(SQLiteStore):
    """Stores the user's integration settings. Integrations are disabled by default."""

    schema = """
    CREATE TABLE IF NOT EXISTS integrations (
        integration_id TEXT PRIMARY KEY,
        status TEXT NOT NULL CHECK (status IN ('enabled', 'disabled')),
        updated_at TEXT NOT NULL
    )
    """

    def get_status(self, integration_id: str) -> IntegrationStatus:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT status FROM integrations WHERE integration_id = ?",
                (integration_id,),
            ).fetchone()
        return IntegrationStatus(row["status"]) if row else IntegrationStatus.DISABLED

    def save_status(self, integration_id: str, status: IntegrationStatus):
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO integrations (integration_id, status, updated_at) VALUES (?, ?, ?)"
                " ON CONFLICT (integration_id) DO UPDATE SET status = excluded.status,"
                " updated_at = excluded.updated_at",
                (integration_id, status, now()),
            )
