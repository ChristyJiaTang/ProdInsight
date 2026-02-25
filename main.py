#!/usr/bin/env python3
"""
ProdInsight - AI Product Intelligence Brief Generator

Usage:
    python main.py "Granola"
    python main.py "Cursor" --no-cache
    python main.py "Perplexity" --sources-only
"""

import argparse
import sys
import time
import json
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed

from config import check_api_keys, CACHE_DIR, OUTPUT_DIR
from collectors import WebSearchCollector, YouTubeCollector, TwitterCollector, RedditCollector
from analyzer.synthesizer import Synthesizer
from output.pdf_generator import generate_pdf
from tracking.tracker import SnapshotManager
from tracking.differ import SnapshotDiffer


def print_banner():
    print()
    print("=" * 60)
    print("  ProdInsight - AI Product Intelligence Brief Generator")
    print("=" * 60)
    print()


def print_api_status():
    """Print which API keys are configured."""
    keys = check_api_keys()
    print("  API Status:")
    for name, available in keys.items():
        status = "+ configured" if available else "- not set (will skip)"
        symbol = "+" if available else "-"
        print(f"    {symbol} {name}: {'configured' if available else 'not set - will skip'}")
    print()

    if not keys["anthropic"]:
        print("  ERROR: Anthropic API key is required for analysis AND web search.")
        print("  Set ANTHROPIC_API_KEY in your .env file.")
        sys.exit(1)


def filter_sources_by_age(sources: list, months: int) -> tuple[list, int]:
    """Drop sources older than `months` months. Sources with no date are kept."""
    from datetime import datetime, timedelta
    cutoff = datetime.now() - timedelta(days=months * 30)
    kept, dropped = [], 0
    for s in sources:
        if s.date:
            try:
                source_date = datetime.strptime(s.date[:10], "%Y-%m-%d")
                if source_date >= cutoff:
                    kept.append(s)
                else:
                    dropped += 1
            except ValueError:
                kept.append(s)  # unparseable date — keep it
        else:
            kept.append(s)  # no date — keep it
    return kept, dropped


def collect_sources(product_name: str, use_cache: bool = True, context: str = "") -> list:
    """Run all collectors in parallel and merge results."""
    print(f"  Collecting sources for: {product_name}")
    if context:
        print(f"  Context: {context}")
    print(f"  {'Using cache if available' if use_cache else 'Bypassing cache'}")
    print()

    collectors = [
        WebSearchCollector(),
        YouTubeCollector(),
        TwitterCollector(),
        RedditCollector(),
    ]
    for c in collectors:
        c.search_context = context

    all_sources = []

    # Run collectors in parallel
    with ThreadPoolExecutor(max_workers=4) as executor:
        future_to_collector = {}
        for collector in collectors:
            # Skip disabled collectors
            if hasattr(collector, "enabled") and not collector.enabled:
                continue

            if not use_cache:
                # Clear cache for this query
                import hashlib
                cache_key = hashlib.md5(
                    f"{collector.source_type}:{product_name}".encode()
                ).hexdigest()
                cache_file = collector.cache_dir / f"{cache_key}.json"
                if cache_file.exists():
                    cache_file.unlink()

            future = executor.submit(collector.collect, product_name)
            future_to_collector[future] = collector

        for future in as_completed(future_to_collector, timeout=180):
            collector = future_to_collector[future]
            try:
                sources = future.result()
                all_sources.extend(sources)
                print(f"  [{collector.source_type.upper()}] Done - {len(sources)} sources")
            except Exception as e:
                print(f"  [ERROR] {collector.source_type} collector failed: {e}")

    print(f"\n  Total sources collected: {len(all_sources)}")

    # Sort by relevance score (where available)
    all_sources.sort(
        key=lambda s: s.relevance_score or 0,
        reverse=True,
    )

    return all_sources


def save_sources_json(product_name: str, sources: list):
    """Save raw collected sources to JSON for inspection."""
    import re
    safe_name = re.sub(r"[^\w\-]", "_", product_name.lower())
    path = CACHE_DIR / f"{safe_name}_all_sources.json"
    data = [s.to_dict() for s in sources]
    path.write_text(json.dumps(data, indent=2, default=str))
    print(f"  Raw sources saved to: {path}")


def main():
    parser = argparse.ArgumentParser(
        description="Generate an AI product intelligence brief",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=textwrap.dedent("""
            Examples:
              python main.py "Granola"
              python main.py "Cursor" --no-cache
              python main.py "Perplexity" --sources-only
              python main.py "Notion AI" --output custom_report.pdf
        """),
    )
    parser.add_argument("product", help="Product name to analyze (e.g., 'Granola')")
    parser.add_argument("--no-cache", action="store_true", help="Bypass cache and re-fetch all sources")
    parser.add_argument("--sources-only", action="store_true", help="Only collect sources, skip analysis and PDF")
    parser.add_argument("--output", "-o", type=str, help="Custom output PDF filename")
    parser.add_argument("--max-sources", type=int, default=40, help="Maximum total sources to use for analysis (default: 40)")
    parser.add_argument("--persona", choices=["founder", "investor", "pm"], default=None, help="Tailor analysis for a specific audience: founder, investor, or pm")
    parser.add_argument("--context", type=str, default="", help="Extra context appended to search queries to disambiguate the product (e.g. 'AI meeting notes app')")
    parser.add_argument("--since", type=int, default=None, metavar="MONTHS",
        help="Only use sources from the last N months, e.g. --since 12 (sources with no date are always kept)")
    parser.add_argument("--track", action="store_true", help="Compare against previous analysis and highlight what changed")
    parser.add_argument("--compare-to", type=str, dest="compare_to", help="Compare against a specific past date (YYYY-MM-DD)")
    parser.add_argument("--history", action="store_true", help="Show available snapshots for this product and exit")

    args = parser.parse_args()

    print_banner()
    print_api_status()

    start_time = time.time()

    # --- Step 1: Collect ---
    print("-" * 50)
    print("  STEP 1: Collecting sources")
    print("-" * 50)
    sources = collect_sources(args.product, use_cache=not args.no_cache, context=args.context)
    print()
    print(f"  >> STEP 1 DONE: {len(sources)} sources collected in {time.time() - start_time:.1f}s")

    if not sources:
        print("\n  No sources found. Try a different product name.")
        sys.exit(1)

    # --- Date filter ---
    if args.since:
        sources, dropped = filter_sources_by_age(sources, args.since)
        print(f"\n  Date filter (--since {args.since}mo): kept {len(sources)}, dropped {dropped} older sources")
        if not sources:
            print("  No sources remain after date filtering. Try a larger --since value.")
            sys.exit(1)

    # --- Tracking setup ---
    tracker = SnapshotManager(args.product)

    if args.history:
        snapshots = tracker.list_snapshots()
        if snapshots:
            print(f"\n  Available snapshots for '{args.product}':")
            for date in snapshots:
                print(f"    - {date}")
        else:
            print(f"\n  No previous snapshots for '{args.product}'")
        return

    diff_data = None
    if args.track:
        old_snapshot = tracker.get_snapshot(args.compare_to) if args.compare_to else tracker.get_latest_snapshot()
        if old_snapshot:
            differ = SnapshotDiffer()
            diff_data = differ.diff(old_snapshot, sources, "")
            print(f"\n  Comparing against snapshot from {old_snapshot['date']}")
            print(f"  New sources found: {diff_data['new_sources_count']}")
        else:
            print(f"\n  No previous snapshot found - will save this run as baseline")

    # Save raw sources
    save_sources_json(args.product, sources)

    if args.sources_only:
        print(f"\n  Done! {len(sources)} sources collected in {time.time() - start_time:.1f}s")
        print(f"  Check {CACHE_DIR} for raw data.")
        return

    # Trim to max sources for analysis
    analysis_sources = sources[:args.max_sources]
    if len(sources) > args.max_sources:
        print(f"\n  Using top {args.max_sources} of {len(sources)} sources for analysis")

    # --- Step 2: Analyze ---
    print()
    print("-" * 50)
    persona_label = f" [{args.persona} persona]" if args.persona else ""
    print(f"  STEP 2: Analyzing with Claude{persona_label}")
    print("-" * 50)

    synthesizer = Synthesizer()
    analysis = synthesizer.analyze(args.product, analysis_sources, persona=args.persona, diff_data=diff_data)

    step2_elapsed = time.time() - start_time
    print(f"\n  >> STEP 2 DONE: Analysis complete ({step2_elapsed:.1f}s total elapsed)")

    # Save raw analysis text
    import re
    safe_name = re.sub(r"[^\w\-]", "_", args.product.lower())
    analysis_path = CACHE_DIR / f"{safe_name}_analysis.md"
    analysis_path.write_text(analysis)
    print(f"  Raw analysis saved to: {analysis_path}")

    # --- Step 3: Generate PDF ---
    print()
    print("-" * 50)
    print("  STEP 3: Generating PDF report")
    print("-" * 50)

    output_path = None
    if args.output:
        output_path = OUTPUT_DIR / args.output
        if not output_path.suffix:
            output_path = output_path.with_suffix(".pdf")

    pdf_path = generate_pdf(
        product_name=args.product,
        analysis=analysis,
        sources=analysis_sources,
        output_path=output_path,
    )

    # Save snapshot for future tracking
    snapshot_path = tracker.save_snapshot(analysis_sources, analysis, persona=args.persona)
    print(f"  Snapshot saved: {snapshot_path}")

    # --- Done ---
    elapsed = time.time() - start_time
    print()
    print("=" * 60)
    print(f"  Done! Report complete!")
    print(f"  Product: {args.product}")
    if args.persona:
        print(f"  Persona: {args.persona}")
    print(f"  Sources: {len(analysis_sources)}")
    print(f"  Time:    {elapsed:.1f}s")
    print(f"  Output:  {pdf_path}")
    print("=" * 60)
    print()


# Need textwrap for argparse epilog
import textwrap

if __name__ == "__main__":
    main()
