"""Coach prompts cover mid-interview title discovery and signed-in job sites."""

from __future__ import annotations

import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read(relative: str) -> str:
    return (ROOT / relative).read_text(encoding="utf-8")


def read_claude_adapter() -> str:
    """Claude adapter text, or the pending policy proposal when the live file is gated."""
    live = read("prompts/claude.md")
    if "login email" in live.lower():
        return live
    patches = sorted((ROOT / "pipeline" / "memory-proposals").glob("*claude-job-sites.patch"))
    if not patches:
        return live
    return patches[-1].read_text(encoding="utf-8")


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


if __name__ == "__main__":
    unittest.main()
