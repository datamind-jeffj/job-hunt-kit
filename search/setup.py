"""Guided search setup: level-trap detection, query filtering, and source tests.

Level ceilings and title cues come from the active profile preset. This module
does not assume a career stage on its own.
"""

from __future__ import annotations

import json
import sys
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from db.schema_tools import connect  # noqa: E402
from jobhunt_lib.clock import iso  # noqa: E402


class PostingParser(HTMLParser):
    """Collect <article class="posting"> cards from a local fixture page."""

    def __init__(self) -> None:
        super().__init__()
        self.postings: list[dict] = []
        self._current: dict | None = None
        self._capture = False
        self._chunks: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        data = {key: value or "" for key, value in attrs}
        if tag == "article" and "posting" in data.get("class", "").split():
            self._current = {
                "title": data.get("data-title") or "",
                "company": data.get("data-company") or "",
                "years": data.get("data-years") or "",
                "level": data.get("data-level") or "",
                "skills": data.get("data-skills") or "",
            }
            self._capture = True
            self._chunks = []
        if data.get("data-status") == "blocked":
            self.postings.append({"blocked": True})

    def handle_data(self, data: str) -> None:
        if self._capture:
            self._chunks.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "article" and self._current is not None:
            text = " ".join(chunk.strip() for chunk in self._chunks if chunk.strip())
            self._current["text"] = text
            if not self._current["title"]:
                self._current["title"] = text[:120]
            self.postings.append(self._current)
            self._current = None
            self._capture = False


def is_level_trap(posting: dict, calibration: dict) -> bool:
    """True when an early-career label asks for more experience than the preset ceiling."""
    ceiling = calibration.get("experience_ceiling_years")
    if ceiling is None:
        return False
    required = posting.get("required_experience_years")
    if required is None:
        return False
    try:
        required_years = float(required)
        ceiling_years = float(ceiling)
    except (TypeError, ValueError):
        return False
    cues = [str(cue).lower() for cue in calibration.get("level_cues") or [] if str(cue).strip()]
    haystack = " ".join(
        [
            str(posting.get("title") or ""),
            str(posting.get("level_label") or ""),
        ]
    ).lower()
    labeled_early = any(cue in haystack for cue in cues)
    return labeled_early and required_years > ceiling_years


def flag_level_traps(postings: list[dict], calibration: dict) -> list[dict]:
    flagged = []
    for posting in postings:
        if is_level_trap(posting, calibration):
            flagged.append(posting)
    return flagged


def posting_matches(posting: dict, spec: dict) -> bool:
    title = str(posting.get("title") or "").lower()
    level = str(posting.get("level_label") or "").lower()
    skills = {str(skill).lower() for skill in posting.get("skills") or []}
    years = posting.get("required_experience_years")
    title_any = [item.lower() for item in spec.get("title_any") or []]
    if title_any and not any(item in title for item in title_any):
        return False
    skill_all = [item.lower() for item in spec.get("skill_all") or []]
    if any(item not in skills for item in skill_all):
        return False
    skill_any = [item.lower() for item in spec.get("skill_any") or []]
    if skill_any and not any(item in skills for item in skill_any):
        return False
    tool_any = [item.lower() for item in spec.get("tool_any") or []]
    if tool_any and not any(item in skills for item in tool_any):
        return False
    exclude_terms = [item.lower() for item in spec.get("exclude_terms") or []]
    haystack = f"{title} {level}"
    if any(term in haystack for term in exclude_terms):
        return False
    max_years = spec.get("max_years")
    if max_years is not None and years is not None and float(years) > float(max_years):
        return False
    return True


def filter_postings(postings: list[dict], spec: dict) -> list[dict]:
    return [posting for posting in postings if posting_matches(posting, spec)]


def test_local_source(path: str | Path, calibration: dict | None = None) -> dict:
    """Validate a bundled fixture page. No network access."""
    fixture = Path(path)
    if not fixture.is_file():
        return {
            "test_status": "failed",
            "reachable": False,
            "relevant": False,
            "found": 0,
            "fit4": 0,
            "notes": f"Fixture is missing at {fixture}.",
        }
    text = fixture.read_text(encoding="utf-8", errors="replace")
    parser = PostingParser()
    parser.feed(text)
    blocked = any(item.get("blocked") for item in parser.postings) or "http 403" in text.lower()
    cards = [item for item in parser.postings if not item.get("blocked")]
    if blocked and not cards:
        return {
            "test_status": "blocked",
            "reachable": False,
            "relevant": False,
            "found": 0,
            "fit4": 0,
            "notes": "Test fetch returned a block page. Left disabled. Run the local residential-IP helper from your own computer if you still want this source.",
        }
    if not cards:
        return {
            "test_status": "failed",
            "reachable": True,
            "relevant": False,
            "found": 0,
            "fit4": 0,
            "notes": "Page loaded but contained no posting cards.",
        }
    relevant = []
    exclude_terms = [str(term).lower() for term in (calibration or {}).get("exclude_title_terms") or [] if str(term).strip()]
    for card in cards:
        years = card.get("years")
        try:
            years_value = float(years) if years != "" else None
        except ValueError:
            years_value = None
        posting = {
            "title": card.get("title") or "",
            "level_label": card.get("level") or "",
            "required_experience_years": years_value,
            "skills": [part.strip() for part in (card.get("skills") or "").split(",") if part.strip()],
        }
        haystack = f"{posting['title']} {posting['level_label']}".lower()
        if calibration and is_level_trap(posting, calibration):
            continue
        if any(term in haystack for term in exclude_terms):
            continue
        relevant.append(posting)
    if not relevant:
        return {
            "test_status": "failed",
            "reachable": True,
            "relevant": False,
            "found": len(cards),
            "fit4": 0,
            "notes": "Test fetch returned senior or off-level roles outside the calibrated search. Left disabled until the URL is narrowed.",
        }
    fit4 = len(relevant)
    return {
        "test_status": "passed",
        "reachable": True,
        "relevant": True,
        "found": len(relevant),
        "fit4": fit4,
        "notes": f"Test fetch returned {len(relevant)} relevant posting(s).",
    }


def insert_saved_search(conn, row: dict) -> int:
    cur = conn.execute(
        """
        INSERT INTO saved_searches (
            name, boolean_query, channels, level_filter, exclude_terms, rubric_json,
            locked_at, approved_by_user, active
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            row["name"],
            row["boolean_query"],
            row.get("channels"),
            row.get("level_filter"),
            row.get("exclude_terms"),
            row.get("rubric_json"),
            row.get("locked_at") or iso(),
            1 if row.get("approved_by_user", True) else 0,
            1 if row.get("active", True) else 0,
        ),
    )
    return int(cur.lastrowid)


def insert_calibration(conn, row: dict) -> int:
    cur = conn.execute(
        """
        INSERT INTO search_calibration (
            search_id, title, company, url, required_experience, level_trap,
            user_vote, vote_reason, reviewed_at, skills_fit, experience_fit
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            row.get("search_id"),
            row["title"],
            row.get("company"),
            row.get("url"),
            row.get("required_experience"),
            1 if row.get("level_trap") else 0,
            row.get("user_vote"),
            row.get("vote_reason"),
            row.get("reviewed_at"),
            row.get("skills_fit"),
            row.get("experience_fit"),
        ),
    )
    return int(cur.lastrowid)


def insert_queue_row(conn, row: dict) -> int:
    cur = conn.execute(
        """
        INSERT INTO search_queue (
            label, source_type, query_or_url, test_status, last_tested_at, last_run_at,
            enabled, notes, archetype, supplied_by, query_spec, last_run_found, last_run_fit4_share
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            row["label"],
            row["source_type"],
            row["query_or_url"],
            row.get("test_status") or "untested",
            row.get("last_tested_at"),
            row.get("last_run_at"),
            1 if row.get("enabled") else 0,
            row.get("notes"),
            row.get("archetype"),
            row.get("supplied_by"),
            row.get("query_spec"),
            row.get("last_run_found"),
            row.get("last_run_fit4_share"),
        ),
    )
    return int(cur.lastrowid)


def run_enabled_queue(conn, *, ran_at: str, corpus: list[dict], fixture_root: Path, calibration: dict) -> int:
    """Stamp last_run_at on every enabled queue row and record how many postings came back."""
    rows = conn.execute("SELECT * FROM search_queue WHERE enabled = 1").fetchall()
    for row in rows:
        found = 0
        fit4 = 0
        if row["source_type"] == "boolean_query" and row["query_spec"]:
            spec = json.loads(row["query_spec"])
            matches = filter_postings(corpus, spec)
            found = len(matches)
            fit4 = sum(
                1
                for posting in matches
                if (posting.get("skills_fit") or 0) >= 4 and (posting.get("experience_fit") or 0) >= 4
            )
        else:
            fixture_name = None
            notes = row["notes"] or ""
            marker = "fixture:"
            if marker in notes:
                fixture_name = notes.split(marker, 1)[1].split()[0].strip()
            if fixture_name:
                result = test_local_source(fixture_root / fixture_name, calibration)
                found = result["found"]
                fit4 = result["fit4"]
        share = round(100.0 * fit4 / found, 1) if found else 0.0
        conn.execute(
            """
            UPDATE search_queue
            SET last_run_at = ?, last_run_found = ?, last_run_fit4_share = ?
            WHERE id = ?
            """,
            (ran_at, found, share, row["id"]),
        )
    return len(rows)


def load_preset(repo_root: str | Path, archetype: str) -> dict:
    path = Path(repo_root) / "templates" / "folder-presets" / f"{archetype}.json"
    if not path.is_file():
        raise FileNotFoundError(path)
    return json.loads(path.read_text(encoding="utf-8"))
