import json
import re
import sqlite3
from dataclasses import dataclass
from uuid import uuid4

from ..database.sqlite import SQLiteStore, now
from .base import IntegrationStatus
from .models import InstanceSettings


class NameTakenError(Exception):
    pass


def get_slug(name: str) -> str:
    """The part of its tools' names that comes from an instance's name."""
    return re.sub(r"[ _-]+", "_", name.lower()).strip("_")


@dataclass(frozen=True)
class Instance:
    id: str
    integration_id: str
    name: str
    status: IntegrationStatus
    secrets: dict[str, str]
    static: dict[str, str]

    @property
    def slug(self) -> str:
        return get_slug(self.name)


class InstanceStore(SQLiteStore):
    """Stores the instances of integrations. It only has the names of their secrets and
    variables, not their values."""

    schema = """
    CREATE TABLE IF NOT EXISTS integration_instances (
        id TEXT PRIMARY KEY,
        integration_id TEXT NOT NULL,
        name TEXT NOT NULL,
        slug TEXT NOT NULL,
        status TEXT NOT NULL CHECK (status IN ('enabled', 'disabled')),
        secrets TEXT NOT NULL CHECK (json_valid(secrets)),
        static TEXT NOT NULL CHECK (json_valid(static)),
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL,
        UNIQUE (integration_id, slug)
    )
    """

    def list_instances(self) -> list[Instance]:
        """Oldest first."""
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT id, integration_id, name, status, secrets, static"
                " FROM integration_instances ORDER BY created_at, rowid"
            ).fetchall()
        return [
            Instance(
                row["id"],
                row["integration_id"],
                row["name"],
                IntegrationStatus(row["status"]),
                json.loads(row["secrets"]),
                json.loads(row["static"]),
            )
            for row in rows
        ]

    def create(self, integration_id: str, settings: InstanceSettings) -> str:
        """Raises NameTakenError if its tools would have another instance's names."""
        instance_id = str(uuid4())
        time = now()
        try:
            with self._connect() as conn:
                conn.execute(
                    "INSERT INTO integration_instances (id, integration_id, name, slug,"
                    " status, secrets, static, created_at, updated_at)"
                    " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (instance_id, integration_id, *_to_row(settings), time, time),
                )
        except sqlite3.IntegrityError as e:
            raise NameTakenError from e
        return instance_id

    def update(self, instance_id: str, settings: InstanceSettings) -> bool:
        """Returns False if it doesn't exist. Raises NameTakenError, like create."""
        try:
            with self._connect() as conn:
                cur = conn.execute(
                    "UPDATE integration_instances SET name = ?, slug = ?, status = ?,"
                    " secrets = ?, static = ?, updated_at = ? WHERE id = ?",
                    (*_to_row(settings), now(), instance_id),
                )
        except sqlite3.IntegrityError as e:
            raise NameTakenError from e
        return cur.rowcount > 0

    def delete(self, instance_id: str) -> bool:
        """Returns False if it doesn't exist."""
        with self._connect() as conn:
            cur = conn.execute(
                "DELETE FROM integration_instances WHERE id = ?", (instance_id,)
            )
        return cur.rowcount > 0


def _to_row(settings: InstanceSettings) -> tuple[str, ...]:
    return (
        settings.name,
        get_slug(settings.name),
        settings.status,
        json.dumps(settings.secrets),
        json.dumps(settings.static),
    )
