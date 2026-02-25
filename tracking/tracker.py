"""Snapshot manager for historical product tracking."""

import re
import json
import hashlib
from datetime import datetime
from pathlib import Path
from typing import Optional
from uuid import uuid4

from config import PROJECT_ROOT


class SnapshotManager:
    """Manages historical snapshots of product analyses."""

    def __init__(self, product_name: str):
        self.product_name = product_name
        safe_name = re.sub(r"[^\w\-]", "_", product_name.lower())
        self.snapshot_dir = PROJECT_ROOT / "tracking" / "snapshots" / safe_name
        self.snapshot_dir.mkdir(parents=True, exist_ok=True)

    def save_snapshot(self, sources: list, analysis: str, persona: Optional[str] = None) -> Path:
        """Save current run as a dated snapshot."""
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
        # Write latest.json as a regular copy (symlinks unreliable on Windows)
        latest = self.snapshot_dir / "latest.json"
        latest.write_text(json.dumps(snapshot, indent=2))
        return path

    def get_latest_snapshot(self) -> Optional[dict]:
        """Load the most recent snapshot."""
        latest = self.snapshot_dir / "latest.json"
        if latest.exists():
            return json.loads(latest.read_text())
        return None

    def get_snapshot(self, date_str: str) -> Optional[dict]:
        """Load a specific dated snapshot."""
        path = self.snapshot_dir / f"{date_str}.json"
        if path.exists():
            return json.loads(path.read_text())
        return None

    def list_snapshots(self) -> list:
        """List all available snapshot dates."""
        return sorted([
            p.stem for p in self.snapshot_dir.glob("*.json")
            if p.stem != "latest"
        ])

    def _extract_summary(self, analysis: str) -> dict:
        """Extract structured summary from analysis text using regex."""
        summary = {}

        exec_match = re.search(
            r"(?:EXECUTIVE SUMMARY|1\..*?SUMMARY)(.*?)(?=\n##|\n\d+\.)",
            analysis, re.DOTALL | re.IGNORECASE
        )
        if exec_match:
            summary["executive_summary"] = exec_match.group(1).strip()[:500]

        comp_section = re.search(
            r"(?:COMPETITIVE|LANDSCAPE|DIFFERENTIATION)(.*?)(?=\n##|\n\d+\.)",
            analysis, re.DOTALL | re.IGNORECASE
        )
        if comp_section:
            summary["competitors_section"] = comp_section.group(1).strip()[:500]

        summary["analysis_hash"] = hashlib.md5(analysis.encode()).hexdigest()
        summary["analysis_length"] = len(analysis)

        return summary
