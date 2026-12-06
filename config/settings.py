"""
config/settings.py — Ghost-141 Settings v2.1
"""
import os

try:
    from dotenv import load_dotenv
    load_dotenv(os.path.join(os.path.dirname(__file__), '..', '.env'))
    load_dotenv(os.path.expanduser("~/.ghost141/.env"))
except:
    pass


class Settings:
    def __init__(self, profile=None, profile_dir=None):
        self.groq_api_key   = os.getenv("GROQ_API_KEY", "")
        self.gemini_api_key = os.getenv("GEMINI_API_KEY", "")

        # Always use smarter free model
        self.groq_model = "openai/gpt-oss-20b"
        self.model      = self.groq_model   # backward compat

        print(f"[SETTINGS] Model: {self.groq_model}")

        # ── Voice ─────────────────────────────────────────────────────────
        # CUSTOM WAKE WORD — change this to anything you like
        # Examples: "jarvis", "computer", "hey ghost", "nova", "atlas"
        self.wake_word    = os.getenv("WAKE_WORD", "ghost-141")
        self.voice_rate   = 165
        self.voice_volume = 0.9
        self.edge_voice   = "en-GB-RyanNeural"   # Jarvis-like English voice
        # Hindi voice is auto-selected in speaker.py (hi-IN-MadhurNeural)

        # ── Behaviour ─────────────────────────────────────────────────────
        self.confirm_destructive = True
        self.auto_learn          = True
        self.verbose_logging     = True

        # ── Paths ─────────────────────────────────────────────────────────
        self.memory_dir      = os.path.expanduser("~/.ghost141")
        self.screenshot_dir  = os.path.expanduser("~/Desktop")
        self.default_browser = "chrome"

        # ── Smart home (future) ───────────────────────────────────────────
        self.ha_url   = os.getenv("HA_URL",   "")
        self.ha_token = os.getenv("HA_TOKEN", "")

        self.profile = profile
        self.profile_id = None
        self.user_name = None
        self.preferred_address = "sir"
        self.assistant_name = "Ghost-141"
        self.language = "auto"
        self.hindi_voice = "hi-IN-MadhurNeural"
        self.microphone_index = None
        self.faces_dir = os.path.expanduser("~/.ghost141/faces")
        self.outputs_dir = os.path.abspath("outputs")

        if profile is not None:
            if profile_dir is None:
                raise ValueError("Profile directory is required.")

            self.groq_api_key = ""
            self.gemini_api_key = ""
            self.ha_token = ""
            self.ha_url = ""

            self.profile_id = profile["profile_id"]
            self.user_name = profile["name"]
            self.preferred_address = profile.get("preferred_address", "sir")
            self.assistant_name = profile.get("assistant_name", "Ghost-141")
            self.language = profile.get("language", "auto")
            self.wake_word = profile.get("wake_word", "ghost-141")
            self.edge_voice = profile.get("english_voice", "en-GB-RyanNeural")
            self.hindi_voice = profile.get("hindi_voice", "hi-IN-MadhurNeural")
            self.microphone_index = profile.get("microphone_index")
            self.microphone_energy_threshold = profile.get(
                "microphone_energy_threshold", 300
            )
            self.groq_model = profile.get("groq_model", self.groq_model)
            self.model = self.groq_model

            self.memory_dir = os.path.join(profile_dir, "memory")
            self.faces_dir = os.path.join(profile_dir, "faces")
            self.outputs_dir = os.path.join(profile_dir, "outputs")

        os.makedirs(self.memory_dir, exist_ok=True)
        os.makedirs(self.faces_dir, exist_ok=True)
        os.makedirs(self.outputs_dir, exist_ok=True)
