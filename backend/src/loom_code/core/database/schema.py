"""The database's version. Alembic manages it from ALEMBIC_USER_VERSION on, and
legacy_upgrade.py before that."""

import threading
from enum import Enum, auto
from functools import cache
from pathlib import Path

from alembic import command
from alembic.config import Config
from alembic.runtime.migration import MigrationContext
from alembic.script import ScriptDirectory
from alembic.script.revision import RevisionError
from alembic.util import CommandError
from sqlalchemy import Connection, Engine, inspect

from .legacy_upgrade import LEGACY_VERSION

MIGRATIONS = Path(__file__).with_name("migrations")

# PRAGMA user_version of a DB that Alembic manages. Apps from before Alembic expect
# LEGACY_VERSION, so they refuse it.
ALEMBIC_USER_VERSION = LEGACY_VERSION + 1


# Alembic keeps the running migration's context in module globals
_migrating = threading.Lock()


class OutdatedDatabaseError(Exception):
    pass


class State(Enum):
    NEW = auto()
    CURRENT = auto()
    OUTDATED = auto()
    UNKNOWN = auto()
    """From a newer app, or broken."""


@cache
def _scripts() -> ScriptDirectory:
    return ScriptDirectory(str(MIGRATIONS))


def head() -> str:
    revision = _scripts().get_current_head()
    assert revision
    return revision


def user_version(conn: Connection) -> int:
    return conn.exec_driver_sql("PRAGMA user_version").scalar_one()


def get_state(conn: Connection) -> State:
    version = user_version(conn)
    if version == ALEMBIC_USER_VERSION:
        revision = MigrationContext.configure(conn).get_current_revision()
        if revision == head():
            return State.CURRENT
        return State.OUTDATED if _is_known(revision) else State.UNKNOWN
    if version > ALEMBIC_USER_VERSION:
        return State.UNKNOWN
    if not inspect(conn).has_table("tasks"):
        return State.NEW if version == 0 else State.UNKNOWN
    return State.OUTDATED


def _is_known(revision: str | None) -> bool:
    if revision is None:
        return True
    try:
        return _scripts().get_revision(revision) is not None
    except CommandError, RevisionError:
        return False


def migrate(conn: Connection):
    """Upgrades to the latest revision, in `conn`'s transaction."""
    config = Config()
    config.set_main_option("script_location", str(MIGRATIONS))
    config.attributes["connection"] = conn
    # Always taken after the DB's lock, so threads can't wait for each other's
    with _migrating:
        command.upgrade(config, "head")
    conn.exec_driver_sql(f"PRAGMA user_version = {ALEMBIC_USER_VERSION}")


def open_schema(engine: Engine, path: Path):
    """Creates the tables of a new DB. Raises OutdatedDatabaseError if it has another
    version: the API and worker upgrade it before they start."""
    with engine.connect() as conn:
        # Locks the DB first, so two processes can't both create the tables
        conn.execution_options(immediate=True)
        with conn.begin():
            state = get_state(conn)
            if state is State.NEW:
                migrate(conn)
            elif state is not State.CURRENT:
                raise OutdatedDatabaseError(
                    f"{path} isn't at version {head()}."
                    " Restart the app, and make sure it's up to date."
                )
