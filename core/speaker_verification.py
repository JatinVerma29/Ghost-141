
"""Ghost-141 speaker verification engine."""

from pathlib import Path

import numpy as np
import torch

from speechbrain.inference.speaker import EncoderClassifier
from speechbrain.utils.fetching import LocalStrategy


class SpeakerVerification:

    def __init__(self):
        self.model_dir = (
            Path.home() / ".ghost141" /
            "models" / "speaker-verification"
        )

        self.model_dir.mkdir(parents=True, exist_ok=True)

        print("[SPEAKER AI] Loading speaker recognition model...")

        self.model = EncoderClassifier.from_hparams(
            source="speechbrain/spkrec-ecapa-voxceleb",
            savedir=str(self.model_dir),
            run_opts={"device": "cpu"},
            local_strategy=LocalStrategy.COPY
        )

        print("[SPEAKER AI] Speaker recognition ready.")

    def embedding(self, audio):
        audio = np.asarray(audio, dtype=np.float32)

        if audio.ndim != 1 or len(audio) < 32000:
            raise ValueError("At least two seconds of speech required.")

        if not np.isfinite(audio).all():
            raise ValueError("Invalid audio signal.")

        waveform = torch.from_numpy(audio).unsqueeze(0)

        with torch.inference_mode():
            result = self.model.encode_batch(waveform)

        vector = result.detach().cpu().numpy().reshape(-1)

        norm = np.linalg.norm(vector)

        if not np.isfinite(norm) or norm < 1e-8:
            raise ValueError("Invalid speaker embedding.")

        return vector / norm

    def create_signature(self, samples):
        if len(samples) < 3:
            raise ValueError("Three voice samples required.")

        vectors = [self.embedding(sample) for sample in samples]

        signature = np.mean(vectors, axis=0)
        norm = np.linalg.norm(signature)

        if not np.isfinite(norm) or norm < 1e-8:
            raise ValueError("Invalid voice signature.")

        return signature / norm

    def similarity(self, signature, audio):
        candidate = self.embedding(audio)

        return float(np.clip(
            np.dot(signature, candidate), -1.0, 1.0
        ))


if __name__ == "__main__":
    import speech_recognition as sr
    from core.audio_intelligence import AudioIntelligence

    engine = SpeakerVerification()
    processor = AudioIntelligence()
    recognizer = sr.Recognizer()

    def capture(message):
        print("\n" + message)

        for attempt in range(1, 6):
            input("\nPress ENTER when the speaker is ready...")

            with sr.Microphone() as microphone:
                print("Remain quiet for calibration...")
                recognizer.adjust_for_ambient_noise(
                    microphone, duration=1
                )

                print("SPEAK NOW - 10 seconds", flush=True)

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

            print(f"[AUDIO] Speech detected: {duration:.2f}s")

            if duration < 3.0:
                print(
                    f"[RETRY {attempt}/5] "
                    "Speak continuously for at least 5 seconds."
                )
                continue

            speech = np.concatenate([
                prepared[s["start"]:s["end"]]
                for s in segments
            ])

            if not np.isfinite(speech).all():
                print("[RETRY] Invalid audio signal.")
                continue

            print("[PASS] Voice sample accepted.")
            return speech

        raise SystemExit(
            "[ERROR] Five unsuccessful attempts. "
            "Check microphone settings and try again."
        )

    print("\nGHOST-141 PERSONAL VOICE TEST")
    print("=" * 45)

    phrases = [
        "Ghost 141, I am registering my personal voice today.",
        "Open Chrome and tell me about artificial intelligence.",
        "This assistant should understand my natural speaking voice."
    ]

    samples = []

    for index, phrase in enumerate(phrases, 1):
        samples.append(capture(
            f"Registration sample {index}/3\nSay: {phrase}"
        ))

    signature = engine.create_signature(samples)

    print("\n[PASS] Temporary voice signature created.")

    own_voice = capture(
        "OWNER TEST: Speak a different natural sentence."
    )

    own_score = engine.similarity(signature, own_voice)

    print(f"\n[RESULT] Owner similarity: {own_score:.4f}")

    print("\nAsk another consenting person to speak.")

    other_voice = capture(
        "OTHER SPEAKER TEST: Another person should speak now."
    )

    other_score = engine.similarity(signature, other_voice)

    print("\n--- SPEAKER VERIFICATION REPORT ---")
    print(f"Owner similarity: {own_score:.4f}")
    print(f"Other speaker similarity: {other_score:.4f}")
    print(f"Separation margin: {own_score-other_score:.4f}")

    if own_score > other_score:
        print("[PASS] Owner scored higher in this trial.")
    else:
        print("[WARNING] Speaker separation unsuccessful.")

    print("[INFO] Voice signature was not permanently stored.")
    print("[SUCCESS] Speaker diagnostic completed.")
