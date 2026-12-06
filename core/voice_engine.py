"""Ghost-141 Voice Engine 3.0: half-duplex, Whisper STT, serialized dispatch."""
import os
import re
import time
import threading
import requests
from core.voice_utils import is_stop

try:
    import speech_recognition as sr
    import pyaudio
    VOICE_AVAILABLE = True
except ImportError as exc:
    sr = None
    VOICE_AVAILABLE = False
    print(f'[VOICE] Disabled: {exc}')

WAKE_WORDS = (
    'ghost-141', 'ghost 141', 'ghost141',
    'ghost one four one', 'ghost dash', 'ghost'
)
STOP_WORDS = {'stop', 'enough', 'quiet', 'silence', 'shut up', 'pause', 'ok stop', 'stop it'}
STT_CORRECTIONS = {'charge jpt':'ChatGPT', 'charge gpt':'ChatGPT', 'chart gpt':'ChatGPT',
                   'chat gbt':'ChatGPT', 'you tube':'YouTube', "what's app":'WhatsApp',
                   'crop model':'Groq model', 'grow model':'Groq model'}

class VoiceEngine:
    def __init__(self, settings, brain, speaker, wake_word='ghost-141'):
        self.settings, self.brain, self.speaker = settings, brain, speaker
        self.wake_word = wake_word
        self._active = True
        self._busy = threading.Event()
        self._command_lock = threading.Lock()
        self.submit = self._process_command
        self.recognizer = None
        self.mic_index = None
        self._awake_until = 0.0
        self._session = requests.Session()
        self.followup = 45.0
        self.strict = os.getenv('GHOST_STRICT_WAKE', '0') == '1'
        self.google_fallback = os.getenv('GHOST_GOOGLE_FALLBACK', '1') == '1'
        self.model = os.getenv('GHOST_STT_MODEL', 'whisper-large-v3-turbo')
        if not VOICE_AVAILABLE:
            return
        self.recognizer = sr.Recognizer()
        self.recognizer.energy_threshold = getattr(
            settings, "microphone_energy_threshold", 300
        )
        self.recognizer.dynamic_energy_threshold = True
        self.recognizer.pause_threshold = 1.25
        self.recognizer.phrase_threshold = 0.35
        self.recognizer.non_speaking_duration = 0.5
        self.recognizer.operation_timeout = 10
        preferred = getattr(settings, "microphone_index", None)

        if preferred is not None:
            try:
                with sr.Microphone(device_index=preferred):
                    pass
                self.mic_index = preferred
            except Exception:
                print("[VOICE] Saved microphone unavailable.")
                self.mic_index = self._find_best_mic()
        else:
            self.mic_index = self._find_best_mic()
        self._calibrate_once()

        from core.live_voice_intelligence import LiveVoiceIntelligence

        self.voice_intelligence = LiveVoiceIntelligence(settings)


    def _find_best_mic(self):
        candidates = [None]
        try:
            candidates.extend(range(len(sr.Microphone.list_microphone_names())))
        except Exception:
            pass
        for index in candidates:
            try:
                with sr.Microphone(device_index=index):
                    pass
                print(f'[VOICE] Microphone: {index if index is not None else "default"}')
                return index
            except Exception:
                continue
        print('[VOICE] No working microphone found')
        return None

    def _calibrate_once(self):
        try:
            with sr.Microphone(device_index=self.mic_index) as source:
                print('[VOICE] Calibrating — remain quiet')
                self.recognizer.adjust_for_ambient_noise(source, duration=1.5)
                self.recognizer.energy_threshold = max(150, self.recognizer.energy_threshold)
                print(f'[VOICE] Threshold: {self.recognizer.energy_threshold:.0f}')
        except Exception as exc:
            print(f'[VOICE] Calibration failed: {exc}')

    def _correct(self, text):
        for wrong, right in STT_CORRECTIONS.items():
            # Context-specific Groq corrections only for explicit AI questions.
            if wrong in ('crop model', 'grow model') and not re.search(r'\b(ai|using|running|powered|language model)\b', text, re.I):
                continue
            text = re.sub(r'(?<!\w)' + re.escape(wrong) + r'(?!\w)', lambda _: right, text, flags=re.I)
        return text.strip()

    def _split_wake(self, text):
        words = WAKE_WORDS if self.wake_word.lower() == "ghost-141" else ()
        aliases = sorted(
            set(words + (self.wake_word.lower(),)),
            key=len, reverse=True
        )
        pattern = r'^(?:(?:hey|ok|okay)\s+)?(?:' + '|'.join(map(re.escape, aliases)) + r')(?=$|[\s,.:!?])'
        match = re.match(pattern, text.strip(), re.I)
        return bool(match), text.strip()[match.end():].lstrip(' ,.:!?') if match else text.strip()


    def _transcribe(self, audio):
        key = getattr(self.settings, "groq_api_key", "")
        preferred = getattr(self.settings, "language", "auto")
        wav = audio.get_wav_data(
            convert_rate=16000, convert_width=2
        )

        if key:
            # GHOST141_NETWORK_RETRY
            from requests.adapters import HTTPAdapter
            from urllib3.util.retry import Retry

            if not getattr(self, "_retry_configured", False):
                retry = Retry(
                    total=1,
                    connect=1,
                    read=0,
                    status=0,
                    backoff_factor=0.5
                )

                self._session.mount(
                    "https://",
                    HTTPAdapter(max_retries=retry)
                )

                self._retry_configured = True

            models = list(dict.fromkeys([
                self.model, "whisper-large-v3-turbo"
            ]))

            for model in models:
                payload = {
                    "model": model,
                    "temperature": "0",
                    "response_format": "verbose_json"
                }

                if preferred in ("en", "hi"):
                    payload["language"] = preferred

                try:
                    response = self._session.post(
                        "https://api.groq.com/openai/v1/audio/transcriptions",
                        headers={
                            "Authorization": f"Bearer {key}"
                        },
                        files={
                            "file": (
                                "command.wav", wav, "audio/wav"
                            )
                        },
                        data=payload,
                        timeout=(5, 25)
                    )

                    if not response.ok:
                        print(
                            f"[STT] {model}: HTTP "
                            f"{response.status_code}"
                        )
                        continue

                    result = response.json()
                    text = str(result.get("text", "")).strip()
                    language = result.get("language", "unknown")
                    segments = result.get("segments") or []
                    if preferred == "auto" and str(language).lower() not in ("en", "hi", "english", "hindi"):
                        print("[STT] Unsupported language ignored.")
                        continue

                    if not text:
                        return None

                    if segments:
                        uncertain = all(
                            float(s.get("avg_logprob", 0)) < -1.0
                            or float(s.get("no_speech_prob", 0)) > 0.6
                            for s in segments
                        )

                        if uncertain:
                            print("[STT] Unclear speech ignored.")
                            return None

                    print(f"[STT] {model} | Language: {language}")
                    return text

                except (requests.RequestException, ValueError) as exc:
                    print(
                        f"[STT] Recognition unavailable: "
                        f"{type(exc).__name__}"
                    )

        if self.google_fallback:
            language = "hi-IN" if preferred == "hi" else "en-IN"

            try:
                text = self.recognizer.recognize_google(
                    audio, language=language
                )
                print(f"[STT] Google fallback | {language}")
                return text

            except (sr.UnknownValueError, sr.RequestError):
                pass

        return None

    def _blocked(self):
        return (self._busy.is_set() or getattr(self.brain, 'voice_muted', False)
                or bool(getattr(self.speaker, 'is_speaking', False)))

    def _process_command(self, command):
        # Legacy entry point. The supplied main.py replaces submit with a queue.
        with self._command_lock:
            self._busy.set()
            try:
                self.brain.process(command)
            finally:
                self._busy.clear()

    def listen_loop(self):
        if not VOICE_AVAILABLE:
            return
        print(f'[VOICE] v4.4 | Voice Intelligence | {self.model} | wake: {self.wake_word} | strict: {self.strict}')
        if not self.voice_intelligence.ready:
            print("[VOICE] Microphone listener disabled.")
            return

        while self._active:
            try:
                if self._blocked():
                    time.sleep(0.15)
                    continue
                with sr.Microphone(device_index=self.mic_index) as source:
                    audio = self.recognizer.listen(source, timeout=2, phrase_time_limit=25)
                if self._blocked() or not self._active:
                    continue
                audio = self.voice_intelligence.process(audio)

                if audio is None:
                    continue

                if self._blocked() or not self._active:
                    continue

                text = self._transcribe(audio)
                if not text or self._blocked() or not self._active:
                    continue
                text = self._correct(text)
                woke, command = self._split_wake(text)
                if not woke and not is_stop(command) and (self.strict or time.monotonic() > self._awake_until):
                    continue
                print("[VOICE] Command recognized.")
                if not command:
                    self._awake_until = time.monotonic() + self.followup
                    self.speaker.say('Yes, sir?' if self.brain.is_owner else 'Yes?')
                    continue
                if is_stop(command):
                    self.speaker.stop_speaking()
                    self._awake_until = 0
                    continue
                self._awake_until = time.monotonic() + self.followup
                self.submit(command)
            except sr.WaitTimeoutError:
                continue
            except Exception as exc:
                print(f'[VOICE] Listening error: {type(exc).__name__}: {exc}')
                time.sleep(1)
        self._session.close()

    def stop(self):
        self._active = False