import pyaudio
import speech_recognition as sr


def list_input_devices():

    audio = pyaudio.PyAudio()
    devices = []

    try:
        for index in range(audio.get_device_count()):

            info = audio.get_device_info_by_index(index)

            if info["maxInputChannels"] <= 0:
                continue

            host = audio.get_host_api_info_by_index(
                info["hostApi"]
            )

            devices.append({
                "index": index,
                "name": " ".join(info["name"].split()),
                "channels": int(info["maxInputChannels"]),
                "sample_rate": int(info["defaultSampleRate"]),
                "host_api": host["name"]
            })

        return devices

    finally:
        audio.terminate()


def get_default_microphone():

    audio = pyaudio.PyAudio()

    try:
        info = audio.get_default_input_device_info()

        return {
            "index": int(info["index"]),
            "name": info["name"]
        }

    except OSError:
        return None

    finally:
        audio.terminate()


def calibrate_microphone(device_index=None):

    recognizer = sr.Recognizer()

    try:
        with sr.Microphone(
            device_index=device_index
        ) as source:

            print("Please remain silent for 2 seconds...")

            recognizer.adjust_for_ambient_noise(
                source,
                duration=2
            )

        threshold = float(recognizer.energy_threshold)

        print("[SUCCESS] Ambient noise calibration completed.")
        print(f"[MIC] Energy threshold: {threshold:.2f}")

        return {
            "success": True,
            "energy_threshold": threshold
        }

    except Exception:
        print("[WARNING] Microphone calibration failed.")

        return {
            "success": False,
            "energy_threshold": None
        }
