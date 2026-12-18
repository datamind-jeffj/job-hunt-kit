"""The generated dashboard is self-contained HTML with the interactive hooks."""

from __future__ import annotations

import os
import sys
import tempfile
import unittest
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

os.environ["JOBHUNT_TODAY"] = "2026-12-18"

from dashboard.build_dashboard import assert_self_contained, build_dashboard  # noqa: E402
from db.record_fact import create_opportunity  # noqa: E402
from db.schema_tools import connect, init_database  # noqa: E402


class TagParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.tags: list[str] = []
        self.ids: list[str] = []
        self.sources: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        data = {key: value or "" for key, value in attrs}
        self.tags.append(tag)
        if data.get("id"):
            self.ids.append(data["id"])
        if data.get("data-source"):
            self.sources.append(data["data-source"])


class DashboardTests(unittest.TestCase):
    def test_empty_and_populated_pages_are_self_contained(self) -> None:
        directory = Path(tempfile.mkdtemp(prefix="jobhunt-dash-"))
        db_path = directory / "jobs.db"
        init_database(db_path)
        profile = directory / "profile.json"
        profile.write_text(
            '{"archetype":"custom","archetype_label":"Custom","identity":{"full_name":"Avery Sample"},'
            '"dashboard_emphasis":["applications"]}',
            encoding="utf-8",
        )
        empty_path = directory / "empty.html"
        build_dashboard(db_path, empty_path, profile)
        empty = empty_path.read_text(encoding="utf-8")
        assert_self_contained(empty)
        self.assertLess(empty.index("No active opportunities"), empty.index('<table id="pipeline">'))
        self.assertNotIn("<p class=\"empty\">", empty[empty.index("<table id=\"pipeline\">") : empty.index("</table>")])

        conn = connect(db_path)
        conn.execute(
            "INSERT INTO companies (name, composite_score) VALUES ('Example Labs', 4.0)"
        )
        conn.commit()
        company_id = conn.execute("SELECT company_id FROM companies").fetchone()[0]
        conn.close()
        create_opportunity(
            db_path,
            {
                "company_id": company_id,
                "title": "Example Analyst",
                "skills_fit": 4,
                "experience_fit": 3,
                "overall_fit": 4,
                "url": "https://jobs.example/example-analyst",
            },
            {
                "fact_type": "status",
                "value": "discovered",
                "said_by": "user",
                "source_type": "user_chat",
                "source_ref": "chat:dash:1",
                "said_at": "2026-12-18T15:00:00Z",
            },
        )
        page_path = directory / "dash.html"
        data = build_dashboard(db_path, page_path, profile)
        page = page_path.read_text(encoding="utf-8")
        parser = TagParser()
        parser.feed(page)
        self.assertIn("html", parser.tags)
        self.assertIn("svg", parser.tags)
        self.assertEqual(parser.sources, ["all", "user", "bot", "referral", "third_party"])
        self.assertIn("theme-toggle", parser.ids)
        self.assertIn("pipeline-search", parser.ids)
        self.assertIn("Show dossier", page)
        self.assertEqual(data["candidate"], "Avery Sample")
        self.assertEqual(data["as_of"], "2026-12-18")
        lowered = page.lower()
        for banned in ("fonts.googleapis", "cdnjs", "unpkg", "jsdelivr", "<script src", "<link rel", "@import"):
            self.assertNotIn(banned, lowered)

    def test_committed_demo_dashboard_parses(self) -> None:
        page_path = ROOT / "examples" / "demo-recent-grad" / "dashboard.html"
        if not page_path.is_file():
            self.skipTest("demo dashboard is produced by run_demo.py")
        page = page_path.read_text(encoding="utf-8")
        assert_self_contained(page)
        self.assertIn("Jordan Morales", page)
        self.assertIn(">18<", page)
        self.assertIn("77.8%", page)


if __name__ == "__main__":
    unittest.main()
