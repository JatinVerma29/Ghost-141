import uuid
import keyring
from keyring.backends.Windows import WinVaultKeyring
from keyring.errors import PasswordDeleteError


class CredentialManager:

    SERVICE = "Ghost-141"

    ALLOWED_KEYS = {
        "groq_api_key",
        "gemini_api_key",
        "ha_token"
    }

    def __init__(self):
        self.backend = WinVaultKeyring()

    def _account(self, profile_id, key_name):
        profile_id = str(uuid.UUID(str(profile_id)))

        if key_name not in self.ALLOWED_KEYS:
            raise ValueError("Unsupported credential type.")

        return f"{profile_id}:{key_name}"

    def save(self, profile_id, key_name, value):
        if not isinstance(value, str) or not value.strip():
            raise ValueError("Credential cannot be empty.")

        account = self._account(profile_id, key_name)

        self.backend.set_password(
            self.SERVICE, account, value.strip()
        )

    def get(self, profile_id, key_name):
        account = self._account(profile_id, key_name)

        return self.backend.get_password(
            self.SERVICE, account
        )

    def exists(self, profile_id, key_name):
        return self.get(profile_id, key_name) is not None

    def delete(self, profile_id, key_name):
        account = self._account(profile_id, key_name)

        try:
            self.backend.delete_password(
                self.SERVICE, account
            )
        except PasswordDeleteError:
            if self.exists(profile_id, key_name):
                raise
