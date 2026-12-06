
import re
import unicodedata
from difflib import SequenceMatcher
from urllib.parse import urlsplit

import yt_dlp


class MediaIntelligence:

    @staticmethod
    def normalize(value):
        value = unicodedata.normalize("NFKC", str(value))
        return "".join(c for c in value.casefold() if c.isalnum())

    @staticmethod
    def extract(target, limit=5):
        options = {
            "quiet": True,
            "no_warnings": True,
            "extract_flat": True,
            "skip_download": True,
            "playlistend": limit,
            "socket_timeout": 15,
            "retries": 1
        }

        with yt_dlp.YoutubeDL(options) as ydl:
            result = ydl.extract_info(target, download=False)

        if not result:
            return []

        return [
            entry for entry in (result.get("entries") or [])
            if entry
        ]

    @staticmethod
    def latest_intent(query):
        return bool(re.search(
            r"\b(latest|newest|most recent|recent upload)\b",
            query,
            re.I
        ))

    def creator_name(self, query):
        name = re.sub(
            r"\b(play|watch|latest|newest|most recent|recent upload|video|videos|upload|uploads|of|from|by|on youtube|youtube|channel)\b",
            " ",
            query,
            flags=re.I
        )

        return " ".join(name.split()).strip(" @'\"")

    def resolve_latest(self, query):
        creator = self.creator_name(query)

        if not creator:
            return None

        print("[MEDIA AI] Creator requested:", creator)

        expected = self.normalize(creator)
        candidates = {}

        # Discover creator from public video metadata.
        entries = self.extract("ytsearch10:" + creator, 10)

        for entry in entries:
            channel = entry.get("channel") or entry.get("uploader") or ""
            channel_id = entry.get("channel_id") or ""
            uploader_id = entry.get("uploader_id") or ""

            names = [channel, uploader_id]

            score = max(
                SequenceMatcher(
                    None,
                    expected,
                    self.normalize(name)
                ).ratio()
                for name in names
            )

            if re.fullmatch(r"UC[A-Za-z0-9_-]{22}", channel_id):
                url = "https://www.youtube.com/channel/" + channel_id
            elif re.fullmatch(r"@[A-Za-z0-9_.-]+", uploader_id):
                url = "https://www.youtube.com/" + uploader_id
            else:
                continue

            previous = candidates.get(url)

            if previous is None or score > previous[0]:
                candidates[url] = (score, channel)

        ranked = sorted(
            candidates.items(),
            key=lambda item: item[1][0],
            reverse=True
        )

        if not ranked:
            print("[MEDIA AI] No matching creator found.")
            return None

        url, (score, channel) = ranked[0]

        if score < 0.80:
            print("[MEDIA AI] Creator match uncertain.")
            return None

        if len(ranked) > 1:
            second_score = ranked[1][1][0]

            if score - second_score < 0.05:
                print("[MEDIA AI] Multiple similar creators.")
                return None

        print("[MEDIA AI] Creator matched:", channel)
        print("[MEDIA AI] Retrieving latest upload...")

        uploads = self.extract(url + "/videos", 3)

        for video in uploads:
            video_id = video.get("id", "")

            if re.fullmatch(r"[A-Za-z0-9_-]{11}", video_id):
                if video.get("live_status") in (
                    "is_upcoming", "is_live"
                ):
                    continue

                return {
                    "id": video_id,
                    "title": video.get("title") or "Latest video",
                    "channel": channel
                }

        return None
