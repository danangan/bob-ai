import secrets

from .sqlite import SQLiteStore, now

SALT_BYTES = 32


class SystemDataStore(SQLiteStore):
    """Stores data the app generates for itself."""

    schema = """
    CREATE TABLE IF NOT EXISTS system_data (
        key TEXT PRIMARY KEY,
        value TEXT NOT NULL,
        created_at TEXT NOT NULL
    )
    """

    def get_or_create_salt(self) -> bytes:
        with self._connect() as conn:
            # The API and worker can both get here, so the first one to insert wins
            conn.execute(
                "INSERT INTO system_data (key, value, created_at)"
                " VALUES ('salt', ?, ?) ON CONFLICT (key) DO NOTHING",
                (secrets.token_hex(SALT_BYTES), now()),
            )
            row = conn.execute(
                "SELECT value FROM system_data WHERE key = 'salt'"
            ).fetchone()
        return bytes.fromhex(row["value"])
