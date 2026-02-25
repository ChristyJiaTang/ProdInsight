# ProdInsight

**AI Product Intelligence Brief Generator**

ProdInsight generates comprehensive product analysis reports — the kind a senior analyst at The Information or Bloomberg Tech would write. Give it a product name, and it collects sources from across the web, YouTube podcasts, X/Twitter, and Reddit, then uses Claude to synthesize everything into a structured PDF brief.

Built for tech investors, product entrepreneurs, growth hackers, and PMs who want deep, actionable product intelligence without spending hours on manual research.

## What You Get

A professional PDF report covering:

- **Executive Summary** — What it is, why now, why it matters
- **Product Overview & JTBD** — Problem, persona, jobs-to-be-done
- **Core AI/Tech Capability** — What's technically novel
- **Founding Story & Philosophy** — The contrarian insight behind the product
- **Founder Playbook** — Mental models and decision frameworks extracted from interviews and podcasts
- **Product Experience & UX** — How AI surfaces, the "aha moment"
- **Competitive Landscape** — Differentiation and positioning
- **Moat Analysis** — Data flywheel, lock-in, network effects
- **Growth & GTM** — PLG, viral loops, distribution strategy
- **Monetization** — Pricing model and expansion revenue
- **User Sentiment** — Real user love, complaints, and surprises
- **Strategic Takeaways** — Trends, lessons for builders, investment thesis
- **Key Quotes** — Most insightful signals from sources
- **What Changed** *(with `--track`)* — New developments, positioning shifts, sentiment trajectory since last run
- **Persona Bonus** *(with `--persona`)* — Founder's Playbook, Investor Brief, or PM Teardown

## Quick Start

### 1. Clone and install

```bash
git clone https://github.com/yourusername/prodinsight.git
cd prodinsight
pip install -r requirements.txt
```

### 2. Configure API keys

```bash
cp .env.example .env
```

Edit `.env` and add your keys:

```
ANTHROPIC_API_KEY=sk-ant-...       # Required
YOUTUBE_API_KEY=AIza...             # Optional — enables podcast/interview discovery
TWITTER_BEARER_TOKEN=AAAA...       # Optional — enables X/Twitter signal
```

**Only the Anthropic key is required.** The tool gracefully skips any collector whose API key isn't set.

### 3. Run it

```bash
python main.py "Granola"
```

That's it. The PDF lands in the `reports/` folder.

## Usage

```bash
# Basic usage
python main.py "Cursor"

# Skip cache and re-fetch everything
python main.py "Perplexity" --no-cache

# Only collect sources (no analysis or PDF)
python main.py "Notion AI" --sources-only

# Custom output filename
python main.py "Linear" --output linear_deep_dive.pdf

# Limit sources used for analysis
python main.py "Figma" --max-sources 20

# Add context to disambiguate the product name
python main.py "Granola" --context "AI meeting notes app"

# Only use sources from the last 12 months
python main.py "Granola" --since 12
```

## Persona Mode

Tailor the report for a specific audience with `--persona`. The same source data gets analyzed through a different lens, with a dedicated bonus section appended to the report.

```bash
python main.py "Granola" --persona founder    # Founder's Playbook — what to steal, gap map, competing wedge
python main.py "Granola" --persona investor   # Investor Brief — bull/bear case, diligence questions, comps
python main.py "Granola" --persona pm         # PM Teardown — UX patterns, growth loops, metrics framework
```

Omitting `--persona` produces the standard general-purpose report (backward compatible).

## Historical Tracking

Run ProdInsight on the same product over time. Every run automatically saves a snapshot. Use `--track` to compare against the previous run and get a **"What Changed"** section in your report covering new developments, positioning shifts, sentiment trajectory, and competitive dynamics.

```bash
# First run — saves a baseline snapshot automatically
python main.py "Granola"

# Later run — compares against baseline, adds "What Changed" section
python main.py "Granola" --track

# See all saved snapshots for a product
python main.py "Granola" --history

# Compare against a specific past date
python main.py "Granola" --track --compare-to 2025-01-15
```

Snapshots are stored in `tracking/snapshots/` (excluded from git). This turns ProdInsight from a one-time research tool into a continuous monitoring system.

## How It Works

```
Query ("Granola")
       │
       ▼
┌─────────────────────────┐
│   Parallel Collectors    │
│                         │
│  🌐 Claude Web Search  │  → blogs, teardowns, news, Product Hunt
│  🎬 YouTube API        │  → Lenny's, 20VC, a16z podcasts + transcripts
│  🐦 X/Twitter API      │  → founder threads, PM takes, user reactions
│  💬 Reddit             │  → real user sentiment, complaints
└──────────┬──────────────┘
           │
           ▼
┌─────────────────────────┐
│   Claude Synthesizer     │  → Structured analysis across 12 dimensions
└──────────┬──────────────┘
           │
           ▼
┌─────────────────────────┐
│   PDF Generator          │  → Professional report with cover page,
│   (ReportLab)           │     source appendix, clean typography
└─────────────────────────┘
```

## Source Priority

The tool automatically targets high-signal sources:

| Source Type | What It Finds |
|---|---|
| **Podcasts** | Lenny's Podcast, 20VC, Latent Space, a16z, Y Combinator |
| **Investor Analysis** | a16z, Sequoia, Sacra, Contrary Research, CB Insights |
| **Tech Press** | TechCrunch, The Information, Bloomberg, Product Hunt |
| **Community** | Reddit discussions, X/Twitter threads |
| **Company Sources** | Blogs, changelogs, documentation |

YouTube results from priority channels get a 5x relevance boost. Transcripts are extracted automatically when available.

## Project Structure

```
prodinsight/
├── main.py                  # CLI entry point
├── config.py                # API keys, settings, tuning
├── collectors/
│   ├── base.py              # Base collector + caching + Source dataclass
│   ├── web_search.py        # Claude web search
│   ├── youtube.py           # YouTube Data API + transcript extraction
│   ├── twitter.py           # X API v2 search
│   └── reddit.py            # Reddit public API
├── analyzer/
│   ├── prompts.py           # Structured analysis prompts
│   └── synthesizer.py       # Claude API integration
├── output/
│   └── pdf_generator.py     # ReportLab PDF generation
├── cache/                   # Auto-created, cached results
├── reports/                 # Auto-created, generated PDFs
├── .env.example
├── requirements.txt
└── README.md
```

## Configuration

All settings are in `config.py`:

- `CLAUDE_MODEL` — Which Claude model to use (default: `claude-sonnet-4-20250514`)
- `MAX_YOUTUBE_RESULTS` — Max YouTube videos to collect (default: 10)
- `MAX_TWITTER_RESULTS` — Max tweets to collect (default: 30)
- `MAX_WEB_RESULTS` — Max web results to collect (default: 15)
- `PRIORITY_YOUTUBE_CHANNELS` — Channels that get boosted relevance
- `PRIORITY_DOMAINS` — Domains targeted in web search

## Cost

Each report uses the Claude API for synthesis. Estimated cost per report:

- **Sonnet**: ~$0.30–$1.00 depending on source volume
- **Opus**: ~$2.00–$5.00 for deeper analysis

YouTube and Reddit searches are free. Claude web search is billed as part of your Anthropic API usage. YouTube Data API has a daily quota (10,000 units). X API costs depend on your plan tier.

## Caching

Results are cached automatically in the `cache/` folder (24-hour TTL). Use `--no-cache` to force a fresh fetch. This saves API costs and speeds up iterative runs.

## Adding New Collectors

Create a new file in `collectors/` that extends `BaseCollector`:

```python
from collectors.base import BaseCollector, Source

class MyCollector(BaseCollector):
    source_type = "my_source"

    def collect(self, product_name: str) -> list[Source]:
        # Your collection logic here
        return [Source(title=..., content=..., url=..., source_type=self.source_type)]
```

Then add it to `collectors/__init__.py` and `main.py`.

## License

MIT
