"""
memory/memory_store.py — Persistent memory for Ghost-141
"""
import json, os, re
from datetime import datetime
from collections import Counter


class MemoryStore:
    def __init__(self, settings):
        self.settings  = settings
        self.mem_dir   = os.fspath(settings.memory_dir)
        self.mem_file  = os.path.join(self.mem_dir, "memory.json")
        self.freq_file = os.path.join(self.mem_dir, "frequencies.json")
        os.makedirs(self.mem_dir, exist_ok=True)
        self.data      = self._load(self.mem_file)
        self.freqs     = self._load(self.freq_file)
        self.session_commands = []

    def _load(self, path):
        if os.path.exists(path):
            try:
                with open(path) as f:
                    return json.load(f)
            except Exception:
                return {}
        return {}

    def _save(self):
        import tempfile

        for path, data in (
            (self.mem_file, self.data),
            (self.freq_file, self.freqs)
        ):
            fd, temporary = tempfile.mkstemp(dir=self.mem_dir)
            try:
                with os.fdopen(fd, "w", encoding="utf-8") as f:
                    json.dump(data, f, indent=2, ensure_ascii=True)
                os.replace(temporary, path)
            finally:
                if os.path.exists(temporary):
                    os.unlink(temporary)

    def store(self, key, value, silent=False):
        if not key or not value:
            return False

        key = key.lower().strip()
        value = value.strip()

        if not key or not value:
            return False

        existing = self.data.get(key, {}).get("value", "")

        if existing.lower() == value.lower():
            return True

        if existing:
            confirm = getattr(self, "confirm_update", None)
            if silent or not confirm or not confirm(key, value):
                print("[MEMORY] Update cancelled.")
                return False

        self.data[key] = {
            "value": value,
            "saved_at": datetime.now().isoformat()
        }

        self._save()
        print("[MEMORY] Fact saved.")
        return True

    def recall(self, key: str) -> str:
        key = key.lower().strip()
        entry = self.data.get(key)
        if entry:
            return entry.get("value", "")
        # Fuzzy match
        for k, v in self.data.items():
            if key in k or k in key:
                return v.get("value", "")
        return f"I don't have anything stored for '{key}'."

    def forget(self, key):
        key = key.lower().strip()

        if key not in self.data:
            print("[MEMORY] Exact key not found.")
            return False

        del self.data[key]
        self._save()
        print("[MEMORY] Fact removed.")
        return True

    def forget_all(self):
        """Wipe entire memory."""
        self.data = {}
        self._save()
        print("[MEMORY] All memory cleared.")

    def auto_learn(self, command):
        return None

    def get_context_string(self) -> str:
        """Build memory context for AI prompt — clean and concise."""
        if not self.data:
            return ""
        # Group laptop specs into one readable line
        laptop_keys = ["laptop_model", "laptop_cpu", "laptop_generation",
                       "laptop_gpu", "laptop_ram", "laptop_info"]
        laptop_parts = []
        other_lines = []

        for k, v in self.data.items():
            val = v.get("value", "")
            if not val:
                continue
            if k in laptop_keys:
                if k == "laptop_info":
                    # Skip the raw blob if we have individual keys
                    individual = [kk for kk in laptop_keys[:-1] if kk in self.data]
                    if len(individual) >= 2:
                        continue
                laptop_parts.append(val)
            else:
                other_lines.append(f"- {k}: {val}")

        lines = other_lines.copy()
        if laptop_parts:
            lines.insert(0, f"- laptop: {', '.join(laptop_parts)}")

        return "\n".join(lines[:15])

    def get_frequent_commands(self, top_n: int = 5) -> list:
        counter = Counter(self.session_commands)
        return [cmd for cmd, _ in counter.most_common(top_n)]

    def all(self) -> dict:
        return self.data
