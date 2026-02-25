"""Change detection between product analysis snapshots."""

import hashlib
from datetime import datetime


class SnapshotDiffer:
    """Compares two snapshots to detect meaningful changes."""

    def diff(self, old: dict, new_sources: list, new_analysis: str) -> dict:
        """Compare old snapshot against new data."""
        old_urls = set(old.get("source_urls", []))
        new_urls = set(s.url for s in new_sources)

        new_source_urls = new_urls - old_urls
        dropped_source_urls = old_urls - new_urls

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

        old_hash = old.get("analysis_hash", "")
        new_hash = hashlib.md5(new_analysis.encode()).hexdigest() if new_analysis else ""

        return {
            "previous_date": old.get("date", "unknown"),
            "new_sources_count": len(new_source_urls),
            "dropped_sources_count": len(dropped_source_urls),
            "new_sources_by_type": new_sources_by_type,
            "analysis_changed": old_hash != new_hash,
            "days_since_last": self._days_between(
                old.get("date"), datetime.now().strftime("%Y-%m-%d")
            ),
            "previous_exec_summary": old.get("analysis_summary", {}).get(
                "executive_summary", "Not available"
            ),
        }

    def _days_between(self, date1: str, date2: str) -> int:
        try:
            d1 = datetime.strptime(date1, "%Y-%m-%d")
            d2 = datetime.strptime(date2, "%Y-%m-%d")
            return (d2 - d1).days
        except Exception:
            return -1
