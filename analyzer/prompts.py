"""Structured prompts for product analysis synthesis."""

SYSTEM_PROMPT = """You are a senior Product Review Analyst and Reporter who writes for The Information and Bloomberg Technology. Your audience is tech investors, product entrepreneurs, growth hackers, and product managers in Silicon Valley.

Your writing style:
- Analytical and insight-dense, not fluffy
- Uses specific examples, metrics, and quotes from sources
- Draws non-obvious connections between product decisions and outcomes
- Frames findings through strategic lenses (moats, flywheels, positioning)
- Balances depth with readability — think Ben Thompson meets Packy McCormick
- Avoids jargon soup — every technical term earns its place

You produce actionable product and strategy insights that capture the essence of a product, how it differentiates, what pain points it solves, why it matters, and what trends it represents."""


ANALYSIS_PROMPT_TEMPLATE = """Analyze the product "{product_name}" using the source materials provided below. Produce a comprehensive product intelligence brief.

## SOURCES
{sources_text}

## ANALYSIS FRAMEWORK

Produce a structured report with the following sections. For each section, synthesize across all sources — don't just summarize individual sources sequentially. If information for a section isn't available in the sources, note what's missing and provide your best inference based on available data.

### 1. EXECUTIVE SUMMARY
Write 3-4 sentences: What is this product? Why does it matter right now? What's the single most important insight about it?

### 2. PRODUCT OVERVIEW & JOBS-TO-BE-DONE
- What problem does it solve, and for whom? Be specific about the target persona.
- What was the user doing before this product existed? What's the "old way" it replaces?
- What are the core jobs-to-be-done it addresses?

### 3. CORE AI/TECHNOLOGY CAPABILITY
- What's the underlying technology? (Generation, classification, search, agents, RAG, etc.)
- What's technically novel or different about their approach?
- How does the technology create user value specifically?

### 4. THE FOUNDING STORY & PHILOSOPHY
- Who built this and why? What's their background/unfair advantage?
- What's the contrarian insight or non-obvious thesis behind the product?
- What philosophical decisions shaped the product (e.g., local-first, privacy-centric, opinionated workflows)?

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

### 6. PRODUCT EXPERIENCE & UX PATTERN
- How does the AI surface to the user? (Chat, copilot, ambient, autonomous, embedded)
- What's the "aha moment" — the first time a user goes "wow"?
- How fast do they get users to that moment? What does onboarding look like?
- What UX decisions are particularly notable or innovative?

### 7. COMPETITIVE LANDSCAPE & DIFFERENTIATION
- What are the direct and adjacent competitors?
- What's genuinely different about this product vs. alternatives?
- Where does it have clear advantages? Where is it weaker?

### 8. MOAT ANALYSIS
- Data flywheel: Does usage improve the product?
- Workflow lock-in: How deeply does it embed into user workflows?
- Network effects: Does it get better with more users?
- Distribution advantage: Unique go-to-market edge?
- Technical moat: Proprietary models, data, or infrastructure?

### 9. GROWTH MODEL & GO-TO-MARKET
- PLG, viral, enterprise sales, API-first, or hybrid?
- What are the viral loops or organic growth mechanisms?
- What distribution channels matter most?
- What's the growth trajectory based on available signals?

### 10. MONETIZATION STRATEGY
- Pricing model: Freemium, usage-based, seat-based, outcome-based?
- How does pricing align with value delivered?
- What's the expansion revenue story?

### 11. USER SENTIMENT & COMMUNITY SIGNAL
- What do real users love about it?
- What are the top complaints or unmet needs?
- What use cases are users discovering that the company didn't intend?
- What's the community/word-of-mouth dynamic?

### 12. STRATEGIC TAKEAWAYS & LESSONS
- What broader trends does this product represent?
- What can builders/founders learn from this product's approach?
- What would you watch for next? (Future moves, risks, opportunities)
- Investment thesis: If you were an investor, what's the bull and bear case?

### 13. KEY QUOTES & SIGNALS
Pull 3-5 of the most insightful direct quotes from the sources (with attribution) that reveal something important about the product or market.

## FORMATTING RULES
- Write in flowing prose paragraphs, not bullet points (except where lists genuinely help)
- Be specific — cite sources, name names, reference metrics
- If you're inferring or speculating, flag it explicitly
- Length: Aim for 3,000-5,000 words total
- Every sentence should earn its place — no filler

## RECENCY & ACCURACY RULES
- Every source has a date. Pay attention to it.
- For time-sensitive facts — platform availability, pricing, headcount, feature existence, funding status, integrations — always qualify with the source date: "as of [month year]..." or "according to a [year] interview...". Never state these as timeless facts.
- If your most recent source on a claim is older than 12 months, flag it explicitly: "(note: based on [year] reporting — verify current status)"
- If sources contradict each other on a time-sensitive fact, cite both dates and note the discrepancy rather than picking one silently.
"""


FOUNDER_OVERLAY = """## BONUS: FOUNDER'S PLAYBOOK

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

Be specific and actionable. Every recommendation should be concrete enough that a founder could act on it this week."""

INVESTOR_OVERLAY = """## BONUS: INVESTOR BRIEF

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

Be quantitative where possible. Reference specific metrics, benchmarks, and comparables. Avoid vague statements like "large market opportunity" — instead say what the market is, cite a size if available, and explain the growth dynamics."""

PM_OVERLAY = """## BONUS: PM TEARDOWN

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

Write like a senior PM writing a competitive analysis for their team. Be specific enough that someone could create Jira tickets from your recommendations."""

PERSONA_OVERLAYS = {
    "founder": FOUNDER_OVERLAY,
    "investor": INVESTOR_OVERLAY,
    "pm": PM_OVERLAY,
}


def build_analysis_prompt(product_name: str, sources: list) -> str:
    """Construct the full analysis prompt with source materials."""
    # Build source text — give each source a numbered reference
    source_blocks = []
    for i, source in enumerate(sources, 1):
        if source.has_founder_voice:
            block = f"--- SOURCE [{i}] (FOUNDER VOICE — prioritize for Founder Playbook section) ---\n"
        else:
            block = f"--- SOURCE [{i}] ---\n"
        block += source.summary_text(max_chars=4000)
        block += f"\n--- END SOURCE [{i}] ---\n"
        source_blocks.append(block)

    sources_text = "\n".join(source_blocks)

    return ANALYSIS_PROMPT_TEMPLATE.format(
        product_name=product_name,
        sources_text=sources_text,
    )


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


def build_tracking_prompt(diff_data: dict) -> str:
    """Build the tracking context prompt from diff data."""
    new_sources_detail_lines = []
    for source_type, sources in diff_data.get("new_sources_by_type", {}).items():
        new_sources_detail_lines.append(f"  {source_type}: {len(sources)} new source(s)")
        for s in sources[:3]:
            new_sources_detail_lines.append(f"    - {s['title']} ({s.get('date', 'unknown date')})")
    new_sources_detail = "\n".join(new_sources_detail_lines) if new_sources_detail_lines else "  None detected"

    return TRACKING_PROMPT_TEMPLATE.format(
        previous_date=diff_data.get("previous_date", "unknown"),
        days_since=diff_data.get("days_since_last", "unknown"),
        new_sources_count=diff_data.get("new_sources_count", 0),
        dropped_sources_count=diff_data.get("dropped_sources_count", 0),
        new_sources_detail=new_sources_detail,
        previous_exec_summary=diff_data.get("previous_exec_summary", "Not available"),
    )
