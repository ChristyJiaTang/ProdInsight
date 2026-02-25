"""YouTube collector — searches for interviews, demos, and podcasts, then extracts transcripts."""

import re
import threading
from googleapiclient.discovery import build
from youtube_transcript_api import YouTubeTranscriptApi
from collectors.base import BaseCollector, Source
from config import YOUTUBE_API_KEY, MAX_YOUTUBE_RESULTS, PRIORITY_YOUTUBE_CHANNELS


class YouTubeCollector(BaseCollector):
    source_type = "youtube"

    def __init__(self):
        super().__init__()
        if not YOUTUBE_API_KEY:
            self._log("No YouTube API key — skipping")
            self.enabled = False
            return
        self.enabled = True
        self.youtube = build("youtube", "v3", developerKey=YOUTUBE_API_KEY)

    def _search_videos(self, query: str, max_results: int = 5) -> list[dict]:
        """Search YouTube for videos matching query."""
        try:
            request = self.youtube.search().list(
                q=query,
                part="snippet",
                type="video",
                maxResults=max_results,
                order="relevance",
                relevanceLanguage="en",
            )
            response = request.execute()
            return response.get("items", [])
        except Exception as e:
            self._log(f"YouTube search failed: {e}")
            return []

    def _get_video_stats(self, video_ids: list[str]) -> dict:
        """Get view counts for videos. YouTube API allows max 50 IDs per request."""
        stats = {}
        for i in range(0, len(video_ids), 50):
            batch = video_ids[i:i + 50]
            try:
                response = self.youtube.videos().list(
                    part="statistics,contentDetails",
                    id=",".join(batch),
                ).execute()
                for item in response.get("items", []):
                    stats[item["id"]] = {
                        "views": int(item["statistics"].get("viewCount", 0)),
                        "likes": int(item["statistics"].get("likeCount", 0)),
                        "duration": item["contentDetails"].get("duration", ""),
                    }
            except Exception as e:
                self._log(f"Stats fetch failed for batch {i//50 + 1}: {e}")
        return stats

    def _get_transcript(self, video_id: str) -> str:
        """Extract transcript with hard 10s daemon-thread timeout."""
        result = [""]
        def _fetch():
            try:
                ytt_api = YouTubeTranscriptApi()
                transcript = ytt_api.fetch(video_id, languages=["en"])
                result[0] = " ".join(snippet.text for snippet in transcript.snippets)
            except Exception:
                pass
        t = threading.Thread(target=_fetch, daemon=True)
        t.start()
        t.join(timeout=10)
        return result[0]

    def _is_priority_channel(self, channel_title: str) -> bool:
        """Check if video is from a priority podcast/channel."""
        channel_lower = channel_title.lower()
        for priority in PRIORITY_YOUTUBE_CHANNELS:
            if priority.lower() in channel_lower:
                return True
        return False

    def collect(self, product_name: str) -> list[Source]:
        if not self.enabled:
            return []

        cached = self._get_cached(product_name)
        if cached:
            self._log(f"Using cached results ({len(cached)} sources)")
            return cached

        ctx = getattr(self, "search_context", "")
        q = f"{product_name} {ctx}".strip()
        self._log(f"Searching YouTube for '{q}'...")

        queries = [
            f"{q} founder interview",
            f"{q} startup demo review",
            f'"{product_name}" {ctx} CEO interview'.strip(),
            f'"{product_name}" {ctx} podcast'.strip(),
        ]

        # Add priority channel searches
        for channel in PRIORITY_YOUTUBE_CHANNELS[:3]:
            queries.append(f"{q} {channel}")

        seen_ids = set()
        videos = []

        for query in queries:
            results = self._search_videos(query, max_results=3)
            for item in results:
                vid_id = item["id"]["videoId"]
                if vid_id in seen_ids:
                    continue
                seen_ids.add(vid_id)
                snippet = item["snippet"]
                videos.append({
                    "id": vid_id,
                    "title": snippet["title"],
                    "channel": snippet["channelTitle"],
                    "date": snippet["publishedAt"][:10],
                    "description": snippet.get("description", ""),
                    "is_priority": self._is_priority_channel(snippet["channelTitle"]),
                })

        if not videos:
            self._log("No videos found")
            return []

        # Get stats for ranking
        video_ids = [v["id"] for v in videos]
        stats = self._get_video_stats(video_ids)

        # Score and rank: priority channels get a 5x boost
        for v in videos:
            s = stats.get(v["id"], {})
            v["views"] = s.get("views", 0)
            v["score"] = v["views"] * (5 if v["is_priority"] else 1)

        videos.sort(key=lambda x: x["score"], reverse=True)
        top_videos = videos[:5]  # cap at 5 to keep transcript fetching fast

        self._log(f"Found {len(top_videos)} videos, extracting transcripts...")

        sources = []
        for v in top_videos:
            transcript = self._get_transcript(v["id"])
            content = transcript if transcript else v["description"]

            # Truncate very long transcripts but keep enough for analysis
            if len(content) > 15000:
                content = content[:15000] + "\n\n[... transcript truncated at 15,000 chars]"

            source = Source(
                title=v["title"],
                content=content,
                url=f"https://youtube.com/watch?v={v['id']}",
                source_type="youtube",
                author=v["channel"],
                date=v["date"],
                relevance_score=v["score"],
                metadata={
                    "views": v["views"],
                    "is_priority_channel": v["is_priority"],
                    "has_transcript": bool(transcript),
                },
            )
            sources.append(source)

        self._log(f"Collected {len(sources)} YouTube sources ({sum(1 for s in sources if s.metadata.get('has_transcript'))} with transcripts)")
        self._save_cache(product_name, sources)
        return sources
