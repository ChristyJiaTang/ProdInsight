# ProdInsight — Feature Specs

These are specs for 3 new features. Each spec is self-contained and can be built independently. Put this file in the root of the `prodinsight/` directory and reference it when working with Claude Code.

---

## FEATURE 1: Persona Flag (`--persona`)

### What it does
Tailors the analysis output to one of three audiences. The same source data gets analyzed through a different lens depending on who's reading it.

### CLI Interface
```bash
python main.py "Granola" --persona founder
python main.py "Granola" --persona investor
python main.py "Granola" --persona pm
```

If no `--persona` flag is passed, default to the current general-purpose analysis (backward compatible).

### Implementation Plan

**1. Add argument to `main.py`**
```python
parser.add_argument(
    "--persona",
    choices=["founder", "investor", "pm"],
    default=None,
    help="Tailor analysis for a specific audience: founder, investor, or pm"
)
```

Pass `args.persona` through to `synthesizer.analyze()` and into the prompt builder.

**2. Add persona-specific prompt overlays in `analyzer/prompts.py`**

The base analysis prompt stays the same (it generates the core 12-section report). But when a persona is set, append an additional prompt section that asks Claude to generate a BONUS section at the end of the report, tailored to that persona.

Here are the three persona overlays:

#### Founder Persona Overlay
```
## BONUS: FOUNDER'S PLAYBOOK

You are now writing specifically for a startup founder or aspiring entrepreneur who is studying this product to learn from it. Add a dedicated section at the end of the report called "FOUNDER'S PLAYBOOK" with these subsections:

### What to Steal
- What specific product decisions, UX patterns, or growth tactics from this product could a founder adapt for their own startup? Be concrete — don't say "focus on UX", say "their approach of [specific thing] could be applied to [type of product] by [specific adaptation]."

### The Gap Map
- What unmet needs, underserved segments, or unsolved problems does this product reveal but NOT address? Where is the whitespace a new entrant could exploit?
- Are there adjacent markets or personas that this product's approach could serve but currently doesn't?

### Contrarian Lessons
- What did this team do that goes against conventional startup wisdom, and why did it work?
- What assumptions does this product challenge about its market?

### If You Were Competing
- If you were starting a company today to compete with this product, what would your wedge be?
- What would you do differently? What would you copy exactly?

### Build vs. Wait Decision
- Is there still a window of opportunity to enter this space, or has the market consolidated?
- What signals would indicate the window is closing?

Be specific and actionable. Every recommendation should be concrete enough that a founder could act on it this week.
```

#### Investor Persona Overlay
```
## BONUS: INVESTOR BRIEF

You are now writing specifically for a tech-focused venture capital investor evaluating this company or its market. Add a dedicated section at the end of the report called "INVESTOR BRIEF" with these subsections:

### Investment Thesis (Bull Case)
- What is the strongest case for this company becoming a large, enduring business?
- What would need to be true for a 10x+ outcome?
- What are the leading indicators that the bull case is playing out?

### Risk Factors (Bear Case)
- What are the top 3-5 risks? Categorize each as: execution risk, market risk, competitive risk, technical risk, or regulatory risk.
- For each risk, how likely is it and how catastrophic if it materializes?
- What would you see first if the bear case is playing out?

### Comparable Analysis
- What are the closest public or private company comparables?
- What valuation frameworks apply? (Revenue multiples, user-based, engagement-based)
- Based on available signals, where might this company sit in its growth trajectory? (Pre-PMF, scaling, mature)

### Key Metrics to Diligence
- What specific metrics would you ask the founders for in a pitch meeting?
- What benchmarks should those metrics hit to indicate a strong business? (e.g., "D7 retention above 40% for a productivity tool is strong")
- What metrics are conspicuously absent from public sources and why that matters?

### Due Diligence Questions
- Generate 10 sharp, specific questions an investor should ask the founders.
- These should NOT be generic ("what's your TAM?") but rather questions that the analysis raises but cannot answer.
- Format: the question, followed by a one-sentence explanation of why this question matters.
- Examples of good questions: "Your moat depends on local audio processing — what's your response if Apple ships native meeting AI in macOS 16?" or "You've grown through word-of-mouth so far — what's the plan when you need to layer on paid acquisition?"

### Market Timing
- Why is this company possible/successful NOW and not 3 years ago?
- Is the timing window still open for new entrants or follow-on investments?

Be quantitative where possible. Reference specific metrics, benchmarks, and comparables. Avoid vague statements like "large market opportunity" — instead say what the market is, cite a size if available, and explain the growth dynamics.
```

#### PM (Product Manager) Persona Overlay
```
## BONUS: PM TEARDOWN

You are now writing specifically for a product manager who wants to learn from this product's design, strategy, and execution. Add a dedicated section at the end of the report called "PM TEARDOWN" with these subsections:

### UX Patterns Worth Studying
- What specific UX decisions make this product effective? Go deeper than "clean UI" — describe the interaction patterns, information architecture choices, and onboarding flows that are notable.
- How does the product handle the cold start problem (first-time user with no data)?
- What's the notification/engagement strategy? How do they bring users back?

### Prioritization Signals
- Based on their changelog, blog posts, and feature announcements, what does their prioritization reveal about their strategy?
- What did they choose NOT to build (and what does that tell you)?
- How have their priorities shifted over time? What inflection points can you identify?

### Growth Loops Breakdown
- Map out every growth loop you can identify (viral, content, paid, SEO, integration-driven, etc.)
- For each loop: what's the trigger, what's the action, what's the reward, what's the re-engagement mechanism?
- Which loop appears to be the primary growth driver?

### Feature Adoption Insights
- Which features appear to drive the most user love (based on community signal)?
- Which features are most complained about?
- What features are users requesting that don't exist yet? (This reveals unmet JTBD)

### Lessons for Your Product
- What 3 specific tactics or patterns from this product could you propose to your team on Monday?
- What mistakes has this product made that you should avoid?
- What experiments does this product's success suggest you should run?

### Metrics Framework
- What metrics does this product likely track as their north star and L1/L2 metrics?
- How would you instrument this product to measure success?
- What leading indicators predict long-term retention for this type of product?

Write like a senior PM writing a competitive analysis for their team. Be specific enough that someone could create Jira tickets from your recommendations.
```

**3. Modify `analyzer/synthesizer.py`**

Update `synthesizer.analyze()` to accept a `persona` parameter:

```python
def analyze(self, product_name: str, sources: list, persona: str = None) -> str:
```

In the method body, build the prompt normally, then append the persona overlay if set:

```python
from analyzer.prompts import SYSTEM_PROMPT, build_analysis_prompt, PERSONA_OVERLAYS

user_prompt = build_analysis_prompt(product_name, sources)
if persona and persona in PERSONA_OVERLAYS:
    user_prompt += "\n\n" + PERSONA_OVERLAYS[persona]
```

**4. Update `analyzer/prompts.py`**

Add a `PERSONA_OVERLAYS` dict:

```python
PERSONA_OVERLAYS = {
    "founder": FOUNDER_OVERLAY,
    "investor": INVESTOR_OVERLAY,
    "pm": PM_OVERLAY,
}
```

**5. Update PDF generator**

No changes needed — the persona bonus section will flow through the existing markdown-to-PDF converter since it uses the same heading/paragraph formatting.

**6. Update README**

Add `--persona` to the usage examples.

### Files to modify
- `main.py` — add CLI arg and pass through
- `analyzer/prompts.py` — add 3 persona overlay strings + PERSONA_OVERLAYS dict
- `analyzer/synthesizer.py` — accept persona param, append overlay to prompt

### Testing
```bash
# Test each persona
python main.py "Cursor" --persona founder
python main.py "Cursor" --persona investor
python main.py "Cursor" --persona pm
# Test backward compatibility (no persona = original behavior)
python main.py "Cursor"
```

---

## FEATURE 2: Founder Playbook Extraction

### What it does
Adds a dedicated "Founder Playbook" section to EVERY report (not just the founder persona) that extracts the founder's mental models, decision frameworks, and philosophies from interview transcripts and tweets. This is different from the persona overlay — it's a core analytical dimension that appears in all reports.

The insight: entrepreneurs don't just want to know WHAT a founder built, they want to know HOW they think. Extracting transferable mental models from interviews is something almost nobody does systematically.

### Implementation Plan

**1. Add new section to the base analysis prompt in `analyzer/prompts.py`**

Insert this as a new section (between current sections 4 and 5, so it becomes the new section 5, and renumber subsequent sections):

```
### 5. FOUNDER PLAYBOOK — MENTAL MODELS & DECISION FRAMEWORKS

This section extracts the founder's thinking patterns and decision frameworks — not what they built, but HOW they reason about building. Source this primarily from interview transcripts, podcast appearances, and Twitter/X threads.

For each mental model or framework you identify, format it as:

**[Name/Label for the Mental Model]**
What it is: One sentence describing the framework.
How they apply it: Specific example from the sources of this framework in action.
Transferability: How could a founder in a DIFFERENT space apply this same thinking?

Look for:
- Explicit frameworks the founder mentions (e.g., "we use the 'would you notice if it disappeared' test")
- Implicit decision patterns (e.g., they consistently chose simplicity over features — what principle drives that?)
- Contrarian stances (e.g., "we deliberately don't do X even though everyone else does")
- Prioritization heuristics (e.g., how they decide what to build next)
- Hiring/culture philosophies that shape the product
- Market timing beliefs (why NOW is the right time)
- Distribution/growth mental models (e.g., "we treat our free tier as a top-of-funnel content strategy, not a limited product")

Aim for 3-6 distinct mental models. Quality over quantity — only include frameworks that are genuinely insightful and transferable. If the sources don't contain enough interview/founder content to extract meaningful frameworks, note that explicitly and provide what you can infer from product decisions.
```

**2. Enhance source collection to prioritize founder voice**

In `collectors/youtube.py`, add additional search queries specifically targeting founder interviews:

```python
# Add to the queries list in collect()
f'"{product_name}" CEO interview',
f'"{product_name}" founder story how we built',
f'"{product_name}" lessons learned building',
```

In `collectors/twitter.py`, add queries targeting the founder specifically:

```python
# Add to queries list
f'from:{product_name} founder lessons',  # This won't work perfectly but signals intent
f'"{product_name}" founder thread',
f'"{product_name}" CEO lessons building',
```

In `collectors/web_search.py`, add:

```python
f'"{product_name}" founder interview lessons',
f'"{product_name}" CEO philosophy approach',
```

**3. Tag sources that contain founder voice**

In `collectors/base.py`, add a `contains_founder_voice` field to the Source metadata:

The synthesizer can then prioritize these sources when generating the playbook section. Add a helper method to Source:

```python
@property
def has_founder_voice(self) -> bool:
    """Heuristic: does this source likely contain direct founder input?"""
    indicators = ["interview", "podcast", "CEO", "founder", "co-founder", "I built", "we built", "our approach", "my philosophy"]
    text = f"{self.title} {self.content[:500]}".lower()
    return any(ind.lower() in text for ind in indicators)
```

**4. In the synthesizer, tell Claude which sources have founder voice**

When building the source text in `build_analysis_prompt()`, annotate sources:

```python
if source.has_founder_voice:
    block = f"--- SOURCE [{i}] (FOUNDER VOICE — prioritize for Founder Playbook section) ---\n"
```

### Files to modify
- `analyzer/prompts.py` — add new section 5 to base prompt, renumber subsequent sections
- `collectors/youtube.py` — add founder-targeted queries
- `collectors/twitter.py` — add founder-targeted queries
- `collectors/web_search.py` — add founder-targeted queries
- `collectors/base.py` — add `has_founder_voice` property to Source
- `analyzer/prompts.py` (in `build_analysis_prompt`) — annotate founder-voice sources

### Testing
```bash
# Run on a product with lots of founder interviews available
python main.py "Cursor" --no-cache
# Check the "Founder Playbook" section in the output
# Then try a product with less founder content to verify graceful degradation
python main.py "Notion AI" --no-cache
```

---

## FEATURE 3: Historical Tracking & Change Detection

### What it does
Run ProdInsight on the same product over time. The tool detects what has changed since the last report — new sources, positioning shifts, sentiment changes, feature launches, strategy pivots — and produces a "Changes & Signals" section highlighting what's new.

This transforms ProdInsight from a one-time research tool into a continuous monitoring system.

### Data Model

Each report run gets saved as a "snapshot" that can be compared against future runs.

Create a new file `tracking/tracker.py`:

```
prodinsight/
├── tracking/
│   ├── __init__.py
│   ├── tracker.py        # Snapshot management
│   ├── differ.py         # Change detection logic
│   └── snapshots/        # Auto-created, stores historical data
│       └── granola/
│           ├── 2025-01-15.json
│           ├── 2025-02-15.json
│           └── latest.json  (symlink to most recent)
```

### Snapshot Schema

Each snapshot (`tracking/snapshots/{product_name}/{date}.json`):

```json
{
  "product_name": "Granola",
  "date": "2025-02-15",
  "run_id": "uuid",
  "sources": [
    {
      "url": "https://...",
      "title": "...",
      "source_type": "youtube",
      "date": "2025-01-20",
      "content_hash": "md5_of_content"
    }
  ],
  "analysis_summary": {
    "executive_summary": "extracted text of exec summary section",
    "competitors_mentioned": ["Otter.ai", "Fireflies", "Zoom AI"],
    "growth_model": "PLG",
    "monetization": "Freemium, seat-based",
    "sentiment_score": 0.82,
    "key_themes": ["ambient AI", "privacy-first", "meeting intelligence"],
    "moat_assessment": "moderate-strong"
  },
  "source_urls": ["list of all URLs found"],
  "analysis_hash": "md5_of_full_analysis_text",
  "persona": null
}
```

### CLI Interface

```bash
# Normal run — auto-saves snapshot
python main.py "Granola"

# Compare against last snapshot
python main.py "Granola" --track
# This runs normally, then appends a "What Changed" section to the report

# View history of snapshots for a product
python main.py "Granola" --history

# Force compare against a specific past date
python main.py "Granola" --track --compare-to 2025-01-15
```

### Implementation Plan

**1. Create `tracking/tracker.py` — Snapshot Manager**

```python
class SnapshotManager:
    """Manages historical snapshots of product analyses."""

    def __init__(self, product_name: str):
        self.product_name = product_name
        safe_name = re.sub(r"[^\w\-]", "_", product_name.lower())
        self.snapshot_dir = PROJECT_ROOT / "tracking" / "snapshots" / safe_name
        self.snapshot_dir.mkdir(parents=True, exist_ok=True)

    def save_snapshot(self, sources: list, analysis: str, persona: str = None) -> Path:
        """Save current run as a dated snapshot."""
        # Extract structured summary from analysis text using regex/parsing
        # (not Claude — this should be fast and free)
        date_str = datetime.now().strftime("%Y-%m-%d")
        snapshot = {
            "product_name": self.product_name,
            "date": date_str,
            "run_id": str(uuid4()),
            "sources": [
                {
                    "url": s.url,
                    "title": s.title,
                    "source_type": s.source_type,
                    "date": s.date,
                    "content_hash": hashlib.md5(s.content.encode()).hexdigest(),
                }
                for s in sources
            ],
            "analysis_summary": self._extract_summary(analysis),
            "source_urls": [s.url for s in sources],
            "analysis_hash": hashlib.md5(analysis.encode()).hexdigest(),
            "persona": persona,
        }
        path = self.snapshot_dir / f"{date_str}.json"
        path.write_text(json.dumps(snapshot, indent=2))
        # Update latest symlink
        latest = self.snapshot_dir / "latest.json"
        if latest.exists():
            latest.unlink()
        latest.symlink_to(path.name)
        return path

    def get_latest_snapshot(self) -> dict | None:
        """Load the most recent snapshot."""
        latest = self.snapshot_dir / "latest.json"
        if latest.exists():
            return json.loads(latest.read_text())
        return None

    def get_snapshot(self, date_str: str) -> dict | None:
        """Load a specific dated snapshot."""
        path = self.snapshot_dir / f"{date_str}.json"
        if path.exists():
            return json.loads(path.read_text())
        return None

    def list_snapshots(self) -> list[str]:
        """List all available snapshot dates."""
        return sorted([
            p.stem for p in self.snapshot_dir.glob("*.json")
            if p.stem != "latest"
        ])

    def _extract_summary(self, analysis: str) -> dict:
        """Extract structured summary from analysis text using regex.
        This is a heuristic parser — not perfect, but fast and free."""
        summary = {}

        # Extract executive summary (first section content)
        exec_match = re.search(
            r"(?:EXECUTIVE SUMMARY|1\..*?SUMMARY)(.*?)(?=\n##|\n\d+\.)",
            analysis, re.DOTALL | re.IGNORECASE
        )
        if exec_match:
            summary["executive_summary"] = exec_match.group(1).strip()[:500]

        # Extract mentioned competitors
        comp_section = re.search(
            r"(?:COMPETITIVE|LANDSCAPE|DIFFERENTIATION)(.*?)(?=\n##|\n\d+\.)",
            analysis, re.DOTALL | re.IGNORECASE
        )
        if comp_section:
            # Simple heuristic: find capitalized product-like names
            summary["competitors_section"] = comp_section.group(1).strip()[:500]

        # Extract key themes (look for repeated important terms)
        summary["analysis_hash"] = hashlib.md5(analysis.encode()).hexdigest()
        summary["analysis_length"] = len(analysis)

        return summary
```

**2. Create `tracking/differ.py` — Change Detection**

```python
class SnapshotDiffer:
    """Compares two snapshots to detect meaningful changes."""

    def diff(self, old: dict, new_sources: list, new_analysis: str) -> dict:
        """Compare old snapshot against new data.

        Returns a structured diff dict.
        """
        old_urls = set(old.get("source_urls", []))
        new_urls = set(s.url for s in new_sources)

        # New sources that didn't exist in previous run
        new_source_urls = new_urls - old_urls
        dropped_source_urls = old_urls - new_urls

        # Source type breakdown of new sources
        new_sources_by_type = {}
        for s in new_sources:
            if s.url in new_source_urls:
                stype = s.source_type
                if stype not in new_sources_by_type:
                    new_sources_by_type[stype] = []
                new_sources_by_type[stype].append({
                    "title": s.title,
                    "url": s.url,
                    "date": s.date,
                })

        # Analysis changed?
        old_hash = old.get("analysis_hash", "")
        new_hash = hashlib.md5(new_analysis.encode()).hexdigest()

        return {
            "previous_date": old.get("date", "unknown"),
            "new_sources_count": len(new_source_urls),
            "dropped_sources_count": len(dropped_source_urls),
            "new_sources_by_type": new_sources_by_type,
            "analysis_changed": old_hash != new_hash,
            "days_since_last": self._days_between(old.get("date"), datetime.now().strftime("%Y-%m-%d")),
        }

    def _days_between(self, date1: str, date2: str) -> int:
        try:
            d1 = datetime.strptime(date1, "%Y-%m-%d")
            d2 = datetime.strptime(date2, "%Y-%m-%d")
            return (d2 - d1).days
        except:
            return -1
```

**3. Create a change detection prompt addition in `analyzer/prompts.py`**

When `--track` is used and a previous snapshot exists, append this to the analysis prompt:

```python
TRACKING_PROMPT_TEMPLATE = """

## ADDITIONAL CONTEXT: CHANGES SINCE LAST ANALYSIS

This product was previously analyzed on {previous_date} ({days_since} days ago).

Since then, the following changes in available sources have been detected:
- {new_sources_count} new sources found that weren't available before
- {dropped_sources_count} previously available sources no longer appearing

New sources by type:
{new_sources_detail}

Previous executive summary:
{previous_exec_summary}

## ADDITIONAL SECTION TO GENERATE: WHAT CHANGED

Based on the differences between the current sources and the previous analysis, add a section called "WHAT CHANGED — SIGNALS & SHIFTS" at the end of the report (before the Source Appendix) that covers:

### New Developments
What has happened since {previous_date}? New features launched, funding rounds, partnerships, pivots, leadership changes, press coverage.

### Positioning Shifts
Has the company's messaging, target market, or competitive positioning changed? Look for signals in blog posts, changelog entries, and founder statements.

### Sentiment Trajectory
Is user sentiment trending more positive or negative compared to what the previous analysis captured? What's driving the shift?

### Competitive Dynamics
Have new competitors emerged? Has the competitive landscape shifted? Has anyone exited the space?

### Strategic Signals
What should someone monitoring this product pay attention to next? What are the leading indicators that something important is about to happen?

Be specific and cite sources. If you can't detect meaningful changes, say so honestly — "no significant shifts detected" is a valid and useful finding.
"""
```

**4. Modify `main.py`**

Add CLI arguments:
```python
parser.add_argument("--track", action="store_true",
    help="Compare against previous analysis and highlight changes")
parser.add_argument("--compare-to", type=str,
    help="Compare against a specific past date (YYYY-MM-DD)")
parser.add_argument("--history", action="store_true",
    help="Show available snapshots for this product")
```

In the main flow, after collecting sources and before analysis:
```python
from tracking.tracker import SnapshotManager
from tracking.differ import SnapshotDiffer

tracker = SnapshotManager(args.product)

# Handle --history flag
if args.history:
    snapshots = tracker.list_snapshots()
    if snapshots:
        print(f"  Available snapshots for '{args.product}':")
        for date in snapshots:
            print(f"    - {date}")
    else:
        print(f"  No previous snapshots for '{args.product}'")
    return

# Handle --track flag
diff_data = None
if args.track:
    if args.compare_to:
        old_snapshot = tracker.get_snapshot(args.compare_to)
    else:
        old_snapshot = tracker.get_latest_snapshot()

    if old_snapshot:
        differ = SnapshotDiffer()
        diff_data = differ.diff(old_snapshot, sources, "")  # analysis not done yet
        print(f"  Comparing against snapshot from {old_snapshot['date']}")
        print(f"  New sources found: {diff_data['new_sources_count']}")
    else:
        print(f"  No previous snapshot found — will save this run as baseline")
```

Then pass `diff_data` to the synthesizer so it can append the tracking prompt.

After the report is generated, always save a snapshot:
```python
tracker.save_snapshot(sources, analysis, persona=args.persona)
print(f"  Snapshot saved for future comparison")
```

**5. Update `analyzer/synthesizer.py`**

```python
def analyze(self, product_name: str, sources: list, persona: str = None, diff_data: dict = None) -> str:
    user_prompt = build_analysis_prompt(product_name, sources)
    if persona and persona in PERSONA_OVERLAYS:
        user_prompt += "\n\n" + PERSONA_OVERLAYS[persona]
    if diff_data:
        user_prompt += "\n\n" + build_tracking_prompt(diff_data)
    # ... rest of the method
```

### Files to create
- `tracking/__init__.py`
- `tracking/tracker.py` — SnapshotManager class
- `tracking/differ.py` — SnapshotDiffer class

### Files to modify
- `main.py` — add --track, --compare-to, --history flags; integrate tracker
- `analyzer/prompts.py` — add TRACKING_PROMPT_TEMPLATE and builder function
- `analyzer/synthesizer.py` — accept diff_data, append tracking prompt
- `config.py` — add TRACKING_DIR path
- `.gitignore` — add `tracking/snapshots/`
- `README.md` — document tracking feature

### Testing

```bash
# First run — creates baseline snapshot
python main.py "Granola"

# Check snapshot was saved
python main.py "Granola" --history
# Should output: "2025-02-24"

# Run again with tracking (ideally after some time, but works immediately for testing)
python main.py "Granola" --track --no-cache
# Report should include "What Changed" section (will note "no significant changes" since it just ran)

# Simulate time passing by manually editing the snapshot date in the JSON, then re-run
python main.py "Granola" --track

# Compare against specific date
python main.py "Granola" --track --compare-to 2025-02-24
```

---

## Integration Notes

### Build Order
These features are independent but build nicely on each other:

1. **Persona flag** — Smallest change, self-contained in prompts. Build first. ~30 min.
2. **Founder Playbook** — Slightly larger, touches collectors + prompts. Build second. ~45 min.
3. **Historical Tracking** — Largest, new module + CLI changes. Build third. ~1-2 hours.

### When working with Claude Code
For each feature, tell Claude Code:
```
Read FEATURE_SPECS.md in the project root. Implement Feature [1/2/3].
Follow the implementation plan exactly. Test with the testing commands listed.
```

### Compatibility
All three features are backward-compatible. Running `python main.py "Granola"` with no flags produces the same output as before (plus the Founder Playbook section, which is now part of the base report, plus auto-saving a snapshot).
