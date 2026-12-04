import uuid
from dataclasses import dataclass

from sqlalchemy import case, delete, exists, func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..database.orm import contains, now, rowid
from ..database.store import Store, rows_changed
from .models import MAX_TITLE_CHARS, ChatRequest, ReplyStatus
from .tables import Chat, ChatMessage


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


class ChatStore(Store):
    """Stores chats. Pending replies are also the worker's queue."""

    def create_chat(self, request: ChatRequest, model: str) -> str:
        chat_id = str(uuid.uuid4())
        created_at = now()
        with self._session() as session:
            session.add(
                Chat(
                    id=chat_id,
                    title=default_title(request.message),
                    repo=request.repo,
                    repos=request.repos,
                    base_branch=request.base_branch if request.repo else None,
                    model=model,
                    created_at=created_at,
                    updated_at=created_at,
                )
            )
            _add_messages(session, chat_id, request.message)
        return chat_id

    def send_message(self, chat_id: str, message: str) -> bool:
        """Returns False if the chat doesn't exist."""
        try:
            with self._session() as session:
                # Also locks the DB, so the chat can't be deleted before the inserts
                if not _update_chat(session, chat_id, updated_at=now()):
                    return False
                _add_messages(session, chat_id, message)
        except IntegrityError as e:
            raise ChatBusyError from e
        return True

    def list_chats(
        self,
        limit: int,
        offset: int = 0,
        search: str = "",
        has_repo: bool | None = None,
    ) -> dict:
        """Returns a page of matching chats, latest activity first, and the total number
        of them. Searches the title and repo."""
        query = select(Chat.id, Chat.title, Chat.repo, Chat.updated_at).where(
            contains(search, Chat.title, Chat.repo)
        )
        if has_repo is not None:
            query = query.where(
                Chat.repo.is_not(None) if has_repo else Chat.repo.is_(None)
            )
        order = (Chat.updated_at.desc(), rowid(Chat).desc())
        return self._get_page(query, order, limit, offset)

    def update_model(self, chat_id: str, model: str) -> bool:
        with self._session() as session:
            return _update_chat(session, chat_id, model=model, updated_at=now())

    def rename_chat(self, chat_id: str, title: str) -> bool:
        with self._session() as session:
            return _update_chat(session, chat_id, title=title)

    def replace_title(self, chat_id: str, old: str, new: str) -> bool:
        """Returns False if the title isn't `old` anymore, e.g. because the user
        renamed the chat."""
        with self._session() as session:
            statement = (
                update(Chat)
                .where(Chat.id == chat_id, Chat.title == old)
                .values(title=new)
            )
            return rows_changed(session, statement) > 0

    def get_chat(self, chat_id: str) -> dict | None:
        with self._session() as session:
            chat = session.execute(
                select(
                    Chat.id,
                    Chat.title,
                    Chat.repo,
                    Chat.repos,
                    Chat.base_branch,
                    Chat.model,
                    Chat.created_at,
                    Chat.updated_at,
                ).where(Chat.id == chat_id)
            ).first()
            messages = session.execute(
                select(
                    ChatMessage.id,
                    ChatMessage.role,
                    ChatMessage.content,
                    ChatMessage.status,
                    ChatMessage.steps,
                    ChatMessage.created_at,
                )
                .where(ChatMessage.chat_id == chat_id)
                .order_by(ChatMessage.id)
            ).mappings()
            if chat is None:
                return None
            return dict(chat._mapping) | {"messages": [dict(m) for m in messages]}

    def delete_chat(self, chat_id: str) -> bool:
        """Returns False if the chat doesn't exist or has a running reply."""
        running = exists().where(
            ChatMessage.chat_id == chat_id,
            ChatMessage.status.in_((ReplyStatus.RUNNING, ReplyStatus.CANCELLING)),
        )
        with self._session() as session:
            # One statement, so a worker can't start a reply between check and delete
            if not rows_changed(
                session, delete(Chat).where(Chat.id == chat_id, ~running)
            ):
                return False
            rows_changed(
                session, delete(ChatMessage).where(ChatMessage.chat_id == chat_id)
            )
        return True

    def claim_reply(self) -> PendingReply | None:
        """Marks the oldest pending reply as running and returns it."""
        oldest = (
            select(ChatMessage.id)
            .where(ChatMessage.status == ReplyStatus.PENDING)
            .order_by(ChatMessage.id)
            .limit(1)
            .scalar_subquery()
        )
        with self._session() as session:
            # One statement, so the chat can't be deleted or claimed twice in between
            reply = session.execute(
                update(ChatMessage)
                .where(ChatMessage.id == oldest)
                .values(status=ReplyStatus.RUNNING)
                .returning(ChatMessage.id, ChatMessage.chat_id),
                execution_options={"synchronize_session": False},
            ).first()
            if reply is None:
                return None
            reply_id, chat_id = reply
            chat = session.get_one(Chat, chat_id)
            new_messages = session.execute(
                select(ChatMessage.role, ChatMessage.content)
                .where(
                    ChatMessage.chat_id == chat_id,
                    ChatMessage.id < reply_id,
                    ~ChatMessage.in_history,
                )
                .order_by(ChatMessage.id)
            ).mappings()
            return PendingReply(
                id=reply_id,
                chat_id=chat_id,
                repo=chat.repo,
                repos=chat.repos,
                base_branch=chat.base_branch,
                model=chat.model,
                history=chat.history,
                new_messages=[dict(m) for m in new_messages],
            )

    def cancel_reply(self, chat_id: str) -> bool:
        """A pending reply is cancelled at once. A running one is marked cancelling, and
        the worker stops it at its next step. Returns False if there's nothing to stop."""
        oldest = (
            select(ChatMessage.id)
            .where(
                ChatMessage.chat_id == chat_id,
                ChatMessage.status.in_((ReplyStatus.PENDING, ReplyStatus.RUNNING)),
            )
            .order_by(ChatMessage.id)
            .limit(1)
            .scalar_subquery()
        )
        status = case(
            (ChatMessage.status == ReplyStatus.PENDING, ReplyStatus.CANCELLED.value),
            else_=ReplyStatus.CANCELLING.value,
        )
        with self._session() as session:
            statement = (
                update(ChatMessage)
                .where(ChatMessage.id == oldest)
                .values(status=status)
            )
            return rows_changed(session, statement) > 0

    def is_reply_cancelling(self, reply_id: int) -> bool:
        with self._session() as session:
            found = session.scalar(
                select(ChatMessage.id).where(
                    ChatMessage.id == reply_id,
                    ChatMessage.status == ReplyStatus.CANCELLING,
                )
            )
        return found is not None

    def cancel_running_reply(self, reply_id: int, content: str):
        with self._session() as session:
            _update_message(
                session, reply_id, status=ReplyStatus.CANCELLED, content=content
            )

    def add_step(self, reply_id: int, step: str):
        with self._session() as session:
            _update_message(
                session,
                reply_id,
                steps=func.json_insert(ChatMessage.steps, "$[#]", step),
            )

    def finish_reply(self, reply: PendingReply, content: str, history: list[dict]):
        with self._session() as session:
            _update_message(
                session, reply.id, status=ReplyStatus.SUCCESS, content=content
            )
            rows_changed(
                session,
                update(ChatMessage)
                .where(ChatMessage.chat_id == reply.chat_id, ChatMessage.id <= reply.id)
                .values(in_history=True),
            )
            _update_chat(session, reply.chat_id, history=history, updated_at=now())

    def fail_reply(self, reply_id: int, error: str):
        with self._session() as session:
            _update_message(session, reply_id, status=ReplyStatus.FAILED, content=error)

    def list_chats_with_running_reply(self) -> list[str]:
        """Returns their IDs."""
        with self._session() as session:
            return list(
                session.scalars(
                    select(ChatMessage.chat_id)
                    .where(ChatMessage.status.in_(_RUNNING))
                    .order_by(ChatMessage.id)
                )
            )

    def fail_running_replies(self, reason: str):
        """Delete their chats' sandboxes first."""
        with self._session() as session:
            rows_changed(
                session,
                update(ChatMessage)
                .where(ChatMessage.status.in_(_RUNNING))
                .values(status=ReplyStatus.FAILED, content=reason),
            )


_RUNNING = (ReplyStatus.RUNNING, ReplyStatus.CANCELLING)


def _add_messages(session: Session, chat_id: str, message: str):
    session.add_all(
        [
            ChatMessage(
                chat_id=chat_id,
                role="user",
                content=message,
                status=ReplyStatus.SUCCESS,
                created_at=now(),
            ),
            ChatMessage(
                chat_id=chat_id,
                role="assistant",
                content="",
                status=ReplyStatus.PENDING,
                created_at=now(),
            ),
        ]
    )


def _update_chat(session: Session, chat_id: str, **values) -> bool:
    """Returns False if it doesn't exist."""
    statement = update(Chat).where(Chat.id == chat_id).values(**values)
    return rows_changed(session, statement) > 0


def _update_message(session: Session, reply_id: int, **values):
    statement = update(ChatMessage).where(ChatMessage.id == reply_id).values(**values)
    rows_changed(session, statement)
