import json
import os
import uuid
from pathlib import Path
from datetime import datetime, timezone


class ProfileManager:

    def __init__(self, root=None):
        self.root = Path(root) if root else Path.home() / ".ghost141" / "profiles"
        self.root.mkdir(parents=True, exist_ok=True)

    def profile_path(self, profile_id):
        profile_id = str(uuid.UUID(str(profile_id)))
        return self.root / profile_id

    def create_profile(self, name, address="sir",
                       wake_word="ghost-141", language="auto"):

        name = name.strip()

        if not name:
            raise ValueError("Name cannot be empty.")

        profile_id = str(uuid.uuid4())
        folder = self.profile_path(profile_id)

        folder.mkdir(exist_ok=False)

        for directory in ("memory", "faces", "outputs"):
            (folder / directory).mkdir()

        profile = {
            "profile_id": profile_id,
            "name": name,
            "preferred_address": address,
            "assistant_name": "Ghost-141",
            "wake_word": wake_word,
            "language": language,
            "english_voice": "en-GB-RyanNeural",
            "hindi_voice": "hi-IN-MadhurNeural",
            "microphone_index": None,
            "groq_model": "openai/gpt-oss-20b",
            "face_registered": False,
            "setup_complete": False,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "schema_version": 1
        }

        self.save_profile(profile)

        return profile

    def save_profile(self, profile):
        folder = self.profile_path(profile["profile_id"])
        destination = folder / "profile.json"
        temporary = folder / "profile.tmp"

        temporary.write_text(
            json.dumps(profile, indent=4, ensure_ascii=False),
            encoding="utf-8"
        )

        os.replace(temporary, destination)

    def load_profile(self, profile_id):
        path = self.profile_path(profile_id) / "profile.json"

        if not path.is_file():
            raise FileNotFoundError("Profile not found.")

        return json.loads(path.read_text(encoding="utf-8"))

    def list_profiles(self):
        profiles = []

        for path in self.root.glob("*/profile.json"):
            try:
                profile = self.load_profile(path.parent.name)
                profiles.append(profile)
            except (ValueError, OSError, KeyError):
                continue

        return profiles
