
from datetime import datetime

from profiles.profile_manager import ProfileManager
from security.auth_manager import AuthManager
from setup.first_run import run_setup


def guest_mode():

    print("\n[GUEST] Restricted offline guest mode.")
    print("Available commands: time, date, help, back")

    while True:

        command = input("Guest >> ").strip().lower()

        if command in ("back", "exit", "quit"):
            return

        if command == "time":
            print(datetime.now().strftime("%I:%M %p"))

        elif command == "date":
            print(datetime.now().strftime("%A, %d %B %Y"))

        elif command == "help":
            print("time / date / help / back")

        else:
            print("[GUEST] Personal and AI services require login.")


def select_profile():

    manager = ProfileManager()
    auth = AuthManager(manager)

    while True:

        profiles = [
            p for p in manager.list_profiles()
            if isinstance(p, dict)
            and p.get("setup_complete") is True
            and p.get("profile_id")
            and p.get("name")
        ]

        print("\n" + "=" * 48)
        print("        GHOST-141 PROFESSIONAL v7.0")
        print("=" * 48)

        if not profiles:
            print("No completed profiles found.")

        for index, profile in enumerate(profiles, 1):
            print(f"[{index}] {profile['name']}")

        print("[N] Create new profile")
        print("[G] Restricted guest mode")
        print("[Q] Exit")

        choice = input("Select: ").strip().lower()

        if choice == "q":
            return None, None, None

        if choice == "g":
            guest_mode()
            continue

        if choice == "n":
            run_setup()
            continue

        if choice.isdigit():

            index = int(choice) - 1

            if 0 <= index < len(profiles):

                profile = auth.authenticate(
                    profiles[index]["profile_id"]
                )

                if profile is not None:
                    return manager, auth, profile

                continue

        print("[LOGIN] Invalid selection.")
