from dataclasses import dataclass, field

from ..database.sqlite import SQLiteStore, now
from ..security.encryption import DecryptionError, SecretCipher


@dataclass(frozen=True)
class Variable:
    value: str = field(repr=False)
    secret: bool


class VariableStore(SQLiteStore):
    """Stores the user's secrets, which are encrypted, and variables, which aren't.
    Doesn't know what they're used for."""

    schema = """
    CREATE TABLE IF NOT EXISTS variables (
        name TEXT PRIMARY KEY,
        value TEXT NOT NULL,
        secret INTEGER NOT NULL CHECK (secret IN (0, 1)),
        updated_at TEXT NOT NULL
    )
    """

    def __init__(self, path, cipher: SecretCipher):
        super().__init__(path)
        self._cipher = cipher

    def list_variables(self) -> list[dict]:
        """Sorted by name. A secret's value is None."""
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT name, CASE WHEN secret THEN NULL ELSE value END AS value,"
                " secret, updated_at FROM variables ORDER BY name"
            ).fetchall()
        return [dict(row) | {"secret": bool(row["secret"])} for row in rows]

    def get(self, name: str) -> Variable | None:
        """Raises DecryptionError if it's a secret that can't be decrypted."""
        with self._connect() as conn:
            row = conn.execute(
                "SELECT value, secret FROM variables WHERE name = ?", (name,)
            ).fetchone()
        if row is None:
            return None
        if not row["secret"]:
            return Variable(row["value"], secret=False)
        try:
            return Variable(self._cipher.decrypt(row["value"]), secret=True)
        except DecryptionError as e:
            raise DecryptionError(f"Could not decrypt {name}, save it again") from e

    def save(self, name: str, variable: Variable):
        """Replaces both the value and the type, so a secret can't become a variable
        without entering its value again."""
        value = variable.value
        if variable.secret:
            value = self._cipher.encrypt(value)
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO variables (name, value, secret, updated_at)"
                " VALUES (?, ?, ?, ?) ON CONFLICT (name) DO UPDATE SET"
                " value = excluded.value, secret = excluded.secret,"
                " updated_at = excluded.updated_at",
                (name, value, variable.secret, now()),
            )

    def delete(self, name: str) -> bool:
        """Returns False if it doesn't exist."""
        with self._connect() as conn:
            cur = conn.execute("DELETE FROM variables WHERE name = ?", (name,))
        return cur.rowcount > 0
