
import time
import uuid
import sqlite3
from contextlib import closing
from getpass import getpass
from security.pin_manager import PinManager


class AuthManager:

    MAX_ATTEMPTS = 3
    LOCKOUT_SECONDS = 60

    def __init__(self, profile_manager):
        self.profile_manager = profile_manager
        self.authenticated_profile = None
        self.database = profile_manager.root / "authentication.db"

        with closing(sqlite3.connect(self.database)) as db, db:
            db.execute("""
                CREATE TABLE IF NOT EXISTS login_attempts (
                    profile_id TEXT PRIMARY KEY,
                    failures INTEGER NOT NULL,
                    locked_until REAL NOT NULL
                )
            """)

    def _reserve_attempt(self, profile_id):

        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:

            db.execute("BEGIN IMMEDIATE")

            row = db.execute(
                "SELECT failures, locked_until "
                "FROM login_attempts WHERE profile_id = ?",
                (profile_id,)
            ).fetchone()

            failures, locked_until = row or (0, 0)
            now = time.time()

            if locked_until > now:
                return False, int(locked_until - now) + 1

            if locked_until:
                failures = 0

            failures += 1

            locked_until = (
                now + self.LOCKOUT_SECONDS
                if failures >= self.MAX_ATTEMPTS else 0
            )

            db.execute(
                "INSERT OR REPLACE INTO login_attempts "
                "VALUES (?, ?, ?)",
                (profile_id, failures, locked_until)
            )

            return True, self.MAX_ATTEMPTS - failures

    def _reset(self, profile_id):

        with closing(sqlite3.connect(self.database)) as db, db:
            db.execute(
                "DELETE FROM login_attempts WHERE profile_id = ?",
                (profile_id,)
            )

    def authenticate(self, profile_id):

        self.authenticated_profile = None

        try:
            profile_id = str(uuid.UUID(str(profile_id)))
            profile = self.profile_manager.load_profile(profile_id)

            if not isinstance(profile, dict):
                return None

            if profile.get("profile_id") != profile_id:
                return None

            if profile.get("setup_complete") is not True:
                print("[AUTH] Profile setup incomplete.")
                return None

            security = profile.get("pin_security")

            if not isinstance(security, dict):
                print("[AUTH] Security configuration missing.")
                return None

            for _ in range(self.MAX_ATTEMPTS):

                allowed, remaining = self._reserve_attempt(profile_id)

                if not allowed:
                    print(f"[AUTH] Locked. Retry in {remaining} seconds.")
                    return None

                pin = getpass("Enter your security PIN: ")

                if PinManager.verify_pin(pin, security):

                    self._reset(profile_id)
                    self.authenticated_profile = profile

                    print("[AUTH] Authentication successful.")
                    return profile

                print(f"[AUTH] Incorrect PIN. Remaining: {remaining}")

                if remaining == 0:
                    print("[AUTH] Locked for 60 seconds.")
                    return None

        except (ValueError, OSError, KeyError, TypeError,
                sqlite3.Error, EOFError, KeyboardInterrupt):

            print("[AUTH] Authentication unavailable or cancelled.")

        return None

    def is_authenticated(self):
        return self.authenticated_profile is not None

    def logout(self):
        self.authenticated_profile = None
        print("[AUTH] Session closed.")
