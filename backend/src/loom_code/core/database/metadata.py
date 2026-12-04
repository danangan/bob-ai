"""Every table, which Alembic compares with the database."""

from ..chats import tables as _chats  # noqa: F401
from ..integrations import tables as _integrations  # noqa: F401
from ..settings import tables as _settings  # noqa: F401
from ..skills import tables as _skills  # noqa: F401
from ..tasks import tables as _tasks  # noqa: F401
from ..variables import tables as _variables  # noqa: F401
from . import system_data as _system_data  # noqa: F401
from .orm import Base

metadata = Base.metadata
