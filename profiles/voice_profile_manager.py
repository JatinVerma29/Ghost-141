
"""Ghost-141 profile-specific voice management."""

from pathlib import Path
import os
import tempfile


class VoiceProfileManager:

    def __init__(self, manager, profile):
        self.manager = manager
        self.profile = profile
        self.directory = (
            Path(manager.profile_path(profile["profile_id"]))
            / "voice"
        )
        self.signature_path = (
            self.directory / "speaker_signature.npy"
        )

    def is_registered(self):
        return self.signature_path.is_file()

    def load_signature(self):
        import numpy as np

        vector = np.load(
            self.signature_path, allow_pickle=False
        )

        if vector.shape != (192,):
            raise ValueError("Invalid signature dimensions.")

        if not np.isfinite(vector).all():
            raise ValueError("Invalid voice signature.")

        norm = np.linalg.norm(vector)

        if norm < 1e-8:
            raise ValueError("Empty voice signature.")

        return vector / norm

    def set_mode(self, mode):
        if mode not in ("personal", "shared"):
            raise ValueError("Invalid listening mode.")

        if mode == "personal":
            self.load_signature()

        self.profile["voice_mode"] = mode
        self.manager.save_profile(self.profile)

        print(f"[VOICE PROFILE] Mode: {mode}")

    def register(self):
        import numpy as np
        import speech_recognition as sr

        from core.audio_intelligence import AudioIntelligence
        from core.speaker_verification import SpeakerVerification

        print("\n--- PERSONAL VOICE REGISTRATION ---")
        print("Only your voice should be present.")
        print("Your voice signature will be stored locally.")
        print("Raw enrollment recordings will not be saved.")

        consent = input(
            "Consent to local voice registration? [y/n]: "
        ).strip().lower()

        if consent != "y":
            print("[SKIPPED] Voice registration.")
            return False

        processor = AudioIntelligence()
        verifier = SpeakerVerification()
        recognizer = sr.Recognizer()

        phrases = [
            "Ghost 141, I am registering my personal voice.",
            "Open Chrome and explain artificial intelligence.",
            "My assistant should understand my natural voice.",
            "Ghost 141, aaj ka mausam batao aur Chrome kholo.",
            "Mujhe Python programming ke baare mein batao.",
            "Tell me about today's weather and latest news.",
            "I want to use my personal assistant every day."
        ]

        samples = []

        for index, phrase in enumerate(phrases, 1):
            print(f"\nSample {index}/{len(phrases)}")
            print(f"Say: {phrase}")

            for attempt in range(5):
                input("Press ENTER when ready...")

                with sr.Microphone(
                    device_index=self.profile.get(
                        "microphone_index"
                    )
                ) as microphone:

                    print("Remain quiet for one second.")
                    recognizer.adjust_for_ambient_noise(
                        microphone, duration=1
                    )

                    print(
                        "SPEAK NOW - 10 seconds",
                        flush=True
                    )

                    audio = recognizer.record(
                        microphone, duration=10
                    )

                raw = np.frombuffer(
                    audio.get_raw_data(convert_width=2),
                    dtype="<i2"
                ).astype(np.float32) / 32768.0

                prepared = processor.prepare(
                    raw, audio.sample_rate
                )

                segments = processor.detect_speech(prepared)

                duration = sum(
                    s["end"] - s["start"]
                    for s in segments
                ) / 16000

                print(
                    f"[AUDIO] Speech duration: {duration:.2f}s"
                )

                if duration < 3.0:
                    print("[RETRY] Speak for a little longer.")
                    continue

                speech = np.concatenate([
                    prepared[s["start"]:s["end"]]
                    for s in segments
                ])

                if not np.isfinite(speech).all():
                    print("[RETRY] Invalid audio.")
                    continue

                samples.append(speech)
                print("[PASS] Sample accepted.")
                break

            else:
                print("[ERROR] Registration cancelled.")
                return False

        signature = verifier.create_signature(samples[:-1])

        score = verifier.similarity(signature, samples[-1])

        print(f"[VOICE] Validation similarity: {score:.4f}")

        if score < 0.70:
            print("[WARNING] Voice consistency too low.")
            print("Previous registration remains unchanged.")
            return False

        self.directory.mkdir(
            parents=True, exist_ok=True
        )

        temporary = None

        try:
            with tempfile.NamedTemporaryFile(
                dir=self.directory,
                suffix=".npy",
                delete=False
            ) as handle:
                temporary = Path(handle.name)
                np.save(handle, signature, allow_pickle=False)

            os.replace(temporary, self.signature_path)

        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)

        self.profile["voice_registered"] = True
        self.profile["voice_mode"] = "shared"
        self.profile["voice_threshold"] = 0.70
        self.profile["voice_model"] = "ecapa-voxceleb"

        self.manager.save_profile(self.profile)

        print("[SUCCESS] Personal voice signature saved.")
        print("[INFO] Select personal mode to enable speaker filtering.")

        return True

    def delete(self):
        answer = input(
            "Delete your registered voice signature? [y/n]: "
        ).strip().lower()

        if answer != "y":
            return

        self.signature_path.unlink(missing_ok=True)

        self.profile["voice_registered"] = False
        self.profile["voice_mode"] = "shared"

        self.manager.save_profile(self.profile)

        print("[SUCCESS] Active voice signature deleted.")

    def menu(self):
        while True:
            print("\n--- VOICE PROFILE SETTINGS ---")

            print(
                "Voice registered:",
                "Yes" if self.is_registered() else "No"
            )

            print(
                "Preferred mode:",
                self.profile.get("voice_mode", "shared")
            )

            print("[1] Register or replace voice")
            print("[2] Select personal mode")
            print("[3] Select shared mode")
            print("[4] Delete registered voice")
            print("[B] Continue to assistant")
            print("[INFO] Listening preferences apply when the assistant starts.")

            choice = input("Select: ").strip().lower()

            try:
                if choice == "1":
                    self.register()

                elif choice == "2":
                    if self.is_registered():
                        self.set_mode("personal")
                    else:
                        print("Register your voice first.")

                elif choice == "3":
                    self.set_mode("shared")

                elif choice == "4":
                    self.delete()

                elif choice == "b":
                    return

                else:
                    print("Invalid selection.")

            except (Exception, KeyboardInterrupt) as exc:
                print(
                    "[VOICE PROFILE] Operation unsuccessful:",
                    type(exc).__name__
                )
