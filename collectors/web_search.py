"""Web search collector — uses Claude's built-in web_search tool."""

from datetime import datetime
from collectors.base import BaseCollector, Source
from collectors.claude_search import search
from config import MAX_WEB_RESULTS, PRIORITY_DOMAINS


class WebSearchCollector(BaseCollector):
    source_type = "web"

    def collect(self, product_name: str) -> list[Source]:
        cached = self._get_cached(product_name)
        if cached:
            self._log(f"Using cached results ({len(cached)} sources)")
            return cached

        ctx = getattr(self, "search_context", "")
        q = f"{product_name} {ctx}".strip()
        self._log(f"Searching web for '{q}' via Claude search...")

        current_year = datetime.now().year
        priority_hint = ", ".join(PRIORITY_DOMAINS[:4])
        prompt = (
            f'Search for comprehensive information about "{product_name}"'
            + (f" ({ctx})" if ctx else "")
            + ".\n"
            "Run multiple searches covering:\n"
            "- Product reviews and user experiences\n"
            "- Founder or CEO interviews and commentary\n"
            "- Growth strategy, business model, pricing analysis\n"
            "- Competitor comparisons and market positioning\n"
            f"- Articles from high-signal sources ({priority_hint})\n\n"
            f"Prioritize results from {current_year - 1} or {current_year}. "
            "Avoid articles older than 18 months where more recent coverage exists.\n\n"
            f"Return up to {MAX_WEB_RESULTS} unique results as a JSON array:\n"
            '[{"href": "url", "title": "title", "body": "1-2 sentence summary"}]'
        )

        raw = search(prompt, max_results=MAX_WEB_RESULTS, max_searches=2)
        self._log(f"  -> {len(raw)} raw results")

        seen = set()
        sources = []
        for r in raw:
            url = r["href"]
            if url in seen:
                continue
            seen.add(url)
            sources.append(Source(
                title=r["title"],
                content=r["body"],
                url=url,
                source_type="web",
            ))

        self._log(f"Found {len(sources)} web results")
        self._save_cache(product_name, sources)
        return sources
