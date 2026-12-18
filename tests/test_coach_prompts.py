"""Coach prompts cover mid-interview title discovery and signed-in job sites."""

from __future__ import annotations

import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CLAUDE_PATCH = ROOT / "pipeline" / "memory-proposals" / "JOBHUNT-B21-claude-job-sites.patch"


def read(relative: str) -> str:
    return (ROOT / relative).read_text(encoding="utf-8")


def proposed_claude_from_patch() -> str:
    original = read("prompts/claude.md").splitlines()
    result: list[str] = []
    orig_index = 0
    patch_lines = CLAUDE_PATCH.read_text(encoding="utf-8").splitlines()
    index = 0
    while index < len(patch_lines):
        line = patch_lines[index]
        if not line.startswith("@@"):
            index += 1
            continue
        old_start = int(line.split()[1][1:].split(",")[0])
        result.extend(original[orig_index : old_start - 1])
        orig_index = old_start - 1
        index += 1
        while index < len(patch_lines) and not patch_lines[index].startswith("@@"):
            hunk = patch_lines[index]
            if hunk.startswith("\\"):
                index += 1
                continue
            if hunk.startswith(" "):
                result.append(hunk[1:])
                orig_index += 1
            elif hunk.startswith("-"):
                orig_index += 1
            elif hunk.startswith("+") and not hunk.startswith("+++"):
                result.append(hunk[1:])
            index += 1
    result.extend(original[orig_index:])
    return "\n".join(result) + "\n"


def read_claude_adapter() -> str:
    live = read("prompts/claude.md")
    if "Indeed" in live and "python3 " not in command_text_without_unix_python3(live):
        return live
    if CLAUDE_PATCH.is_file():
        return proposed_claude_from_patch()
    return live


def command_text_without_unix_python3(text: str) -> str:
    cleaned = text.replace("On macOS or Linux run `python3`", "")
    cleaned = cleaned.replace("On macOS or Linux it runs `python3`", "")
    cleaned = cleaned.replace("Use `python3` instead of `python` on macOS or Linux.", "")
    return cleaned


class CoachPromptTests(unittest.TestCase):
    def test_onboarding_offers_live_title_discovery_when_unsure(self) -> None:
        questionnaire = read("templates/onboarding-questionnaire.md")
        coach = read("prompts/job-coach-install.md")
        for text in (questionnaire, coach):
            self.assertIn("unsure", text.lower())
            self.assertIn("5-8", text)
            self.assertIn("currently active", text.lower())
            self.assertIn("target_roles", text)
        self.assertIn("Google", questionnaire)
        self.assertIn("Google", coach)
        self.assertIn("confirm", questionnaire.lower())
        self.assertIn("wizard", questionnaire.lower())

    def test_setup_collects_job_site_logins_before_search(self) -> None:
        files = {
            "prompts/job-coach-install.md": read("prompts/job-coach-install.md"),
            "prompts/grok-bot.md": read("prompts/grok-bot.md"),
            "prompts/claude.md": read_claude_adapter(),
            "prompts/chatgpt.md": read("prompts/chatgpt.md"),
            "templates/onboarding-questionnaire.md": read("templates/onboarding-questionnaire.md"),
        }
        for relative, text in files.items():
            lowered = text.lower()
            self.assertIn("linkedin", lowered, relative)
            self.assertIn("indeed", lowered, relative)
            self.assertIn("login email", lowered, relative)
            self.assertIn("signed in", lowered, relative)
            self.assertIn("vault", lowered, relative)
            self.assertIn("no account", lowered, relative)

    def test_first_search_is_generic_and_later_searches_are_signed_in(self) -> None:
        files = {
            "prompts/job-coach-install.md": read("prompts/job-coach-install.md"),
            "prompts/grok-bot.md": read("prompts/grok-bot.md"),
            "prompts/claude.md": read_claude_adapter(),
            "prompts/chatgpt.md": read("prompts/chatgpt.md"),
            "skills/job-discovery-and-fit-scoring.md": read("skills/job-discovery-and-fit-scoring.md"),
            "skills/anti-bot-and-ats-navigation.md": read("skills/anti-bot-and-ats-navigation.md"),
            "skills/search-setup-wizard.md": read("skills/search-setup-wizard.md"),
            "prompts/search-setup-wizard.md": read("prompts/search-setup-wizard.md"),
        }
        for relative, text in files.items():
            lowered = text.lower()
            self.assertIn("google", lowered, relative)
            self.assertIn("signed in", lowered, relative)
            self.assertIn("agent", lowered, relative)

    def test_discovery_verifies_live_postings_and_aggregator_employers(self) -> None:
        files = (
            "skills/job-discovery-and-fit-scoring.md",
            "skills/anti-bot-and-ats-navigation.md",
            "prompts/job-coach-install.md",
            "templates/onboarding-questionnaire.md",
        )
        for relative in files:
            text = read(relative)
            lowered = text.lower()
            self.assertTrue("404" in text or "410" in text, relative)
            self.assertIn("aggregator", lowered, relative)
            self.assertIn("employer", lowered, relative)

    def test_windows_command_blocks_use_python(self) -> None:
        files = (
            "prompts/job-coach-install.md",
            "prompts/grok-bot.md",
            "prompts/claude.md",
            "prompts/chatgpt.md",
            "templates/onboarding-questionnaire.md",
            "skills/anti-bot-and-ats-navigation.md",
            "README.md",
            "prompts/fresh-bot.md",
            "examples/fresh-bot/SEQUENCE.md",
        )
        for relative in files:
            source = read_claude_adapter() if relative == "prompts/claude.md" else read(relative)
            text = command_text_without_unix_python3(source)
            self.assertNotIn("python3 ", text, relative)
            self.assertNotIn("`python3 ", text, relative)

    def test_claude_policy_patch_applies_until_landed(self) -> None:
        live = read("prompts/claude.md")
        if "Indeed" in live and "python3 " not in command_text_without_unix_python3(live):
            self.assertIn("Google", live)
            return
        self.assertTrue(CLAUDE_PATCH.is_file())
        checked = subprocess.run(
            ["git", "apply", "--check", str(CLAUDE_PATCH)],
            cwd=ROOT,
            text=True,
            capture_output=True,
            check=False,
        )
        self.assertEqual(checked.returncode, 0, checked.stdout + checked.stderr)
        proposed = read_claude_adapter()
        self.assertIn("Indeed", proposed)
        self.assertIn("Google", proposed)
        self.assertIn("Follow `skills/*.md`", proposed)
        self.assertNotIn("python3 ", command_text_without_unix_python3(proposed))

    def test_skills_have_yaml_frontmatter(self) -> None:
        skills = sorted((ROOT / "skills").glob("*.md"))
        self.assertGreaterEqual(len(skills), 7)
        for path in skills:
            text = path.read_text(encoding="utf-8")
            self.assertTrue(text.startswith("---\n"), path.name)
            header = text.split("---\n", 2)
            self.assertGreaterEqual(len(header), 3, path.name)
            self.assertIn("name:", header[1], path.name)
            self.assertIn("description:", header[1], path.name)


if __name__ == "__main__":
    unittest.main()
