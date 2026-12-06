"""
GHOST-141 — Autonomous AI System Controller v5.5 "JARVIS MODE"
"""
import threading, time, sys, os, warnings, queue
warnings.filterwarnings("ignore")

os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "1"

from dotenv import load_dotenv
load_dotenv(os.path.join(os.path.dirname(__file__), ".env"))
load_dotenv(os.path.expanduser("~/.ghost141/.env"))

from core.voice_engine import VoiceEngine
from core.voice_utils import is_stop
from core.brain import Brain
from core.speaker import Speaker
from memory.memory_store import MemoryStore
from modules.system_controller import SystemController
from modules.web_controller import WebController
from modules.file_controller import FileController
from modules.app_controller import AppController
from modules.face_recognition_controller import FaceController
from config.settings import Settings
from interface.login import select_profile
from security.credential_manager import CredentialManager

BANNER = """
  ██████  ██   ██  ██████  ███████ ████████       ██  ██  ██
 ██       ██   ██ ██    ██ ██         ██          ███████ ███
 ██   ███ ███████ ██    ██ ███████    ██    ████  ██   ██  ██
 ██    ██ ██   ██ ██    ██      ██    ██           ██  ██  ██
  ██████  ██   ██  ██████  ███████    ██            ██ ██  ██

  ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  JARVIS MODE  |  v7.1  |  Whisper STT  |  Ghost-141
  ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

HELP_TEXT = """
  ┌──────────────────────────────────────────────────────────┐
  │               GHOST-141 COMMAND REFERENCE                │
  ├───────────────────┬──────────────────────────────────────┤
  │ Apps              │ open chrome / whatsapp / spotify      │
  │ Web               │ search for X / play X on youtube      │
  │ Real-time         │ weather in Delhi / cricket score      │
  │ News              │ latest news / West Bengal news        │
  │ IPL               │ IPL points table / RCB standings      │
  │ System            │ screenshot / volume 60 / lock         │
  │ Files             │ open downloads / create note          │
  │ Memory            │ remember X / what is my name          │
  │ Face              │ register my face / verify my identity │
  │ Email             │ draft email / read the email          │
  │ Email edit        │ add X / change subject / replace Y    │
  │ Email send        │ open the email / send the email       │
  │ Reminders         │ remind me in 10 minutes               │
  │ Knowledge         │ what is black hole / sin 45           │
  │ Hindi             │ kya tum hindi mein baat kar sakte ho  │
  │ Mute              │ mute yourself / type unmute        │
  │ Help              │ help / commands                       │
  │ Exit              │ exit / quit / bye                     │
  └───────────────────┴──────────────────────────────────────┘
"""


def handle_face_commands(cmd_lower, face_ctrl, brain, speaker):

    if cmd_lower in ("register my face", "register face"):
        speaker.say("Face registration is available during profile setup.")
        return True

    if any(x in cmd_lower for x in [
        "can you see me",
        "do you recognise me", "do you recognize me"
    ]):
        brain.verify_identity_now()
        return True

    if cmd_lower in ("known faces", "who do you know"):

        if brain.is_owner:
            speaker.say(
                "Registered faces: " +
                (", ".join(face_ctrl.known_faces) or "None")
            )

        return True

    return False

def main():
    print(BANNER)

    manager, auth, profile = select_profile()

    if profile is None:
        return

    settings = Settings(
        profile,
        manager.profile_path(profile["profile_id"])
    )

    try:
        credentials = CredentialManager()

        settings.groq_api_key = credentials.get(
            profile["profile_id"], "groq_api_key"
        ) or ""

        settings.gemini_api_key = credentials.get(
            profile["profile_id"], "gemini_api_key"
        ) or ""

    except Exception:
        auth.logout()
        print("[SECURITY] Credential storage unavailable.")
        return
    if not settings.groq_api_key:
        auth.logout()
        print("  ERROR: No API credential stored for this profile.")
        print("  Get free key: https://console.groq.com")
        input("\n  Press Enter to exit...")
        sys.exit(1)

    # GHOST141_VOICE_PROFILE_SETTINGS
    from profiles.voice_profile_manager import VoiceProfileManager

    voice_profile = VoiceProfileManager(manager, profile)

    if auth.is_authenticated() and sys.stdout.isatty():
        choice = input("Open voice profile settings? [y/N]: ").strip().lower()
        if choice == "y":
            voice_profile.menu()

    print("  Initialising systems...\n")

    speaker   = Speaker(settings)
    memory    = MemoryStore(settings)
    sys_ctrl  = SystemController(settings)
    web_ctrl  = WebController(settings)
    file_ctrl = FileController(settings)
    app_ctrl  = AppController(settings)
    brain     = Brain(settings, memory, sys_ctrl, web_ctrl, file_ctrl, app_ctrl, speaker)
    face_ctrl = FaceController(settings, speaker, memory)

    brain.face_ctrl = face_ctrl
    brain.auth_manager = auth

    if not brain.set_owner_mode(profile["name"]):
        auth.logout()
        return

    speaker.say(
        f"Welcome, {settings.preferred_address}. "
        f"{settings.assistant_name} is ready."
    )

    wake_word    = getattr(settings, "wake_word", "ghost-141")
    voice_engine = VoiceEngine(settings, brain, speaker, wake_word)
    events = queue.Queue()
    def keyboard_reader():
        while True:
            try:
                line = input(">> ").strip()
            except (EOFError, KeyboardInterrupt):
                events.put(("text", "exit")); return
            if is_stop(line):
                speaker.stop_speaking()
                voice_engine._awake_until = 0
                print("[VOICE] Speech stopped.")
                events.put(("text", line))
                continue
            if line:
                events.put(("text", line))

    def submit_voice(command):
        if not voice_engine._busy.is_set():
            voice_engine._busy.set()
            events.put(("voice", command))

    def confirm(module, action, step):
        if not brain.is_owner:
            return False
        detail = str(step.get("path", step.get("key", "")))[:100]
        print(f"[CONFIRM] {module}/{action} {detail}")
        if module == "memory" and action == "update":
            print("Proposed value:", repr(str(step.get("value", ""))[:300]))
        speaker.say("Type yes to approve, or no to cancel, sir.")
        deadline = time.monotonic() + 30
        while time.monotonic() < deadline:
            try:
                source, answer = events.get(timeout=max(0.01, deadline-time.monotonic()))
            except queue.Empty:
                break
            if source == "text":
                return answer.lower().strip() == "yes"
        return False

    brain._confirm_action = confirm
    memory.confirm_update = lambda key, value: confirm("memory", "update", {"key": key, "value": value})
    voice_engine.submit = submit_voice
    threading.Thread(target=keyboard_reader, daemon=True).start()
    threading.Thread(target=voice_engine.listen_loop, daemon=True).start()
    print(HELP_TEXT)
    print("Ready. Say the wake word or type a command.")
    try:
        while True:
            source, command = events.get()
            voice_engine._busy.set()
            try:
                cmd = command.lower().strip()
                if cmd in ("exit", "quit", "bye", "goodbye", "shutdown ghost"):
                    break
                if cmd in ("logout", "sign out", "switch profile"):
                    break

                if not auth.is_authenticated():
                    break

                if cmd in ("help", "commands", "?"):
                    print(HELP_TEXT); continue
                if is_stop(command):
                    speaker.stop_speaking(); continue
                if cmd in ("register my face", "register face"):
                    if not brain.is_owner:
                        speaker.say("Registration requires owner access. Use the local registration script for initial setup.")
                    else:
                        speaker.say(
                            "Face registration requires the profile setup process."
                        )
                    continue
                if cmd in ("known faces", "who do you know") and not brain.is_owner:
                    speaker.say("Restricted in guest mode."); continue
                if handle_face_commands(cmd, face_ctrl, brain, speaker):
                    continue
                if cmd in (
                    "pause media", "resume media",
                    "play pause media", "next track",
                    "previous track"
                ):
                    import ctypes
                    keys = {
                        "next track": 0xB0,
                        "previous track": 0xB1
                    }
                    vk = keys.get(cmd, 0xB3)
                    ctypes.windll.user32.keybd_event(vk, 0, 0, 0)
                    ctypes.windll.user32.keybd_event(vk, 0, 2, 0)
                    print("[MEDIA] Windows media key sent.")
                    continue

                brain.process(command)
            except Exception as exc:
                print(f"[COMMAND] {type(exc).__name__}: {exc}")
            finally:
                if is_stop(command):
                    voice_engine._awake_until = 0
                elif source == "voice":
                    voice_engine._awake_until = (
                        time.monotonic() + voice_engine.followup
                    )
                voice_engine._busy.clear()
    except KeyboardInterrupt:
        pass
    finally:
        auth.logout()
        brain.set_guest_mode()
        voice_engine.stop()
        speaker.stop_speaking()
        print("[GHOST-141] Goodbye.")


if __name__ == "__main__":
    main()