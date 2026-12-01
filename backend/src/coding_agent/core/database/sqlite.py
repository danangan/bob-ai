import sqlite3
from collections.abc import Generator
from contextlib import closing, contextmanager
from datetime import UTC, datetime
from pathlib import Path

# How long to wait for the other process (API or worker) to finish writing
BUSY_TIMEOUT_SECONDS = 30


def to_text(time: datetime) -> str:
    """`time` must be in UTC."""
    # Fixed width, so timestamps sort correctly as text
    return time.isoformat(timespec="microseconds")


def now() -> str:
    return to_text(datetime.now(UTC))


def contains(*columns: str) -> str:
    """SQL for whether any of the columns contains some text, which is a parameter for
    each column. Empty text matches any column that isn't NULL. Only ignores the case of
    ASCII letters."""
    matches = " OR ".join(f"instr(lower({column}), lower(?))" for column in columns)
    return f"({matches})"


class SQLiteStore:
    schema: str

    def __init__(self, path: Path):
        self._path = path
        path.parent.mkdir(parents=True, exist_ok=True)
        self._prepare()
        with self._connect() as conn:
            conn.executescript(self.schema)
        # user_config has secrets. SQLite gives its journal the same permissions.
        path.chmod(0o600)

    def _prepare(self):
        """Runs before the schema, such as to check the DB's version."""

    @contextmanager
    def _connect(self) -> Generator[sqlite3.Connection]:
        # The API calls this from several threads, which can't share a connection
        with closing(sqlite3.connect(self._path, timeout=BUSY_TIMEOUT_SECONDS)) as conn:
            conn.row_factory = sqlite3.Row
            with conn:
                yield conn

    @contextmanager
    def _transaction(self) -> Generator[sqlite3.Connection]:
        """Locks the DB first, so what it reads can't change before it writes."""
        with self._connect() as conn:
            conn.execute("BEGIN IMMEDIATE")
            yield conn

    def _get_page(
        self,
        columns: str,
        source: str,
        order: str,
        limit: int,
        offset: int,
        params: tuple = (),
    ) -> dict:
        """Returns a page of rows, and the total number of rows. `source` is what comes
        after FROM, which `params` are for."""
        with self._connect() as conn:
            # Both queries have to see the same rows
            conn.execute("BEGIN")
            rows = conn.execute(
                f"SELECT {columns} FROM {source} ORDER BY {order} LIMIT ? OFFSET ?",
                (*params, limit, offset),
            ).fetchall()
            total = conn.execute(f"SELECT COUNT(*) FROM {source}", params).fetchone()[0]
        return {"items": [dict(row) for row in rows], "total": total}
