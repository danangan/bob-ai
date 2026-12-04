from sqlalchemy import CheckConstraint, Index, case, func, select, text
from sqlalchemy.orm import Mapped, column_property, mapped_column

from ..database.orm import Base, JSONText, rowid
from .models import TaskStatus


class Run(Base):
    __tablename__ = "runs"
    __table_args__ = (
        Index("runs_task_id", "task_id", "started_at"),
        # Each task can only have one unfinished run
        Index(
            "runs_unfinished",
            "task_id",
            unique=True,
            sqlite_where=text("status IN ('running', 'cancelling')"),
        ),
    )

    id: Mapped[str] = mapped_column(primary_key=True)
    task_id: Mapped[str]
    status: Mapped[str]
    result: Mapped[str | None]
    started_at: Mapped[str]
    finished_at: Mapped[str | None]


class Task(Base):
    """A task has runs, and a run has logs."""

    __tablename__ = "tasks"
    __table_args__ = (
        CheckConstraint("json_valid(repos)"),
        CheckConstraint("timeout_minutes > 0"),
        CheckConstraint("queued IN (0, 1)"),
    )

    id: Mapped[str] = mapped_column(primary_key=True)
    title: Mapped[str | None]
    instruction: Mapped[str]
    system_prompt: Mapped[str | None]
    """None for the default."""
    repo: Mapped[str | None]
    repos: Mapped[list[str]] = mapped_column(JSONText, server_default="[]")
    base_branch: Mapped[str | None]
    """Unused: the agent works from each repository's default branch."""
    model: Mapped[str | None]
    timeout_minutes: Mapped[int] = mapped_column(server_default="15")
    queued: Mapped[bool] = mapped_column()
    schedule: Mapped[str | None] = mapped_column()
    """Cron, or None for a one-time task."""
    timezone: Mapped[str | None]
    next_run_at: Mapped[str | None]
    created_at: Mapped[str]
    updated_at: Mapped[str]

    # Not stored, so it can't differ from its latest run's
    status: Mapped[str] = column_property(
        case(
            (queued, TaskStatus.PENDING.value),
            else_=func.coalesce(
                select(Run.status)
                .where(Run.task_id == id)
                .order_by(Run.started_at.desc(), rowid(Run).desc())
                .limit(1)
                .correlate_except(Run)
                .scalar_subquery(),
                case(
                    (schedule.is_(None), TaskStatus.CANCELLED.value),
                    else_=TaskStatus.SCHEDULED.value,
                ),
            ),
        )
    )


class Log(Base):
    __tablename__ = "logs"
    __table_args__ = (
        Index("logs_run_id", "run_id"),
        CheckConstraint("json_valid(log)"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    """Also the order they were added in."""
    run_id: Mapped[str]
    log: Mapped[dict] = mapped_column(JSONText)
