"""Audit jobs.db for status changes that lack a real source.

Prints a short markdown report. Exits 0 when no status change in the last
7 days is unsourced. Exits 1 when the recent window has a violation.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from db.schema_tools import connect  # noqa: E402
from jobhunt_lib.clock import iso, parse_iso, seven_days_ago  # noqa: E402


def _is_recent(row: dict, cutoff) -> bool:
    """A missing timestamp fails closed: we cannot prove the change is old."""
    for key in ("said_at", "recorded_at", "status_updated_at"):
        raw = row.get(key)
        if raw:
            try:
                return parse_iso(str(raw)) >= cutoff
            except ValueError:
                return True
    return True


def audit(db_path: str | Path) -> dict:
    path = Path(db_path)
    if not path.exists():
        raise FileNotFoundError(path)
    conn = connect(path)
    try:
        rows = [dict(row) for row in conn.execute("SELECT * FROM v_unsourced_status_audit")]
    finally:
        conn.close()
    cutoff = seven_days_ago()
    recent = [row for row in rows if _is_recent(row, cutoff)]
    return {
        "as_of": iso(),
        "cutoff": iso(cutoff),
        "rows": rows,
        "recent": recent,
    }


def render_report(result: dict) -> str:
    recent = result["recent"]
    rows = result["rows"]
    lines = [
        "# Provenance audit",
        "",
        f"As of {result['as_of']}.",
        f"Recent window starts {result['cutoff']}.",
        f"Recent violations: {len(recent)}.",
        f"Audit rows in all time: {len(rows)}.",
        "",
    ]
    if not recent:
        lines.append("No unsourced status changes in the last 7 days.")
    else:
        lines.append("Recent unsourced status changes:")
        lines.append("")
        lines.append("| Opportunity | Company | Role | Issue | Said at | Source |")
        lines.append("| --- | --- | --- | --- | --- | --- |")
        for row in recent:
            lines.append(
                "| {opportunity_id} | {company} | {title} | {issue} | {said_at} | {source_type} {source_ref} |".format(
                    opportunity_id=row.get("opportunity_id"),
                    company=row.get("company") or "",
                    title=row.get("title") or "",
                    issue=row.get("issue") or "",
                    said_at=row.get("said_at") or "",
                    source_type=row.get("source_type") or "",
                    source_ref=row.get("source_ref") or "",
                )
            )
    if rows and not recent:
        lines.extend(["", "Older audit rows are listed below and do not fail this check.", ""])
        for row in rows:
            lines.append(
                f"- #{row.get('opportunity_id')} {row.get('company')} / {row.get('title')}: {row.get('issue')}"
            )
    lines.append("")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Audit jobs.db for unsourced status changes.")
    parser.add_argument("--db", required=True, help="Path to the SQLite database.")
    args = parser.parse_args(argv)
    try:
        result = audit(args.db)
    except FileNotFoundError:
        print(f"Database not found: {args.db}", file=sys.stderr)
        return 2
    report = render_report(result)
    print(report)
    return 1 if result["recent"] else 0


if __name__ == "__main__":
    sys.exit(main())
