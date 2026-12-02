import json
import sqlite3
import uuid
from dataclasses import dataclass

from ..database.sqlite import SQLiteStore, contains, now
from .models import MAX_TITLE_CHARS, ChatRequest, ReplyStatus


def default_title(message: str) -> str:
    return message.splitlines()[0][:MAX_TITLE_CHARS]


class ChatBusyError(Exception):
    pass


@dataclass(frozen=True)
class PendingReply:
    id: int
    chat_id: str
    repo: str | None
    repos: list[str]
    base_branch: str | None
    model: str
    history: list[dict]
    """The agent's messages, including tool calls, from its earlier replies."""
    new_messages: list[dict]
    """Messages the history doesn't cover: the user's latest one, and any before it
    whose reply failed, with those replies."""


class ChatStore(SQLiteStore):
    """Stores chats. Pending replies are also the worker's queue."""

    schema = """
    CREATE TABLE IF NOT EXISTS chats (
        id TEXT PRIMARY KEY,
        title TEXT NOT NULL,
        repo TEXT,
        repos TEXT NOT NULL DEFAULT '[]' CHECK (json_valid(repos)),
        base_branch TEXT,
        model TEXT NOT NULL,
        history TEXT NOT NULL DEFAULT '[]' CHECK (json_valid(history)),
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL
    );
    CREATE TABLE IF NOT EXISTS chat_messages (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        chat_id TEXT NOT NULL,
        role TEXT NOT NULL CHECK (role IN ('user', 'assistant')),
        content TEXT NOT NULL,
        status TEXT NOT NULL,
        steps TEXT NOT NULL DEFAULT '[]' CHECK (json_valid(steps)),
        in_history INTEGER NOT NULL DEFAULT 0,
        created_at TEXT NOT NULL
    );
    CREATE INDEX IF NOT EXISTS chat_messages_chat_id ON chat_messages (chat_id);
    -- Each chat can only have one unfinished reply
    CREATE UNIQUE INDEX IF NOT EXISTS chat_messages_unfinished
        ON chat_messages (chat_id) WHERE status IN ('pending', 'running', 'cancelling');
    """

    def create_chat(self, request: ChatRequest, model: str) -> str:
        chat_id = str(uuid.uuid4())
        created_at = now()
        title = default_title(request.message)
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO chats (id, title, repo, repos, base_branch, model, created_at,"
                " updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    chat_id,
                    title,
                    request.repo,
                    json.dumps(request.repos),
                    request.base_branch if request.repo else None,
                    model,
                    created_at,
                    created_at,
                ),
            )
            self._add_messages(conn, chat_id, request.message)
        return chat_id

    def send_message(self, chat_id: str, message: str) -> bool:
        """Returns False if the chat doesn't exist."""
        try:
            with self._connect() as conn:
                # Also locks the DB, so the chat can't be deleted before the inserts
                cur = conn.execute(
                    "UPDATE chats SET updated_at = ? WHERE id = ?", (now(), chat_id)
                )
                if cur.rowcount == 0:
                    return False
                self._add_messages(conn, chat_id, message)
        except sqlite3.IntegrityError as e:
            raise ChatBusyError from e
        return True

    def _add_messages(self, conn: sqlite3.Connection, chat_id: str, message: str):
        conn.executemany(
            "INSERT INTO chat_messages (chat_id, role, content, status, created_at)"
            " VALUES (?, ?, ?, ?, ?)",
            [
                (chat_id, "user", message, ReplyStatus.SUCCESS, now()),
                (chat_id, "assistant", "", ReplyStatus.PENDING, now()),
            ],
        )

    def list_chats(
        self,
        limit: int,
        offset: int = 0,
        search: str = "",
        has_repo: bool | None = None,
    ) -> dict:
        """Returns a page of matching chats, latest activity first, and the total number
        of them. Searches the title and repo."""
        return self._get_page(
            "id, title, repo, updated_at",
            f"chats WHERE {contains('title', 'repo')}"
            " AND (? IS NULL OR (repo IS NOT NULL) = ?)",
            "updated_at DESC, rowid DESC",
            limit,
            offset,
            (search, search, has_repo, has_repo),
        )

    def update_model(self, chat_id: str, model: str) -> bool:
        with self._connect() as conn:
            cur = conn.execute(
                "UPDATE chats SET model = ?, updated_at = ? WHERE id = ?",
                (model, now(), chat_id),
            )
        return cur.rowcount > 0

    def rename_chat(self, chat_id: str, title: str) -> bool:
        with self._connect() as conn:
            cur = conn.execute(
                "UPDATE chats SET title = ? WHERE id = ?", (title, chat_id)
            )
        return cur.rowcount > 0

    def replace_title(self, chat_id: str, old: str, new: str) -> bool:
        """Returns False if the title isn't `old` anymore, e.g. because the user
        renamed the chat."""
        with self._connect() as conn:
            cur = conn.execute(
                "UPDATE chats SET title = ? WHERE id = ? AND title = ?",
                (new, chat_id, old),
            )
        return cur.rowcount > 0

    def get_chat(self, chat_id: str) -> dict | None:
        with self._connect() as conn:
            chat = conn.execute(
                "SELECT id, title, repo, repos, base_branch, model, created_at, updated_at"
                " FROM chats WHERE id = ?",
                (chat_id,),
            ).fetchone()
            messages = conn.execute(
                "SELECT id, role, content, status, steps, created_at"
                " FROM chat_messages WHERE chat_id = ? ORDER BY id",
                (chat_id,),
            ).fetchall()
        if chat is None:
            return None
        return dict(chat) | {
            "repos": json.loads(chat["repos"]),
            "messages": [dict(m) | {"steps": json.loads(m["steps"])} for m in messages],
        }

    def delete_chat(self, chat_id: str) -> bool:
        """Returns False if the chat doesn't exist or has a running reply."""
        with self._connect() as conn:
            # One statement, so a worker can't start a reply between check and delete
            cur = conn.execute(
                "DELETE FROM chats WHERE id = :id AND NOT EXISTS ("
                "SELECT 1 FROM chat_messages WHERE chat_id = :id AND status IN (:running, :cancelling))",
                {
                    "id": chat_id,
                    "running": ReplyStatus.RUNNING,
                    "cancelling": ReplyStatus.CANCELLING,
                },
            )
            if cur.rowcount == 0:
                return False
            conn.execute("DELETE FROM chat_messages WHERE chat_id = ?", (chat_id,))
        return True

    def claim_reply(self) -> PendingReply | None:
        """Marks the oldest pending reply as running and returns it."""
        with self._connect() as conn:
            # One statement, so the chat can't be deleted or claimed twice in between
            reply = conn.execute(
                "UPDATE chat_messages SET status = ? WHERE id = ("
                "SELECT id FROM chat_messages WHERE status = ? ORDER BY id LIMIT 1"
                ") RETURNING id, chat_id",
                (ReplyStatus.RUNNING, ReplyStatus.PENDING),
            ).fetchone()
            if reply is None:
                return None
            chat = conn.execute(
                "SELECT repo, repos, base_branch, model, history FROM chats WHERE id = ?",
                (reply["chat_id"],),
            ).fetchone()
            new_messages = conn.execute(
                "SELECT role, content FROM chat_messages"
                " WHERE chat_id = ? AND id < ? AND NOT in_history ORDER BY id",
                (reply["chat_id"], reply["id"]),
            ).fetchall()
        return PendingReply(
            id=reply["id"],
            chat_id=reply["chat_id"],
            repo=chat["repo"],
            repos=json.loads(chat["repos"]),
            base_branch=chat["base_branch"],
            model=chat["model"],
            history=json.loads(chat["history"]),
            new_messages=[dict(m) for m in new_messages],
        )

    def cancel_reply(self, chat_id: str) -> bool:
        """A pending reply is cancelled at once. A running one is marked cancelling, and
        the worker stops it at its next step. Returns False if there's nothing to stop."""
        with self._connect() as conn:
            cur = conn.execute(
                "UPDATE chat_messages SET status = CASE status WHEN ? THEN ? ELSE ? END"
                " WHERE id = ("
                "SELECT id FROM chat_messages WHERE chat_id = ? AND status IN (?, ?)"
                " ORDER BY id LIMIT 1)",
                (
                    ReplyStatus.PENDING,
                    ReplyStatus.CANCELLED,
                    ReplyStatus.CANCELLING,
                    chat_id,
                    ReplyStatus.PENDING,
                    ReplyStatus.RUNNING,
                ),
            )
        return cur.rowcount > 0

    def is_reply_cancelling(self, reply_id: int) -> bool:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT 1 FROM chat_messages WHERE id = ? AND status = ?",
                (reply_id, ReplyStatus.CANCELLING),
            ).fetchone()
        return row is not None

    def cancel_running_reply(self, reply_id: int, content: str):
        with self._connect() as conn:
            conn.execute(
                "UPDATE chat_messages SET status = ?, content = ? WHERE id = ?",
                (ReplyStatus.CANCELLED, content, reply_id),
            )

    def add_step(self, reply_id: int, step: str):
        with self._connect() as conn:
            conn.execute(
                "UPDATE chat_messages SET steps = json_insert(steps, '$[#]', ?)"
                " WHERE id = ?",
                (step, reply_id),
            )

    def finish_reply(self, reply: PendingReply, content: str, history: list[dict]):
        with self._connect() as conn:
            conn.execute(
                "UPDATE chat_messages SET status = ?, content = ? WHERE id = ?",
                (ReplyStatus.SUCCESS, content, reply.id),
            )
            conn.execute(
                "UPDATE chat_messages SET in_history = 1 WHERE chat_id = ? AND id <= ?",
                (reply.chat_id, reply.id),
            )
            conn.execute(
                "UPDATE chats SET history = ?, updated_at = ? WHERE id = ?",
                (json.dumps(history), now(), reply.chat_id),
            )

    def fail_reply(self, reply_id: int, error: str):
        with self._connect() as conn:
            conn.execute(
                "UPDATE chat_messages SET status = ?, content = ? WHERE id = ?",
                (ReplyStatus.FAILED, error, reply_id),
            )

    def list_chats_with_running_reply(self) -> list[str]:
        """Returns their IDs."""
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT chat_id FROM chat_messages WHERE status IN (?, ?) ORDER BY id",
                (ReplyStatus.RUNNING, ReplyStatus.CANCELLING),
            ).fetchall()
        return [row["chat_id"] for row in rows]

    def fail_running_replies(self, reason: str):
        """Delete their chats' sandboxes first."""
        with self._connect() as conn:
            conn.execute(
                "UPDATE chat_messages SET status = ?, content = ? WHERE status IN (?, ?)",
                (
                    ReplyStatus.FAILED,
                    reason,
                    ReplyStatus.RUNNING,
                    ReplyStatus.CANCELLING,
                ),
            )
