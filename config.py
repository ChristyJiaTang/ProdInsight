"""Configuration and environment variable management."""

import os
from pathlib import Path
from dotenv import load_dotenv

# Load .env from project root
PROJECT_ROOT = Path(__file__).parent
load_dotenv(PROJECT_ROOT / ".env")


# --- API Keys ---
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
YOUTUBE_API_KEY = os.getenv("YOUTUBE_API_KEY", "")

# --- Model ---
CLAUDE_MODEL = os.getenv("CLAUDE_MODEL", "claude-sonnet-4-20250514")

# --- Paths ---
CACHE_DIR = PROJECT_ROOT / "cache"
OUTPUT_DIR = PROJECT_ROOT / "reports"
TRACKING_DIR = PROJECT_ROOT / "tracking" / "snapshots"
CACHE_DIR.mkdir(exist_ok=True)
OUTPUT_DIR.mkdir(exist_ok=True)

# --- Collector settings ---
MAX_YOUTUBE_RESULTS = 10
MAX_TWITTER_RESULTS = 30
MAX_WEB_RESULTS = 15
MAX_REDDIT_RESULTS = 10

# --- Source priority podcasts/channels to target ---
PRIORITY_YOUTUBE_CHANNELS = [
    "Lenny's Podcast",
    "20VC with Harry Stebbings",
    "Latent Space",
    "a16z",
    "Y Combinator",
    "Lex Fridman",
    "My First Million",
    "All-In Podcast",
    "The Logan Bartlett Show",
]

PRIORITY_DOMAINS = [
    "a16z.com",
    "sequoiacap.com",
    "sacra.com",
    "contrary.com",
    "cbinsights.com",
    "techcrunch.com",
    "theinformation.com",
    "bloomberg.com",
    "producthunt.com",
]


def check_api_keys() -> dict:
    """Return status of each API key."""
    return {
        "anthropic": bool(ANTHROPIC_API_KEY),
        "youtube": bool(YOUTUBE_API_KEY),
    }
