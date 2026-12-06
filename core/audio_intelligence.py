
"""Ghost-141 local audio intelligence."""

import numpy as np
import torch
import noisereduce as nr
import soundfile as sf

from scipy.signal import resample_poly
from math import gcd
from silero_vad import load_silero_vad, get_speech_timestamps


class AudioIntelligence:

    SAMPLE_RATE = 16000

    def __init__(self):
        self.vad = load_silero_vad()
        self.vad.eval()
        print("[AUDIO AI] Local speech detection ready.")

    def prepare(self, audio, sample_rate):
        audio = np.asarray(audio, dtype=np.float32)

        if audio.ndim > 1:
            audio = audio.mean(axis=1)

        if sample_rate != self.SAMPLE_RATE:
            divisor = gcd(sample_rate, self.SAMPLE_RATE)
            audio = resample_poly(
                audio,
                self.SAMPLE_RATE // divisor,
                sample_rate // divisor
            )

        return np.clip(audio, -1.0, 1.0).astype(np.float32)

    def suppress_noise(self, audio):
        if len(audio) < 1600 or np.max(np.abs(audio)) < 1e-7:
            return audio

        cleaned = nr.reduce_noise(
            y=audio,
            sr=self.SAMPLE_RATE,
            stationary=False,
            prop_decrease=0.65
        )

        return np.clip(cleaned, -1.0, 1.0).astype(np.float32)

    def detect_speech(self, audio):
        with torch.inference_mode():
            return get_speech_timestamps(
                torch.from_numpy(audio),
                self.vad,
                sampling_rate=self.SAMPLE_RATE,
                threshold=0.5,
                min_speech_duration_ms=250,
                min_silence_duration_ms=350,
                speech_pad_ms=250
            )

    def analyze(self, audio, sample_rate):
        prepared = self.prepare(audio, sample_rate)
        cleaned = self.suppress_noise(prepared)
        segments = self.detect_speech(cleaned)

        speech_seconds = sum(
            segment["end"] - segment["start"]
            for segment in segments
        ) / self.SAMPLE_RATE

        return {
            "audio": cleaned,
            "segments": segments,
            "speech_seconds": speech_seconds,
            "has_speech": speech_seconds >= 0.25
        }


if __name__ == "__main__":
    from pathlib import Path
    import winsound

    path = Path("voice_diagnostic.wav")

    if not path.exists():
        raise SystemExit("[ERROR] voice_diagnostic.wav not found.")

    engine = AudioIntelligence()

    silence = np.zeros(32000, dtype=np.float32)
    result = engine.analyze(silence, 16000)

    assert not result["has_speech"], "Silence test failed"
    print("[PASS] Silence rejection")

    audio, rate = sf.read(str(path), dtype="float32")

    result = engine.analyze(audio, rate)

    print("\n--- AUDIO INTELLIGENCE REPORT ---")
    print(f"Original sample rate: {rate}")
    print("Processed sample rate: 16000")
    print(f"Speech detected: {result['has_speech']}")
    print(f"Speech segments: {len(result['segments'])}")
    print(f"Speech duration: {result['speech_seconds']:.2f}s")

    output = Path("voice_diagnostic_cleaned.wav")

    sf.write(
        str(output),
        result["audio"],
        16000,
        subtype="PCM_16"
    )

    print(f"[OUTPUT] {output.resolve()}")

    print("\n[PLAYBACK] Original recording")
    winsound.PlaySound(str(path), winsound.SND_FILENAME)

    print("\n[PLAYBACK] Noise-reduced recording")
    winsound.PlaySound(str(output), winsound.SND_FILENAME)

    print("\n[SUCCESS] Audio intelligence diagnostic completed.")
