import json
import logging
from pathlib import Path

from ..database.sqlite import SQLiteStore, now
from ..database.system_data import SystemDataStore
from ..security.encryption import DecryptionError, SecretCipher, load_or_create_key
from .models import GitHubConfig, LLMConfig, SandboxConfig, UserConfig

logger = logging.getLogger(__name__)

# Section -> its encrypted fields
SECRET_FIELDS = {"llm": ("api_key",), "github": ("app_private_key", "api_token")}


class NotConfiguredError(Exception):
    pass


class UserConfigStore(SQLiteStore):
    """Stores the user's settings as JSON in a single row, with secrets encrypted."""

    schema = """
    CREATE TABLE IF NOT EXISTS user_config (
        id INTEGER PRIMARY KEY CHECK (id = 1),
        config TEXT NOT NULL CHECK (json_valid(config)),
        updated_at TEXT NOT NULL
    )
    """

    def __init__(self, path: Path, cipher: SecretCipher):
        super().__init__(path)
        self._cipher = cipher

    def get(self) -> UserConfig:
        """Leaves out sections whose secret can't be decrypted, so they can be re-entered."""
        with self._connect() as conn:
            row = conn.execute("SELECT config FROM user_config").fetchone()
        config = json.loads(row["config"]) if row else {}
        for section, fields in SECRET_FIELDS.items():
            if section not in config:
                continue
            for field in fields:
                if config[section].get(field) is None:
                    continue
                try:
                    config[section][field] = self._cipher.decrypt(
                        config[section][field]
                    )
                except DecryptionError:
                    logger.warning(
                        "Could not decrypt %s.%s, enter it again in Settings",
                        section,
                        field,
                    )
                    del config[section]
                    break
        return UserConfig.model_validate(config)

    def get_llm(self) -> LLMConfig:
        if (llm := self.get().llm) is None:
            raise NotConfiguredError("Set up the LLM server in Settings")
        return llm

    def get_github(self) -> GitHubConfig:
        if (github := self.get().github) is None:
            raise NotConfiguredError("Set up GitHub in Settings")
        return github

    def save_llm(self, llm: LLMConfig):
        self._save("llm", llm)

    def save_github(self, github: GitHubConfig):
        self._save("github", github)

    def save_sandbox(self, sandbox: SandboxConfig):
        self._save("sandbox", sandbox)

    def _save(self, section: str, config: LLMConfig | GitHubConfig | SandboxConfig):
        values = config.model_dump()
        for field in SECRET_FIELDS.get(section, ()):
            if values[field] is not None:
                values[field] = self._cipher.encrypt(values[field].get_secret_value())
        # One statement, so saving one section can't overwrite a change to another
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO user_config (id, config, updated_at)"
                " VALUES (1, json_set('{}', :path, json(:section)), :now)"
                " ON CONFLICT (id) DO UPDATE SET"
                " config = json_set(config, :path, json(:section)), updated_at = :now",
                {
                    "path": f"$.{section}",
                    "section": json.dumps(values),
                    "now": now(),
                },
            )


def open_cipher(database_path: Path) -> SecretCipher:
    """Creates the salt and the key file, next to the DB, the first time it runs."""
    salt = SystemDataStore(database_path).get_or_create_salt()
    key = load_or_create_key(database_path.with_suffix(".key"))
    return SecretCipher(key, salt)


def open_user_config_store(database_path: Path) -> UserConfigStore:
    return UserConfigStore(database_path, open_cipher(database_path))
