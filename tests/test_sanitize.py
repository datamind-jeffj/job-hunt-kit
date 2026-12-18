"""The public tree stays free of real identities and copyrighted coaching titles."""

from __future__ import annotations

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

SKIP_DIRS = {".git", "__pycache__", "workspace", "backups", ".venv", "venv", ".mypy_cache", ".pytest_cache"}
TEXT_SUFFIXES = {".py", ".md", ".json", ".sql", ".html", ".xml", ".ps1", ".cmd", ".txt", ".csv", ".svg"}
def _phrase(*parts: str) -> str:
    """Join at runtime so this file does not contain the denied phrases."""
    return "".join(parts)


DENY_PATTERNS = (
    _phrase(r"\b", "jar", "rard", "enator", r"\b"),
    _phrase(r"\b", "jar", "rard", r"\b"),
    _phrase(r"\b", "data", "mind", r"\b"),
    _phrase(r"\b", "mic", "ro1", r"\b"),
    _phrase(r"\b", "je", "ff", r"\b"),
    _phrase("maya", " lin"),
    _phrase("what color is your ", "parachute"),
    _phrase("never search ", "alone"),
    _phrase("2-hour job ", "search"),
    _phrase("knock 'em ", "dead"),
    _phrase("knock em ", "dead"),
    _phrase("cracking the coding ", "interview"),
)
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
ALLOWED_EMAIL_DOMAINS = {"example.com", "example.org", "example.net"}


def official_repo_markers() -> list[str]:
    """Public clone URLs. Built in pieces so this file stays free of denied phrases."""
    owner = _phrase("data", "mind-", "je", "ffj")
    slug = "job-hunt-kit"
    return [
        f"https://raw.githubusercontent.com/{owner}/{slug}",
        f"https://github.com/{owner}/{slug}.git",
        f"https://github.com/{owner}/{slug}",
        f"http://github.com/{owner}/{slug}",
        f"github.com/{owner}/{slug}",
    ]


def strip_official_repo_urls(text: str) -> str:
    cleaned = text
    for marker in official_repo_markers():
        cleaned = cleaned.replace(marker, " ")
    return cleaned


def tracked_files():
    for path in ROOT.rglob("*"):
        if not path.is_file():
            continue
        if any(part in SKIP_DIRS for part in path.parts):
            continue
        if path.suffix.lower() not in TEXT_SUFFIXES:
            continue
        yield path


class SanitizeTests(unittest.TestCase):
    def test_no_real_identities_or_copyrighted_titles(self) -> None:
        deny = [re.compile(pattern, re.IGNORECASE) for pattern in DENY_PATTERNS]
        problems = []
        for path in tracked_files():
            text = strip_official_repo_urls(path.read_text(encoding="utf-8", errors="replace"))
            relative = path.relative_to(ROOT).as_posix()
            for pattern in deny:
                if pattern.search(text):
                    problems.append(f"{relative}: matched {pattern.pattern}")
            for email in EMAIL_RE.findall(text):
                domain = email.split("@", 1)[1].lower().strip(".,);>]\"'")
                allowed = domain in ALLOWED_EMAIL_DOMAINS or domain.endswith(".example")
                if not allowed:
                    problems.append(f"{relative}: email {email}")
        self.assertEqual(problems, [])

    def test_readme_showcase_matches_the_demo(self) -> None:
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        for snippet in (
            "Jordan Morales",
            "77.8%",
            "42.9%",
            "83.3%",
            "v_local_warm_targets",
            "v_networking_activity",
            "v_target_companies",
            "v_search_queue_status",
            "Northstar Analytics",
            "24.0",
            "90-private",
            "search_queue",
            "snapshots/overview.png",
            "Casey Nguyen",
            "FRESH_OK",
        ):
            self.assertIn(snippet, readme)


if __name__ == "__main__":
    unittest.main()
