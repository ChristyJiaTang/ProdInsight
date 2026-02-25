"""Reddit collector — searches Reddit's public JSON API directly (no key needed),
then enriches each post with full text and top comments."""

import time
import datetime
import requests
from concurrent.futures import ThreadPoolExecutor, as_completed

from collectors.base import BaseCollector, Source
from config import MAX_REDDIT_RESULTS

_HEADERS = {"User-Agent": "ProdInsight/1.0 (research tool; non-commercial)"}
_SEARCH_URL = "https://www.reddit.com/search.json"


def _reddit_search(query: str, limit: int = 25, sort: str = "relevance") -> list[dict]:
    """Hit Reddit's public search endpoint. Returns raw post dicts."""
    try:
        resp = requests.get(
            _SEARCH_URL,
            params={"q": query, "sort": sort, "limit": limit, "type": "link"},
            headers=_HEADERS,
            timeout=10,
        )
        if resp.status_code != 200:
            return []
        children = resp.json()["data"]["children"]
        return [c["data"] for c in children if c.get("kind") == "t3"]
    except Exception:
        return []


def _fetch_post_content(post: dict) -> dict:
    """Fetch full selftext + top comments for a post via its .json endpoint."""
    permalink = post.get("permalink", "")
    if not permalink:
        return post

    url = f"https://www.reddit.com{permalink}.json?limit=8&raw_json=1"
    try:
        resp = requests.get(url, headers=_HEADERS, timeout=8)
        if resp.status_code != 200:
            return post
        data = resp.json()
        full_post = data[0]["data"]["children"][0]["data"]
        comments_listing = data[1]["data"]["children"]

        top_comments = []
        for c in comments_listing[:6]:
            if c.get("kind") != "t1":
                continue
            body = c["data"].get("body", "").strip()
            if body and body not in ("[deleted]", "[removed]"):
                top_comments.append(body[:400])

        selftext = full_post.get("selftext", "").strip()
        if selftext in ("[deleted]", "[removed]"):
            selftext = ""

        post["_selftext"] = selftext
        post["_top_comments"] = top_comments
    except Exception:
        pass

    return post


def _post_to_source(post: dict) -> Source:
    """Convert a Reddit post dict (optionally enriched) into a Source."""
    permalink = post.get("permalink", "")
    url = f"https://www.reddit.com{permalink}" if permalink else post.get("url", "")

    # Build content: selftext + top comments (if enriched), else title + snippet
    parts = []
    selftext = post.get("_selftext", post.get("selftext", "")).strip()
    if selftext and selftext not in ("[deleted]", "[removed]"):
        parts.append(selftext[:600])
    top_comments = post.get("_top_comments", [])
    if top_comments:
        parts.append("Top comments:\n" + "\n---\n".join(top_comments))
    content = "\n\n".join(parts) if parts else post.get("title", "")

    ts = post.get("created_utc", 0)
    date_str = datetime.datetime.utcfromtimestamp(ts).strftime("%Y-%m-%d") if ts else None

    return Source(
        title=post.get("title", ""),
        content=content,
        url=url,
        source_type="reddit",
        author=f"u/{post['author']}" if post.get("author") else None,
        date=date_str,
        metadata={
            "subreddit": post.get("subreddit", ""),
            "score": post.get("score", 0),
            "num_comments": post.get("num_comments", 0),
            "enriched": "_selftext" in post or "_top_comments" in post,
        },
    )


class RedditCollector(BaseCollector):
    source_type = "reddit"

    def collect(self, product_name: str) -> list[Source]:
        cached = self._get_cached(product_name)
        if cached:
            self._log(f"Using cached results ({len(cached)} sources)")
            return cached

        ctx = getattr(self, "search_context", "")
        q = f"{product_name} {ctx}".strip()
        self._log(f"Searching Reddit for '{q}'...")

        # Run multiple complementary queries; add small delay to respect rate limits
        queries = [
            q,
            f"{q} review",
            f"{q} vs alternative",
        ]

        seen_ids: set[str] = set()
        all_posts: list[dict] = []

        for i, query in enumerate(queries):
            if i > 0:
                time.sleep(1)  # polite delay between Reddit requests
            posts = _reddit_search(query, limit=15)
            self._log(f"  Query '{query[:50]}' -> {len(posts)} posts")
            for p in posts:
                pid = p.get("id", "")
                if pid and pid not in seen_ids:
                    seen_ids.add(pid)
                    all_posts.append(p)

        if not all_posts:
            self._log("No Reddit posts found")
            return []

        # Sort by score × recency signal, cap at MAX_REDDIT_RESULTS
        all_posts.sort(key=lambda p: p.get("score", 0), reverse=True)
        top_posts = all_posts[:MAX_REDDIT_RESULTS]

        # Enrich top posts with full text + comments in parallel
        self._log(f"Enriching {len(top_posts)} posts with full text and comments...")
        enriched: list[dict] = []
        with ThreadPoolExecutor(max_workers=5) as ex:
            futures = {ex.submit(_fetch_post_content, p): p for p in top_posts}
            for future in as_completed(futures, timeout=25):
                try:
                    enriched.append(future.result())
                except Exception:
                    enriched.append(futures[future])

        # Re-sort by original order (futures may complete out of order)
        id_order = {p.get("id"): i for i, p in enumerate(top_posts)}
        enriched.sort(key=lambda p: id_order.get(p.get("id"), 999))

        sources = [_post_to_source(p) for p in enriched]
        enriched_count = sum(1 for s in sources if s.metadata.get("enriched"))
        self._log(f"Found {len(sources)} Reddit posts ({enriched_count} with full text)")
        self._save_cache(product_name, sources)
        return sources
