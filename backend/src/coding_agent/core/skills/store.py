from ..database.sqlite import SQLiteStore, now
from .models import Skill, SkillUpdate

COLUMNS = "name, description, content, source, enabled, updated_at"


class SkillStore(SQLiteStore):
    schema = """
    CREATE TABLE IF NOT EXISTS skills (
        name TEXT PRIMARY KEY,
        description TEXT NOT NULL,
        content TEXT NOT NULL,
        source TEXT NOT NULL, -- The file or URL it's from
        enabled INTEGER NOT NULL DEFAULT 1 CHECK (enabled IN (0, 1)),
        updated_at TEXT NOT NULL
    )
    """

    def list_skills(self) -> list[Skill]:
        """Sorted by name."""
        with self._connect() as conn:
            rows = conn.execute(
                f"SELECT {COLUMNS} FROM skills ORDER BY name"
            ).fetchall()
        return [Skill.model_validate(dict(row)) for row in rows]

    def list_enabled(self) -> list[Skill]:
        return [skill for skill in self.list_skills() if skill.enabled]

    def save(self, name: str, skill: SkillUpdate):
        """Replaces the one with the same name, if there is one, but doesn't change
        whether it's enabled."""
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO skills (name, description, content, source, updated_at)"
                " VALUES (?, ?, ?, ?, ?) ON CONFLICT (name) DO UPDATE SET"
                " description = excluded.description, content = excluded.content,"
                " source = excluded.source, updated_at = excluded.updated_at",
                (name, skill.description, skill.content, skill.source, now()),
            )

    def set_enabled(self, name: str, enabled: bool) -> bool:
        """Returns False if it doesn't exist."""
        with self._connect() as conn:
            cur = conn.execute(
                "UPDATE skills SET enabled = ? WHERE name = ?", (enabled, name)
            )
        return cur.rowcount > 0

    def delete(self, name: str) -> bool:
        """Returns False if it doesn't exist."""
        with self._connect() as conn:
            cur = conn.execute("DELETE FROM skills WHERE name = ?", (name,))
        return cur.rowcount > 0
