from getpass import getpass

from profiles.profile_manager import ProfileManager
from security.credential_manager import CredentialManager
from security.pin_manager import PinManager
from security.api_validator import validate_groq_key
from config.settings import Settings
from modules.face_recognition_controller import FaceController
from setup.microphone_setup import (
    list_input_devices,
    get_default_microphone,
    calibrate_microphone
)


def run_setup():

    print("\n" + "=" * 50)
    print("       GHOST-141 PROFESSIONAL v7.0")
    print("           FIRST-TIME SETUP")
    print("=" * 50)

    while True:
        name = input("\nEnter your full name: ").strip()
        if name:
            break

    address = input(
        "How should I address you? [sir]: "
    ).strip() or "sir"

    assistant_name = input(
        "Assistant name [Ghost-141]: "
    ).strip() or "Ghost-141"

    wake_word = input(
        "Wake word [ghost-141]: "
    ).strip().lower() or "ghost-141"

    print("\nPreferred language:")
    print("1. English")
    print("2. Hindi")
    print("3. Automatic")

    while True:
        choice = input("Select [1/2/3]: ").strip()
        if choice in ("1", "2", "3"):
            break

    language = {
        "1": "en",
        "2": "hi",
        "3": "auto"
    }[choice]

    while True:
        api_key = getpass("\nEnter your Groq API key: ").strip()
        print("Verifying API key...")

        valid, message = validate_groq_key(api_key)

        if valid:
            print("[SUCCESS] " + message)
            break

        print("[ERROR] " + message)
        print("Please try again.")

    while True:
        pin = getpass("\nCreate a security PIN (6-12 digits): ")

        if not PinManager.validate_pin(pin):
            print("Invalid PIN. Try again.")
            continue

        confirm = getpass("Confirm your PIN: ")

        if pin != confirm:
            print("PINs do not match. Try again.")
            continue

        break

    manager = ProfileManager()
    credentials = CredentialManager()

    profile = manager.create_profile(
        name=name,
        address=address,
        wake_word=wake_word,
        language=language
    )

    profile["assistant_name"] = assistant_name
    profile["pin_security"] = PinManager.hash_pin(pin)
    profile["setup_complete"] = False

    manager.save_profile(profile)

    credentials.save(
        profile["profile_id"],
        "groq_api_key",
        api_key
    )

    print("\n[SUCCESS] Personal profile created.")
    print("[SUCCESS] Credentials securely stored.")
    print("[SUCCESS] Security PIN configured.")
    print("\n--- Optional Face Registration ---")
    print("Face recognition uses your webcam.")
    print("Facial encodings are stored locally in your profile.")
    print("You can skip this and use your security PIN.")

    while True:
        choice = input("Register your face? [y/n]: ").strip().lower()

        if choice == "n":
            print("[SKIPPED] Face registration.")
            break

        if choice != "y":
            print("Please enter y or n.")
            continue

        try:
            settings = Settings(
                profile,
                manager.profile_path(profile["profile_id"])
            )

            face = FaceController(settings, None, None)

            if face.is_available:
                registered = face.register_face(profile["name"])
            else:
                registered = False

            if registered:
                profile["face_registered"] = True
                manager.save_profile(profile)
                print("[SUCCESS] Face registration completed.")
                break

            print("[WARNING] Face registration unsuccessful.")

        except Exception:
            print("[WARNING] Face registration unavailable.")

        retry = input("Try again? [y/n]: ").strip().lower()

        if retry != "y":
            print("[SKIPPED] Face registration.")
            break

    print("\n--- Microphone Configuration ---")

    try:
        devices = list_input_devices()
        default = get_default_microphone()

        if default:
            print(f"Default microphone: {default['name']}")

        print("\n[D] Use system default")
        print("[S] Skip microphone setup")

        for device in devices:
            print(
                f"[{device['index']}] "
                f"{device['name']} ({device['host_api']})"
            )

        while True:
            choice = input(
                "\nSelect microphone [D/S/index]: "
            ).strip().lower() or "d"

            if choice == "s":
                print("[SKIPPED] Microphone setup.")
                break

            selected = None

            if choice == "d":
                if default is None:
                    print("No default microphone available.")
                    continue

                index = None

            else:
                selected = next(
                    (d for d in devices
                     if str(d["index"]) == choice),
                    None
                )

                if selected is None:
                    print("Invalid microphone selection.")
                    continue

                index = selected["index"]

            result = calibrate_microphone(index)

            if result["success"]:
                profile["microphone_index"] = index
                profile["microphone_name"] = (
                    selected["name"] if selected else default["name"]
                )
                profile["microphone_host_api"] = (
                    selected["host_api"] if selected else None
                )
                profile["microphone_energy_threshold"] = (
                    result["energy_threshold"]
                )
                profile["microphone_configured"] = True

                manager.save_profile(profile)

                print("[SUCCESS] Microphone preferences saved.")
                break

            print("[WARNING] Select another microphone or skip.")

    except Exception:
        print("[WARNING] Microphone setup unavailable.")

    # GHOST141_OPTIONAL_VOICE_ENROLLMENT
    print("\n--- Optional Voice Registration ---")
    print("Voice registration is optional.")

    if input("Register your voice? [y/N]: ").strip().lower() == "y":
        try:
            from profiles.voice_profile_manager import VoiceProfileManager
            VoiceProfileManager(manager, profile).register()
        except (Exception, KeyboardInterrupt):
            print("[WARNING] Voice registration skipped.")

    print("\n--- Final Setup Verification ---")

    required_fields = (
        "profile_id",
        "name",
        "assistant_name",
        "wake_word",
        "language",
        "pin_security"
    )

    missing = [
        field for field in required_fields
        if not profile.get(field)
    ]

    if missing:
        print("[ERROR] Required profile information missing.")
        return profile

    if not PinManager.verify_pin(pin, profile["pin_security"]):
        print("[ERROR] Security PIN verification failed.")
        return profile

    if not credentials.exists(
        profile["profile_id"], "groq_api_key"
    ):
        print("[ERROR] API credential missing.")
        return profile

    profile["setup_complete"] = True
    manager.save_profile(profile)

    print("\n" + "=" * 50)
    print("         SETUP COMPLETED SUCCESSFULLY")
    print("=" * 50)

    print(f"User: {profile['name']}")
    print(f"Assistant: {profile['assistant_name']}")
    print(f"Wake word: {profile['wake_word']}")
    print(f"Language: {profile['language']}")
    print("Security PIN: Configured")
    print("API credential: Stored")

    print("Face registration: " + (
        "Completed" if profile.get("face_registered")
        else "Skipped"
    ))

    print("Microphone: " + (
        "Configured" if profile.get("microphone_configured")
        else "Not configured"
    ))

    print("\nYour personal profile is ready.")

    return profile


if __name__ == "__main__":
    run_setup()




