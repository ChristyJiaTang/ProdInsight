"""Base collector and shared utilities."""

import json
import hashlib
import time
from pathlib import Path
from dataclasses import dataclass, field, asdict
from typing import Optional
from config import CACHE_DIR


@dataclass
class Source:
    """A single collected source item."""
    title: str
    content: str
    url: str
    source_type: str  # youtube, twitter, web, reddit
    author: Optional[str] = None
    date: Optional[str] = None
    relevance_score: Optional[float] = None
    metadata: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return asdict(self)

    def summary_text(self, max_chars: int = 2000) -> str:
        """Return a truncated version for prompt context."""
        text = f"[{self.source_type.upper()}] {self.title}"
        if self.author:
            text += f" by {self.author}"
        if self.date:
            text += f" ({self.date})"
        text += f"\nURL: {self.url}\n\n{self.content[:max_chars]}"
        if len(self.content) > max_chars:
            text += "\n... [truncated]"
        return text

    @property
    def has_founder_voice(self) -> bool:
        """Heuristic: does this source likely contain direct founder input?"""
        indicators = ["interview", "podcast", "CEO", "founder", "co-founder", "I built", "we built", "our approach", "my philosophy"]
        text = f"{self.title} {self.content[:500]}".lower()
        return any(ind.lower() in text for ind in indicators)


class BaseCollector:
    """Base class for all source collectors."""

    source_type: str = "base"

    def __init__(self):
        self.cache_dir = CACHE_DIR / self.source_type
        self.cache_dir.mkdir(exist_ok=True)

    def _cache_key(self, query: str) -> str:
        return hashlib.md5(f"{self.source_type}:{query}".encode()).hexdigest()

    def _get_cached(self, query: str, max_age_hours: int = 24) -> Optional[list]:
        """Retrieve cached results if fresh enough."""
        cache_file = self.cache_dir / f"{self._cache_key(query)}.json"
        if cache_file.exists():
            data = json.loads(cache_file.read_text())
            age_hours = (time.time() - data.get("timestamp", 0)) / 3600
            if age_hours < max_age_hours:
                return [Source(**s) for s in data["sources"]]
        return None

    def _save_cache(self, query: str, sources: list):
        """Save results to cache."""
        cache_file = self.cache_dir / f"{self._cache_key(query)}.json"
        data = {
            "query": query,
            "timestamp": time.time(),
            "sources": [s.to_dict() for s in sources],
        }
        cache_file.write_text(json.dumps(data, indent=2, default=str))

    def collect(self, product_name: str) -> list[Source]:
        """Override in subclass. Returns list of Source objects."""
        raise NotImplementedError

    def _log(self, msg: str):
        print(f"  [{self.source_type.upper()}] {msg}")
