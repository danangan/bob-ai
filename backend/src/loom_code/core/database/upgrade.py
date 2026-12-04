"""Upgrades the database to the latest Alembic revision, first with legacy_upgrade.py
if it's from before Alembic."""

import os
import sqlite3
import tempfile
from contextlib import closing
from pathlib import Path

from . import legacy_upgrade
from .engine import BUSY_TIMEOUT_SECONDS, create_sqlite_engine
from .schema import State, get_state, head, migrate, user_version


def needs_upgrade(path: Path) -> bool:
    if not path.exists():
        return False
    with create_sqlite_engine(path).connect() as conn, conn.begin():
        return get_state(conn) is State.OUTDATED


def upgrade(path: Path):
    """Backs up the database, then upgrades it or changes nothing. No worker may be
    running, since it and its run need the old tables."""
    with create_sqlite_engine(path).connect() as conn:
        # Locks the DB first, so the backup has everything
        conn.execution_options(immediate=True)
        with conn.begin():
            # Another process may have just upgraded it
            if get_state(conn) is not State.OUTDATED:
                return
            _back_up(path)
            if user_version(conn) < legacy_upgrade.LEGACY_VERSION:
                driver_connection = conn.connection.driver_connection
                assert isinstance(driver_connection, sqlite3.Connection)
                legacy_upgrade.upgrade(driver_connection)
            migrate(conn)


def backup_path(path: Path) -> Path:
    return path.with_name(f"{path.name}.before-{head()}")


def _back_up(path: Path):
    # mkstemp makes it private, since the settings include encrypted secrets
    fd, temp_path = tempfile.mkstemp(dir=path.parent)
    os.close(fd)
    try:
        with (
            closing(sqlite3.connect(path, timeout=BUSY_TIMEOUT_SECONDS)) as source,
            closing(sqlite3.connect(temp_path)) as backup,
        ):
            source.backup(backup)
        os.replace(temp_path, backup_path(path))
    except BaseException:
        os.unlink(temp_path)
        raise
