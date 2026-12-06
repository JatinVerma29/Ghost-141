import hashlib
import hmac
import secrets
import re


class PinManager:

    ITERATIONS = 600000

    @staticmethod
    def validate_pin(pin):
        return isinstance(pin, str) and bool(
            re.fullmatch(r"[0-9]{6,12}", pin)
        )

    @classmethod
    def hash_pin(cls, pin):

        if not cls.validate_pin(pin):
            raise ValueError("PIN must contain 6 to 12 digits.")

        salt = secrets.token_bytes(32)

        hashed = hashlib.pbkdf2_hmac(
            "sha256",
            pin.encode("utf-8"),
            salt,
            cls.ITERATIONS
        )

        return {
            "algorithm": "pbkdf2_sha256",
            "salt": salt.hex(),
            "hash": hashed.hex(),
            "iterations": cls.ITERATIONS
        }

    @classmethod
    def verify_pin(cls, pin, stored):

        if not cls.validate_pin(pin):
            return False

        try:
            if stored["algorithm"] != "pbkdf2_sha256":
                return False

            iterations = stored["iterations"]

            if iterations != cls.ITERATIONS:
                return False

            salt = bytes.fromhex(stored["salt"])
            expected = bytes.fromhex(stored["hash"])

            if len(salt) != 32 or len(expected) != 32:
                return False

            calculated = hashlib.pbkdf2_hmac(
                "sha256",
                pin.encode("utf-8"),
                salt,
                iterations
            )

            return hmac.compare_digest(calculated, expected)

        except (KeyError, ValueError, TypeError):
            return False
