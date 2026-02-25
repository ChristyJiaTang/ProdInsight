"""Shared web-search client backed by Claude's built-in web_search tool.

Every collector calls search() to find web content.
Claude executes searches server-side — no extra API keys beyond the
ANTHROPIC_API_KEY already required for analysis.
"""

import re
import json
import time
import threading
import anthropic
from config import ANTHROPIC_API_KEY

# Use Haiku for search — fast and cheap (~$0.001 per call)
_SEARCH_MODEL = "claude-haiku-4-5-20251001"

_client: anthropic.Anthropic | None = None

# Fully serialize search calls — each web_search reads full pages (~10k tokens
# each), so concurrent calls easily exceed the 50k input tokens/min Haiku limit.
_semaphore = threading.Semaphore(1)


def _get_client() -> anthropic.Anthropic:
    global _client
    if _client is None:
        _client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
    return _client


def _normalize(results: list) -> list[dict]:
    """Ensure every result has href / title / body keys."""
    out = []
    for r in results:
        if not isinstance(r, dict):
            continue
        href = r.get("href") or r.get("url") or r.get("link", "")
        if not href:
            continue
        out.append({
            "href": href,
            "title": r.get("title", ""),
            "body": r.get("body") or r.get("snippet") or r.get("description", ""),
        })
    return out


def _parse_response(response) -> list[dict]:
    """Extract a JSON list of search results from Claude's text response."""
    for block in response.content:
        if not hasattr(block, "text"):
            continue
        text = block.text.strip()

        # Strip markdown code fences if Claude wrapped the JSON
        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```$", "", text).strip()

        # Direct parse if the whole response is an array
        if text.startswith("["):
            try:
                results = json.loads(text)
                if isinstance(results, list):
                    return _normalize(results)
            except json.JSONDecodeError:
                pass

        # Find the last/largest JSON array in the text
        for m in reversed(list(re.finditer(r"\[[\s\S]+?\]", text))):
            try:
                results = json.loads(m.group())
                if isinstance(results, list) and results:
                    return _normalize(results)
            except json.JSONDecodeError:
                continue

    return []


def search(prompt: str, max_results: int = 10, max_searches: int = 4) -> list[dict]:
    """Search the web via Claude's web_search tool.

    Args:
        prompt:       Natural-language search instruction (can ask for multiple
                      sub-queries or include site: constraints).
        max_results:  Cap on results returned.
        max_searches: How many individual web_search calls Claude may make.

    Returns:
        list of dicts with keys: href, title, body
    """
    if not ANTHROPIC_API_KEY:
        return []

    full_prompt = (
        f"{prompt}\n\n"
        f"Return ONLY a JSON array of up to {max_results} unique, relevant results:\n"
        f'[{{"href": "full URL", "title": "page title", "body": "1-2 sentence summary"}}]\n'
        "Output the raw JSON array only — no prose, no markdown code fences."
    )

    with _semaphore:
        for attempt in range(2):
            try:
                response = _get_client().messages.create(
                    model=_SEARCH_MODEL,
                    max_tokens=2000,
                    tools=[{
                        "type": "web_search_20250305",
                        "name": "web_search",
                        "max_uses": max_searches,
                    }],
                    messages=[{"role": "user", "content": full_prompt}],
                )
                results = _parse_response(response)
                return results[:max_results]
            except anthropic.RateLimitError:
                if attempt == 0:
                    print("  [SEARCH] Rate limited — waiting 30s before retry...")
                    time.sleep(30)
                else:
                    print("  [SEARCH] Rate limited on retry — skipping")
                    return []
            except anthropic.APIError as e:
                print(f"  [SEARCH] API error — {e}")
                return []
            except Exception as e:
                print(f"  [SEARCH] Unexpected error — {e}")
                return []
    return []
