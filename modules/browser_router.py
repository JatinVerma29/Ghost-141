
"""Ghost-141 explicit Windows browser routing."""

import os
import re
import shutil
import subprocess
import webbrowser

from pathlib import Path
from urllib.parse import quote_plus, urlsplit


class BrowserRouter:

    EXECUTABLES = {
        "chrome": "chrome.exe",
        "edge": "msedge.exe",
        "firefox": "firefox.exe",
        "brave": "brave.exe"
    }

    LOCATIONS = {
        "chrome": "Google/Chrome/Application/chrome.exe",
        "edge": "Microsoft/Edge/Application/msedge.exe",
        "firefox": "Mozilla Firefox/firefox.exe",
        "brave": "BraveSoftware/Brave-Browser/Application/brave.exe"
    }

    ALIASES = {
        "chrome": "chrome",
        "google chrome": "chrome",
        "edge": "edge",
        "microsoft edge": "edge",
        "firefox": "firefox",
        "mozilla firefox": "firefox",
        "brave": "brave",
        "brave browser": "brave",
        "default": "default"
    }

    def __init__(self, settings):
        self.settings = settings

    @classmethod
    def normalize(cls, name):
        return cls.ALIASES.get(
            str(name).strip().lower()
        )

    @classmethod
    def requested_browser(cls, command):
        pattern = (
            r"\b(?:open|launch|start|use|in|using|on|with)"
            r"\s+(?:the\s+)?"
            r"(google chrome|microsoft edge|mozilla firefox|"
            r"brave browser|chrome|edge|firefox|brave)\b"
        )

        match = re.search(pattern, command, re.I)

        if match:
            return cls.normalize(match.group(1))

        return None

    def find_executable(self, browser):
        executable = self.EXECUTABLES.get(browser)

        if not executable:
            return None

        found = shutil.which(executable)

        if found:
            return found

        try:
            import winreg

            registry_path = (
                r"SOFTWARE\Microsoft\Windows\CurrentVersion"
                r"\App Paths" + "\\" + executable
            )

            for hive in (
                winreg.HKEY_CURRENT_USER,
                winreg.HKEY_LOCAL_MACHINE
            ):
                for view in (
                    0,
                    winreg.KEY_WOW64_64KEY,
                    winreg.KEY_WOW64_32KEY
                ):
                    try:
                        with winreg.OpenKey(
                            hive, registry_path, 0,
                            winreg.KEY_READ | view
                        ) as key:

                            value = winreg.QueryValueEx(
                                key, None
                            )[0]

                            value = os.path.expandvars(
                                value.strip('"')
                            )

                            if Path(value).is_file():
                                return value

                    except OSError:
                        continue

        except ImportError:
            pass

        for variable in (
            "PROGRAMFILES",
            "PROGRAMFILES(X86)",
            "LOCALAPPDATA"
        ):
            root = os.getenv(variable)

            if root:
                candidate = (
                    Path(root) / self.LOCATIONS[browser]
                )

                if candidate.is_file():
                    return str(candidate)

        return None

    def open_url(self, url, browser=None):
        url = str(url).strip()

        if not url:
            raise ValueError("Empty website address.")

        if "://" not in url:
            url = "https://" + url

        parsed = urlsplit(url)

        if parsed.scheme not in ("http", "https"):
            raise ValueError("Unsupported website protocol.")

        if not parsed.hostname:
            raise ValueError("Invalid website address.")

        selected = browser or self.normalize(
            getattr(
                self.settings,
                "default_browser",
                "chrome"
            )
        ) or "default"

        if selected == "default":
            if not webbrowser.open(url, new=2):
                raise RuntimeError(
                    "Default browser could not be opened."
                )

            print("[BROWSER] Opened in system default.")
            return True

        executable = self.find_executable(selected)

        if not executable:
            raise RuntimeError(
                f"{selected} is not installed or could not be located."
            )

        subprocess.Popen(
            [executable, url],
            shell=False
        )

        print(f"[BROWSER] Opened in {selected.upper()}")

        return True

    def search(self, query, browser=None):
        query = str(query).strip()

        if not query:
            raise ValueError("Empty search query.")

        url = (
            "https://www.google.com/search?q="
            + quote_plus(query)
        )

        return self.open_url(url, browser)

    def youtube(self, query, browser=None, play=False):
        from urllib.parse import parse_qs
        import yt_dlp

        query = str(query).strip()

        if not query:
            raise ValueError("Empty YouTube query.")

        parsed = urlsplit(query)

        hosts = (
            "youtube.com", "www.youtube.com",
            "m.youtube.com", "youtu.be"
        )

        if parsed.hostname in hosts:
            if parsed.path == "/results":
                query = parse_qs(parsed.query).get(
                    "search_query", [""]
                )[0]
            else:
                return self.open_url(query, browser)


        if play:
            from modules.media_intelligence import MediaIntelligence

            intelligence = MediaIntelligence()

            if intelligence.latest_intent(query):
                try:
                    video = intelligence.resolve_latest(query)

                    if video:
                        url = (
                            "https://www.youtube.com/watch?v="
                            + video["id"]
                            + "&autoplay=1"
                        )

                        print("[MEDIA AI] Latest video:", video["title"])
                        self.open_url(url, browser)
                        return True

                except Exception as exc:
                    print("[MEDIA AI] Creator lookup failed:", type(exc).__name__)

                print("[MEDIA AI] Latest upload could not be verified.")

                self.open_url(
                    "https://www.youtube.com/results?search_query="
                    + quote_plus(query),
                    browser
                )

                return False

        if play:
            print("[MEDIA] Resolving requested video...")

            try:
                options = {
                    "quiet": True,
                    "no_warnings": True,
                    "extract_flat": True,
                    "skip_download": True,
                    "socket_timeout": 15,
                    "retries": 1
                }

                with yt_dlp.YoutubeDL(options) as ydl:
                    result = ydl.extract_info(
                        "ytsearch1:" + query,
                        download=False
                    )

                entries = result.get("entries") or []

                if entries:
                    video = entries[0]
                    video_id = video.get("id", "")

                    if re.fullmatch(r"[A-Za-z0-9_-]{11}", video_id):
                        url = (
                            "https://www.youtube.com/watch?v="
                            + video_id
                            + "&autoplay=1"
                        )

                        print("[MEDIA] Video found:", video.get("title"))
                        self.open_url(url, browser)
                        print("[MEDIA] Video page opened.")
                        return True

            except Exception as exc:
                print("[MEDIA] Lookup failed:", type(exc).__name__)

            print("[MEDIA] Playback lookup failed. Opening results instead.")

        url = (
            "https://www.youtube.com/results?search_query="
            + quote_plus(query)
        )

        self.open_url(url, browser)
        return not play
