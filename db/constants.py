"""Enumerations shared by the schema, the fact writer, and the audit tools.

Behavior that changes by career stage lives in templates/folder-presets/*.json.
These tuples are storage vocabularies, not seniority assumptions.
"""

from __future__ import annotations

SAID_BY = ("user", "counterparty", "third_party", "bot", "system")
SOURCE_TYPES = ("email", "calendar", "user_chat", "portal", "application", "call_log")
FACT_TYPES = (
    "status",
    "comp",
    "offer",
    "interview",
    "start_date",
    "next_step",
    "next_step_date",
    "other",
)
STATUSES = (
    "discovered",
    "applied",
    "screen",
    "interview",
    "final",
    "offer",
    "rejected",
    "ghosted",
    "withdrawn",
)
PROGRESS_STATUSES = ("discovered", "applied", "screen", "interview", "final", "offer")
APPLICATION_SOURCES = ("user", "bot", "third_party", "referral", "inbound")
SOURCE_CONFIDENCE = ("evidenced", "inferred")
RELATIONSHIP_TYPES = (
    "recruiter",
    "hiring_manager",
    "interviewer",
    "alumni",
    "referral",
    "coach",
)
NETWORK_SOURCES = (
    "alumni",
    "family",
    "friend",
    "former_colleague",
    "professor",
    "recruiter",
    "other",
)
ROLE_IN_PROCESS = (
    "recruiter",
    "hiring_manager",
    "interviewer",
    "referrer",
    "champion",
)
CHANNELS = ("email", "phone", "video", "linkedin", "in_person", "sms")
DIRECTIONS = ("inbound", "outbound")
EVIDENCE_TYPES = (
    "job_history",
    "education",
    "project",
    "paper",
    "recommendation",
    "certification",
    "portfolio",
    "award",
    "other",
)
VERIFICATIONS = ("verified_by_document", "user_confirmed", "unverified")
CLAIM_USES = ("resume", "cover_letter", "application", "interview_story", "search_profile")
SEARCH_SOURCE_TYPES = (
    "boolean_query",
    "saved_board_search",
    "company_careers",
    "niche_board",
    "ats_board",
    "university_portal",
    "recruiter_listing",
)
TEST_STATUSES = ("untested", "passed", "failed", "blocked")
SUPPLIED_BY = ("user", "wizard", "agent")
TARGET_TIERS = ("A", "B", "C")
SYNC_STATUSES = ("pending", "synced", "failed")
USER_VOTES = ("up", "down")

# Parent tables first so a sync batch can load in order.
SYNC_TABLES = (
    ("companies", ("company_id",)),
    ("okr_targets", ("okr_id",)),
    ("people", ("person_id",)),
    ("opportunities", ("opportunity_id",)),
    ("applications", ("application_id",)),
    ("facts", ("fact_id",)),
    ("interactions", ("interaction_id",)),
    ("opportunity_people", ("opportunity_id", "person_id")),
    ("okr_weekly_snapshots", ("snapshot_id",)),
    ("archive_expectations", ("expectation_id",)),
    ("evidence", ("evidence_id",)),
    ("claim_evidence", ("claim_id",)),
    ("saved_searches", ("search_id",)),
    ("search_calibration", ("sample_id",)),
    ("search_queue", ("id",)),
    ("sync_queue", ("queue_id",)),
)

REFUSED_SOURCE_REFS = frozenset({"unknown", "n/a", "na", "none", "null", "tbd", "test"})
