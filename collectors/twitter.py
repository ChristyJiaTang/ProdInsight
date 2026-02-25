"""X/Twitter collector — finds high-signal posts via Claude's web_search tool.

No API key needed beyond the Anthropic key used for analysis.
Claude searches site:x.com and site:twitter.com server-side, then we
score results by content quality.
"""

from datetime import datetime
from collectors.base import BaseCollector, Source
from collectors.claude_search import search
from config import MAX_TWITTER_RESULTS

# Keywords that signal high-value founder/builder content
FOUNDER_SIGNALS = [
    "founder", "ceo", "co-founder", "built", "we built", "i built",
    "our approach", "thread", "lessons", "my philosophy",
]
PRODUCT_SIGNALS = [
    "review", "shipped", "launch", "feature", "pricing",
    "onboarding", "ux", "product", "update",
]


def _score(result: dict) -> float:
    text = f"{result.get('title', '')} {result.get('body', '')}".lower()
    score = 1.0
    for kw in FOUNDER_SIGNALS:
        if kw in text:
            score += 2.0
    for kw in PRODUCT_SIGNALS:
        if kw in text:
            score += 1.0
    score += min(len(result.get("body", "")) / 500, 2.0)
    return score


def _extract_username(url: str) -> str:
    parts = url.rstrip("/").split("/")
    for i, part in enumerate(parts):
        if part in ("x.com", "twitter.com") and i + 1 < len(parts):
            candidate = parts[i + 1]
            if candidate and not candidate.startswith("?") and candidate not in (
                "i", "search", "explore", "home"
            ):
                return candidate
    return ""


class TwitterCollector(BaseCollector):
    source_type = "twitter"

    def __init__(self):
        super().__init__()
        self.enabled = True

    def collect(self, product_name: str) -> list[Source]:
        if not self.enabled:
            return []

        cached = self._get_cached(product_name)
        if cached:
            self._log(f"Using cached results ({len(cached)} sources)")
            return cached

        ctx = getattr(self, "search_context", "")
        self._log(f"Searching X/Twitter for '{product_name}' via Claude search...")

        current_year = datetime.now().year
        prompt = (
            f'Search for tweets and X/Twitter posts about "{product_name}"'
            + (f" ({ctx})" if ctx else "")
            + ".\n"
            "Find posts on x.com or twitter.com from founders, CEOs, and users covering:\n"
            "- Product launches and feature announcements\n"
            "- Founder/CEO threads and reflections\n"
            "- User reviews, praise, and complaints\n"
            "- Comparisons with competitors\n"
            f'Try searches like: twitter "{product_name}" founder, '
            f'x.com "{product_name}" review, "{product_name}" CEO thread.\n\n'
            f"Prefer recent posts from {current_year - 1} or {current_year}.\n\n"
            f"Return up to {MAX_TWITTER_RESULTS} unique x.com or twitter.com URLs as JSON:\n"
            '[{"href": "url", "title": "title", "body": "snippet"}]'
        )

        raw = search(prompt, max_results=MAX_TWITTER_RESULTS, max_searches=2)
        self._log(f"  -> {len(raw)} raw results")

        # Keep only x.com / twitter.com URLs, deduplicate
        seen: set[str] = set()
        candidates = []
        for r in raw:
            url = r["href"]
            if url in seen:
                continue
            if "x.com" not in url and "twitter.com" not in url:
                continue
            seen.add(url)
            r["_score"] = _score(r)
            candidates.append(r)

        candidates.sort(key=lambda r: r["_score"], reverse=True)
        top = candidates[:MAX_TWITTER_RESULTS]

        sources = []
        for r in top:
            url = r["href"]
            username = _extract_username(url)
            title = r.get("title", "")
            body = r.get("body", "")
            content = f"{title}\n\n{body}".strip() if body else title

            sources.append(Source(
                title=title[:120] if title else f"Post from @{username}",
                content=content,
                url=url,
                source_type="twitter",
                author=f"@{username}" if username else None,
                relevance_score=r["_score"],
                metadata={"via": "claude_web_search"},
            ))

        self._log(f"Collected {len(sources)} X/Twitter results")
        self._save_cache(product_name, sources)
        return sources
