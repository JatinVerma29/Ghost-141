
"""Ghost-141 live voice intelligence pipeline."""

import numpy as np

from profiles.profile_manager import ProfileManager
from profiles.voice_profile_manager import VoiceProfileManager


class LiveVoiceIntelligence:

    def __init__(self, settings):
        self.settings = settings
        self.processor = None
        self.verifier = None
        self.signature = None
        self.ready = False

        profile = getattr(settings, "profile", None) or {}

        self.mode = profile.get("voice_mode", "shared")

        if self.mode not in ("personal", "shared"):
            self.mode = "disabled"

        self.threshold = float(
            profile.get("voice_threshold", 0.70)
        )

        if not 0.50 <= self.threshold <= 0.95:
            self.threshold = 0.70

        try:
            from core.audio_intelligence import AudioIntelligence

            self.processor = AudioIntelligence()

            if self.mode == "personal":

                from core.speaker_verification import SpeakerVerification

                manager = VoiceProfileManager(
                    ProfileManager(), profile
                )

                self.signature = manager.load_signature()
                self.verifier = SpeakerVerification()

            elif self.mode != "shared":
                raise ValueError("Invalid voice mode.")

            self.ready = True

            print("[VOICE AI] Live audio intelligence ready.")
            print(f"[VOICE AI] Listening mode: {self.mode.upper()}")

            if self.mode == "personal":
                print(
                    f"[VOICE AI] Speaker threshold: "
                    f"{self.threshold:.2f}"
                )

        except Exception as exc:
            print(
                "[VOICE AI] Initialization failed:",
                type(exc).__name__
            )
            print("[VOICE AI] Microphone commands disabled.")
            print("[VOICE AI] Keyboard commands remain available.")

    def process(self, audio):

        if not self.ready:
            return None

        try:
            import speech_recognition as sr

            raw = np.frombuffer(
                audio.get_raw_data(convert_width=2),
                dtype="<i2"
            ).astype(np.float32) / 32768.0

            prepared = self.processor.prepare(
                raw, audio.sample_rate
            )

            if not len(prepared):
                return None

            if not np.isfinite(prepared).all():
                return None

            segments = self.processor.detect_speech(prepared)

            if not segments:
                print("[VAD] Non-speech audio rejected.")
                return None

            speech = np.concatenate([
                prepared[s["start"]:s["end"]]
                for s in segments
            ])

            duration = len(speech) / 16000

            if duration < 0.35:
                print("[VAD] Insufficient speech.")
                return None

            if self.mode == "personal":

                if duration < 2.0:
                    print(
                        "[SPEAKER AI] Speech too short. "
                        "Use a longer command or keyboard."
                    )
                    return None

                score = self.verifier.similarity(
                    self.signature, speech
                )

                if not np.isfinite(score):
                    return None

                if score < self.threshold:
                    print(
                        f"[SPEAKER AI] REJECTED | "
                        f"Similarity: {score:.4f}"
                    )
                    return None

                print(
                    f"[SPEAKER AI] ACCEPTED | "
                    f"Similarity: {score:.4f}"
                )

            try:
                cleaned = self.processor.suppress_noise(speech)
            except Exception:
                print("[AUDIO AI] Noise filter unavailable. Using original speech.")
                cleaned = speech

            if not np.isfinite(cleaned).all():
                print("[AUDIO AI] Noise filter fallback.")
                cleaned = speech

            pcm = (
                np.clip(cleaned, -1.0, 1.0) * 32767
            ).astype("<i2").tobytes()

            return sr.AudioData(pcm, 16000, 2)

        except Exception as exc:
            print(
                "[VOICE AI] Audio rejected:",
                type(exc).__name__
            )
            return None
