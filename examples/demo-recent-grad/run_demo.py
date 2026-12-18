"""Reproducible recent-graduate demo for Jordan Morales, class of 2026.

The people, employers, and messages in this run are fictional. The script
uses only the Python standard library and the kit's own modules.
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
from pathlib import Path

os.environ["JOBHUNT_TODAY"] = "2026-12-18"

DEMO = Path(__file__).resolve().parent
REPO = DEMO.parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(DEMO))

from archive.archive_indexer import index_archive  # noqa: E402
from catalog import (  # noqa: E402
    COMPANIES,
    ENGINEER_QUERY,
    ENGINEER_SPEC,
    INTERVIEW_STORY,
    LINKS,
    LOCKED_QUERY,
    LOCKED_SPEC,
    OKR_WEEKS,
    OPPORTUNITIES,
    PEOPLE,
    POSTINGS,
    PREP_SESSIONS,
    QUEUE_FIXTURES,
    ROUND1_SPEC,
    ROUND2_SPEC,
    SAMPLE_VOTES,
    SUPPORTED_BULLET,
    TOUCHES,
    UNSUPPORTED_CLAIM,
)
from dashboard.build_dashboard import build_dashboard, summarize  # noqa: E402
from db.provenance_check import audit  # noqa: E402
from db.record_fact import FactError, create_opportunity, record_fact  # noqa: E402
from db.schema_tools import connect, init_database  # noqa: E402
from db.sync import acknowledge, apply_batch, cmd_offline, enqueue_all, prepare_batch  # noqa: E402
from install import available_archetypes, build_workspace, copy_and_verify, load_preset  # noqa: E402
from jobhunt_lib.docx_text import write_docx  # noqa: E402
from search.setup import (  # noqa: E402
    filter_postings,
    flag_level_traps,
    insert_calibration,
    insert_queue_row,
    insert_saved_search,
    is_level_trap,
    load_preset as load_preset_search,
    run_enabled_queue,
    test_local_source,
)

WORKSPACE = DEMO / "workspace"
ARCHIVE_FIXTURES = DEMO / "fixtures" / "archive"
PAGE_FIXTURES = DEMO / "fixtures" / "pages"
PYTHON = sys.executable


def check(condition: bool, message: str) -> None:
    if not condition:
        raise SystemExit(f"DEMO FAILED: {message}")
    print(f"PASS {message}")


def file_hashes(root: Path) -> dict[str, str]:
    found = {}
    for path in sorted(root.rglob("*")):
        if path.is_file():
            found[path.relative_to(root).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    return found


def source_ref(key: str, kind: str, value: str) -> str:
    slug = "".join(char.lower() if char.isalnum() else "-" for char in f"{key}-{kind}-{value}")
    return f"src:{slug.strip('-')}"


def stage_rows(conn, scope: str) -> dict[str, int]:
    rows = conn.execute(
        "SELECT stage, opportunity_count FROM v_application_funnel WHERE source_scope = ? ORDER BY stage_order",
        (scope,),
    ).fetchall()
    return {row["stage"]: int(row["opportunity_count"]) for row in rows}


def scaffold_all_archetypes() -> None:
    archetypes = available_archetypes(REPO)
    check(archetypes == [
        "career-switcher",
        "custom",
        "executive",
        "individual-contributor",
        "recent-grad",
    ], "five archetype presets are installed")
    signatures = {}
    with tempfile.TemporaryDirectory(prefix="jobhunt-archetypes-") as temp:
        base = Path(temp)
        for archetype in archetypes:
            preset = load_preset(archetype, REPO)
            destination = base / archetype
            build_workspace(
                {
                    "full_name": "Avery Sample",
                    "primary_email": "avery.sample@example.com",
                    "fallback_email": "avery.sample@example.org",
                    "workspace_path": str(destination),
                    "archetype": archetype,
                    "target_roles": ["Example role"],
                },
                REPO,
                interactive=False,
            )
            profile = json.loads((destination / "profile.json").read_text(encoding="utf-8"))
            workspace_doc = json.loads((destination / "workspace.json").read_text(encoding="utf-8"))
            folder_names = workspace_doc["archive_subfolders"]
            for name in folder_names:
                check((destination / "career-archive" / name).is_dir(), f"{archetype} created {name}")
            questions = " ".join(item["prompt"] for item in profile["questionnaire"])
            calibration = json.dumps(profile["level_calibration"], sort_keys=True)
            resume_order = tuple(profile["resume_section_order"])
            okr_keys = tuple(item["metric_key"] for item in profile["okr_targets"])
            signatures[archetype] = (tuple(folder_names), questions, calibration, resume_order, okr_keys)
            check(profile["archetype"] == archetype, f"{archetype} profile records its archetype")
            check(bool(resume_order), f"{archetype} has a résumé section order")
            check(bool(okr_keys), f"{archetype} has OKR defaults")
            check("level_calibration" in profile, f"{archetype} stores level calibration")
        check(
            signatures["recent-grad"][0] != signatures["executive"][0],
            "recent-grad and executive archive folders differ",
        )
        check("15-leadership-outcomes" in signatures["executive"][0], "executive preset adds leadership outcomes")
        check("65-board-and-press" in signatures["executive"][0], "executive preset adds board and press")
        check("45-transferable-and-freelance" in signatures["career-switcher"][0], "switcher preset adds transferable-skill folder")
        check("55-technical-samples" in signatures["individual-contributor"][0], "IC preset adds technical samples")
        check("15-leadership-outcomes" not in signatures["custom"][0], "custom preset does not add the executive folder")
        check(
            signatures["recent-grad"][3] != signatures["executive"][3],
            "recent-grad and executive résumé orders differ",
        )
        check(signatures["recent-grad"][4] != signatures["custom"][4], "recent-grad and custom OKR keys differ")
        check(
            signatures["career-switcher"][1] != signatures["recent-grad"][1],
            "switcher and recent-grad intake questions differ",
        )
        wizard_defaults = {name: load_preset(name, REPO)["search_wizard_default"] for name in archetypes}
        check(wizard_defaults["recent-grad"] and wizard_defaults["career-switcher"], "wizard defaults on for recent-grad and switcher")
        check(not wizard_defaults["executive"] and not wizard_defaults["custom"], "wizard defaults off for executive and custom")

        renamed = base / "renamed"
        build_workspace(
            {
                "full_name": "Avery Sample",
                "primary_email": "avery.sample@example.com",
                "workspace_path": str(renamed),
                "archetype": "recent-grad",
            },
            REPO,
            interactive=False,
        )
        config_path = renamed / "workspace.json"
        document = json.loads(config_path.read_text(encoding="utf-8"))
        old_name = "30-projects-and-papers"
        new_name = "31-capstones-and-labs"
        (renamed / "career-archive" / old_name).rename(renamed / "career-archive" / new_name)
        document["archive_subfolders"] = [new_name if name == old_name else name for name in document["archive_subfolders"]]
        document["archive_folder_types"][new_name] = document["archive_folder_types"].pop(old_name)
        config_path.write_text(json.dumps(document, indent=2) + "\n", encoding="utf-8")
        note = renamed / "career-archive" / new_name / "lab-note.md"
        note.write_text("# Renamed folder\n\n- Class lab notes that mention SQL and pandas.\n", encoding="utf-8")
        index_archive(renamed / "career-archive", renamed / "db" / "jobs.db", renamed)
        conn = connect(renamed / "db" / "jobs.db")
        paths = [row[0] for row in conn.execute("SELECT archive_path FROM evidence")]
        conn.close()
        check(any(path.startswith("31-capstones-and-labs/") for path in paths), "renamed archive folder is indexed")
        check(not any("90-private" in path for path in paths), "private folder stays unindexed after a rename")


def assert_no_hardcoded_seniority() -> None:
    patterns = ("if archetype ==", "elif archetype ==", "experience_ceiling_years =", "weekly_target =")
    offenders = []
    for path in REPO.rglob("*.py"):
        if any(part in path.parts for part in ("tests", "examples", ".git")):
            continue
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
            stripped = line.strip()
            if stripped.startswith("#"):
                continue
            for pattern in patterns:
                if pattern in stripped:
                    offenders.append(f"{path.relative_to(REPO)}:{number}: {stripped}")
    check(not offenders, "module code does not hardcode archetype branches or level numbers")
    if offenders:
        raise SystemExit("\n".join(offenders))


def seed_database(db_path: Path) -> dict[str, int]:
    conn = connect(db_path)
    company_ids = {}
    try:
        for company in COMPANIES:
            cur = conn.execute(
                """
                INSERT INTO companies (
                    name, industry, size, hq, website, composite_score, careers_url, ats_board_type,
                    is_target, program_notes, profile_match_score, is_local, has_warm_contact,
                    target_tier, last_careers_check_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    company["name"], company["industry"], company["size"], company["hq"], company["website"],
                    company["composite_score"], company["careers_url"], company["ats_board_type"],
                    company["is_target"], company["program_notes"], company["profile_match_score"],
                    company["is_local"], company["has_warm_contact"], company["target_tier"],
                    company["last_careers_check_at"],
                ),
            )
            company_ids[company["name"]] = int(cur.lastrowid)
        conn.commit()
    finally:
        conn.close()

    opportunity_ids = {}
    for item in OPPORTUNITIES:
        first = item["stages"][0]
        created = create_opportunity(
            db_path,
            {
                "company_id": company_ids[item["company"]],
                "title": item["title"],
                "location": item["location"],
                "work_mode": item["work_mode"],
                "comp_listed": item["comp_listed"],
                "url": f"https://jobs.example/{item['key']}",
                "posted_date": first[1][:10],
                "skills_fit": item["skills_fit"],
                "experience_fit": item["experience_fit"],
                "overall_fit": item["overall_fit"],
                "fit_notes": item["fit_notes"],
                "owner": "Jordan Morales",
                "discovery_source": item["discovery_source"],
            },
            {
                "fact_type": "status",
                "value": first[0],
                "said_by": first[2],
                "source_type": first[3],
                "source_ref": source_ref(item["key"], "status", first[0]),
                "said_at": first[1],
                "summary": f"Status became {first[0]}.",
            },
        )
        opportunity_ids[item["key"]] = created["opportunity_id"]
        for value, said_at, said_by, source_type in item["stages"][1:]:
            record_fact(
                db_path,
                {
                    "opportunity_id": created["opportunity_id"],
                    "fact_type": "status",
                    "value": value,
                    "said_by": said_by,
                    "source_type": source_type,
                    "source_ref": source_ref(item["key"], "status", value),
                    "said_at": said_at,
                    "summary": f"Status became {value}.",
                },
            )
        if item["next_step"]:
            record_fact(
                db_path,
                {
                    "opportunity_id": created["opportunity_id"],
                    "fact_type": "next_step",
                    "value": item["next_step"],
                    "said_by": "user",
                    "source_type": "user_chat",
                    "source_ref": source_ref(item["key"], "next", "step"),
                    "said_at": item["stages"][-1][1],
                    "summary": item["next_step"],
                },
            )
        stage_names = [stage[0] for stage in item["stages"]]
        if "interview" in stage_names:
            later = stage_names[stage_names.index("interview") + 1 :]
            progressed = any(name in {"final", "offer"} for name in later)
            if progressed:
                record_fact(
                    db_path,
                    {
                        "opportunity_id": created["opportunity_id"],
                        "fact_type": "interview",
                        "value": "held",
                        "said_by": "user",
                        "source_type": "user_chat",
                        "source_ref": source_ref(item["key"], "interview", "held"),
                        "said_at": item["stages"][stage_names.index("interview")][1],
                        "summary": "User confirmed the interview happened.",
                    },
                )
            else:
                record_fact(
                    db_path,
                    {
                        "opportunity_id": created["opportunity_id"],
                        "fact_type": "interview",
                        "value": "scheduled",
                        "said_by": "counterparty",
                        "source_type": "email",
                        "source_ref": source_ref(item["key"], "interview", "scheduled"),
                        "said_at": item["stages"][stage_names.index("interview")][1],
                        "summary": "Interview time arrived by email. Not marked held.",
                    },
                )
        if item["stages"][-1][0] == "offer":
            record_fact(
                db_path,
                {
                    "opportunity_id": created["opportunity_id"],
                    "fact_type": "offer",
                    "value": "$79,000 base, hybrid Austin, start 2026-06-15",
                    "said_by": "counterparty",
                    "source_type": "email",
                    "source_ref": source_ref(item["key"], "offer", "detail"),
                    "said_at": "2026-12-16T15:10:00Z",
                    "summary": "Offer details came from the Northstar Analytics email.",
                },
            )

    conn = connect(db_path)
    try:
        for item in OPPORTUNITIES:
            if not item["source"]:
                continue
            original_to = (
                "careercenter@stateuniversity.example"
                if item["source"] == "third_party"
                else "jordan.morales@example.com"
            )
            conn.execute(
                """
                INSERT INTO applications (
                    opportunity_id, source, source_confidence, applied_at, channel,
                    applicant_email, original_to_header, resume_version, current_stage,
                    response_type, positive_response
                ) VALUES (?, ?, 'evidenced', ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    opportunity_ids[item["key"]],
                    item["source"],
                    item["applied_at"],
                    item["channel"],
                    "jordan.morales@example.com",
                    original_to,
                    "Jordan_Morales_Resume.md",
                    item["stages"][-1][0],
                    item["response_type"],
                    item["positive"],
                ),
            )
        person_ids = {}
        for person in PEOPLE:
            cur = conn.execute(
                """
                INSERT INTO people (
                    company_id, full_name, title, email, relationship_type, warmth, network_source, notes
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    company_ids.get(person["company"]) if person["company"] else None,
                    person["full_name"],
                    person["title"],
                    person["email"],
                    person["relationship_type"],
                    person["warmth"],
                    person["network_source"],
                    "Fictional contact in the Jordan Morales demo.",
                ),
            )
            person_ids[person["key"]] = int(cur.lastrowid)
        for opp_key, person_key, role in LINKS:
            conn.execute(
                """
                INSERT INTO opportunity_people (opportunity_id, person_id, role_in_process, last_contact_at)
                VALUES (?, ?, ?, ?)
                """,
                (opportunity_ids[opp_key], person_ids[person_key], role, "2026-12-16T18:00:00Z"),
            )
        okr_ids = {row["metric_key"]: row["okr_id"] for row in conn.execute("SELECT okr_id, metric_key FROM okr_targets")}
        for week_start, actuals in OKR_WEEKS:
            for metric_key, actual in actuals.items():
                target = conn.execute(
                    "SELECT weekly_target FROM okr_targets WHERE metric_key = ?",
                    (metric_key,),
                ).fetchone()[0]
                conn.execute(
                    """
                    INSERT INTO okr_weekly_snapshots (week_start, okr_id, actual_value, target_value, notes)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        week_start,
                        okr_ids[metric_key],
                        actual,
                        target,
                        "Snapshot from the fictional four-week search.",
                    ),
                )
        conn.commit()
    finally:
        conn.close()

    for touch in TOUCHES:
        record_fact(
            db_path,
            {
                "opportunity_id": opportunity_ids[touch["opp"]],
                "fact_type": "other",
                "value": touch["outcome"],
                "said_by": "user",
                "source_type": "user_chat",
                "source_ref": source_ref(touch["opp"], "touch", touch["at"]),
                "said_at": touch["at"],
                "summary": touch["summary"],
                "channel": touch["channel"],
                "direction": "outbound",
                "person_id": person_ids[touch["person"]],
                "outcome": touch["outcome"],
                "follow_up_due": touch.get("follow_up_due"),
                "counts_as_networking_touch": True,
            },
        )
    for session in PREP_SESSIONS:
        record_fact(
            db_path,
            {
                "opportunity_id": opportunity_ids[session["opp"]],
                "fact_type": "other",
                "value": "prep_session",
                "said_by": "user",
                "source_type": "user_chat",
                "source_ref": source_ref(session["opp"], "prep", session["at"]),
                "said_at": session["at"],
                "summary": session["summary"],
                "channel": "video",
                "direction": "outbound",
                "outcome": "prep_session",
                "counts_as_networking_touch": False,
            },
        )
    return opportunity_ids


def run_search_setup(db_path: Path, workspace: Path) -> dict:
    preset = load_preset_search(REPO, "recent-grad")
    calibration = preset["level_calibration"]
    traps = flag_level_traps(POSTINGS, calibration)
    check(len(traps) == 5, "five level-trap postings were flagged")
    check(len(POSTINGS) == 25, "exploratory corpus has 25 fictional postings")
    round1 = filter_postings(POSTINGS, ROUND1_SPEC)
    round2 = filter_postings(POSTINGS, ROUND2_SPEC)
    round3 = filter_postings(POSTINGS, LOCKED_SPEC)
    check(len(round1) == 25, "round 1 keeps the broad exploratory set")
    check(len(round2) == 17, "round 2 adds SQL, Python, and a viz tool and drops senior titles")
    check(all(is_level_trap(posting, calibration) for posting in traps), "trap helper matches the flagged set")
    check(all(posting in round2 for posting in traps), "level traps are still visible before the year ceiling")
    check(not any(is_level_trap(posting, calibration) for posting in round3), "locked query removes every level trap")
    check(len(round3) == 12, "round 3 matches the early-career set Jordan wanted")
    log = workspace / "searches" / "refinement-log.md"
    log.write_text(
        "\n".join(
            [
                "# Search refinement — Jordan Morales",
                "",
                "Round 1, title words only: 25 postings. Too broad. Senior titles and entry-level traps were mixed in.",
                "Round 2, added SQL, Python or pandas, and Tableau or Power BI, and excluded senior title words: 17 postings. The five year-traps were still present.",
                "Round 3, same keywords with a two-year ceiling: 12 postings. Jordan said this sample matches the search.",
                "",
                "Nothing was submitted during setup.",
                "",
            ]
        ),
        encoding="utf-8",
    )
    conn = connect(db_path)
    try:
        search_id = insert_saved_search(
            conn,
            {
                "name": "Early-career data roles",
                "boolean_query": LOCKED_QUERY,
                "channels": "company careers pages, saved board searches, ATS boards",
                "level_filter": json.dumps(calibration),
                "exclude_terms": "senior, staff, principal, director, vp, head of, 3+ years, 4+ years, 5+ years",
                "rubric_json": json.dumps(
                    {
                        "weights": preset["fit_weights"],
                        "axes": ["skills", "experience"],
                        "experience_ceiling_years": calibration["experience_ceiling_years"],
                    }
                ),
                "locked_at": "2026-12-17T21:00:00Z",
                "approved_by_user": True,
                "active": True,
            },
        )
        insert_saved_search(
            conn,
            {
                "name": "Junior data engineer",
                "boolean_query": ENGINEER_QUERY,
                "channels": "company careers pages, ATS boards",
                "level_filter": json.dumps(calibration),
                "exclude_terms": "senior, staff, principal, 3+ years, 5+ years",
                "rubric_json": json.dumps({"spec": ENGINEER_SPEC}),
                "locked_at": "2026-12-17T21:05:00Z",
                "approved_by_user": True,
                "active": True,
            },
        )
        for posting in POSTINGS:
            vote = SAMPLE_VOTES.get(posting["id"])
            insert_calibration(
                conn,
                {
                    "search_id": search_id,
                    "title": posting["title"],
                    "company": posting["company"],
                    "url": posting["url"],
                    "required_experience": f"{posting['required_experience_years']} years",
                    "level_trap": is_level_trap(posting, calibration),
                    "user_vote": None if vote is None else vote[0],
                    "vote_reason": None if vote is None else vote[1],
                    "reviewed_at": None if vote is None else "2026-12-17T20:30:00Z",
                    "skills_fit": posting["skills_fit"],
                    "experience_fit": posting["experience_fit"],
                },
            )
        for item in QUEUE_FIXTURES:
            result = test_local_source(PAGE_FIXTURES / item["fixture"], calibration)
            passed = result["test_status"] == "passed"
            insert_queue_row(
                conn,
                {
                    "label": item["label"],
                    "source_type": item["source_type"],
                    "query_or_url": item["query_or_url"],
                    "test_status": result["test_status"],
                    "last_tested_at": "2026-12-17T20:40:00Z",
                    "enabled": passed,
                    "notes": f"{result['notes']} fixture:{item['fixture']}",
                    "archetype": "recent-grad",
                    "supplied_by": "user",
                },
            )
        insert_queue_row(
            conn,
            {
                "label": "Locked early-career boolean",
                "source_type": "boolean_query",
                "query_or_url": LOCKED_QUERY,
                "test_status": "passed",
                "last_tested_at": "2026-12-17T21:00:00Z",
                "enabled": True,
                "notes": "Approved by Jordan after round 3.",
                "archetype": "recent-grad",
                "supplied_by": "wizard",
                "query_spec": json.dumps(LOCKED_SPEC),
            },
        )
        insert_queue_row(
            conn,
            {
                "label": "Locked junior data engineer boolean",
                "source_type": "boolean_query",
                "query_or_url": ENGINEER_QUERY,
                "test_status": "passed",
                "last_tested_at": "2026-12-17T21:05:00Z",
                "enabled": True,
                "notes": "Narrow companion query.",
                "archetype": "recent-grad",
                "supplied_by": "wizard",
                "query_spec": json.dumps(ENGINEER_SPEC),
            },
        )
        run_enabled_queue(
            conn,
            ran_at="2026-12-18T12:00:00Z",
            corpus=POSTINGS,
            fixture_root=PAGE_FIXTURES,
            calibration=calibration,
        )
        conn.execute(
            """
            INSERT INTO evidence (
                archive_path, file_sha256, evidence_type, title, item_date, claim_text,
                verification, indexed_at
            ) VALUES (?, ?, 'other', ?, '2026-12-17', ?, 'user_confirmed', '2026-12-17T19:00:00Z')
            """,
            (
                "user-confirmed://profile",
                hashlib.sha256(b"jordan-confirmed-interests").hexdigest(),
                "Confirmed interests and level",
                "Interests: healthcare analytics or civic analytics. Work mode: Austin hybrid or on-site, or United States remote. Level: one summer internship plus academic projects, about 0-1 years.",
            ),
        )
        conn.commit()
        queue = [dict(row) for row in conn.execute("SELECT * FROM v_search_queue_status ORDER BY id")]
    finally:
        conn.close()
    return {"queue": queue, "round3": len(round3), "traps": [posting["title"] for posting in traps]}


def write_drafts(workspace: Path, opportunity_ids: dict[str, int]) -> None:
    drafts = {
        "ns-jda": "Hey Marlow — Northstar Analytics has a Junior Data Analyst posting. I just applied and attached my résumé. If you have ten minutes, I would like to hear what the team is actually screening for.",
        "ns-aa": "Hey Marlow — I also applied to the Analytics Associate seat. No need to do anything else unless someone asks you about it.",
        "bb-elda": "Hello Professor Okonkwo — I applied to the entry-level analyst role at Bluebonnet HealthTech and mentioned the capstone. Would you be willing to be a reference if they call?",
        "bb-bi": "Hi Priya — I saw the BI Analyst posting on the Bluebonnet careers page and applied. I attached the résumé. Would you be open to a short note on what the team wants?",
        "hc-da": "Hi Samira — Hill Country Civic Data posted a Data Analyst role on the careers page. I applied and attached the résumé. I would be glad to walk you through the capstone if that is useful.",
        "sb-jda": "Hey Theo — Sunbelt Retail Group posted a Junior Data Analyst role. I applied and attached my résumé. If you know who screens those, I would appreciate an introduction. No pressure if the timing is bad.",
    }
    for key, body in drafts.items():
        folder = workspace / "prep" / f"{opportunity_ids[key]}-{key}"
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "outreach-draft.md").write_text(
            "\n".join(
                [
                    "# Outreach draft — not sent",
                    "",
                    "Status: DRAFT. The user sends this. The kit does not.",
                    "",
                    body,
                    "",
                ]
            ),
            encoding="utf-8",
        )
        (folder / "JD.md").write_text(
            f"# Job description\n\nSource URL: https://jobs.example/{key}\n\nCaptured 2026-12-17. Text is the fictional posting, not a paraphrase.\n",
            encoding="utf-8",
        )
    story = workspace / "prep" / "story-bank.md"
    story.write_text("# Interview story\n\n" + INTERVIEW_STORY + "\n", encoding="utf-8")
    check(len(list(workspace.glob("prep/*/outreach-draft.md"))) == 6, "six unsent outreach drafts for warm-company applications")


def link_claims(db_path: Path) -> None:
    conn = connect(db_path)
    try:
        capstone = conn.execute(
            """
            SELECT evidence_id FROM evidence
            WHERE archive_path LIKE '%capstone-transit-ridership.md'
              AND claim_text LIKE '%boardings%'
            ORDER BY evidence_id LIMIT 1
            """
        ).fetchone()
        check(capstone is not None, "capstone bullet was extracted from the archive")
        conn.execute(
            "INSERT INTO claim_evidence (evidence_id, used_in, context_ref) VALUES (?, 'resume', ?)",
            (capstone[0], SUPPORTED_BULLET),
        )
        conn.execute(
            "INSERT INTO claim_evidence (evidence_id, used_in, context_ref) VALUES (?, 'interview_story', ?)",
            (capstone[0], INTERVIEW_STORY),
        )
        conn.execute(
            "INSERT INTO claim_evidence (evidence_id, used_in, context_ref) VALUES (NULL, 'resume', ?)",
            (UNSUPPORTED_CLAIM,),
        )
        conn.commit()
        gaps = [row["detail"] for row in conn.execute("SELECT detail FROM v_evidence_gaps")]
    finally:
        conn.close()
    check(any(UNSUPPORTED_CLAIM in (detail or "") for detail in gaps), "unsupported résumé claim appears in v_evidence_gaps")


def offline_and_sync(db_path: Path, workspace: Path, redwood_id: int) -> str:
    queued = enqueue_all(db_path)
    check(queued > 0, "historical rows were queued for sync")
    command = [
        PYTHON,
        str(REPO / "db" / "record_fact.py"),
        "--db",
        str(db_path),
        "--opportunity-id",
        str(redwood_id),
        "--fact-type",
        "next_step",
        "--value",
        "SQL technical screen on Tuesday at 2:00 PM CT",
        "--said-by",
        "user",
        "--source-type",
        "call_log",
        "--source-ref",
        "call-log:redwood:2026-12-18",
        "--said-at",
        "2026-12-18T18:10:00Z",
        "--summary",
        "15-minute screen with Nico Feld at Redwood FinTech while the laptop was offline. Next step is a SQL technical screen.",
        "--channel",
        "phone",
        "--json",
    ]
    completed = subprocess.run(command, check=True, capture_output=True, text=True)
    check("fact_id" in completed.stdout, "offline recruiter call was committed through the CLI")
    record_fact(
        db_path,
        {
            "opportunity_id": redwood_id,
            "fact_type": "comp",
            "value": "$74,000-$82,000",
            "said_by": "counterparty",
            "source_type": "call_log",
            "source_ref": "call-log:redwood:2026-12-18:comp",
            "said_at": "2026-12-18T18:12:00Z",
            "summary": "Nico Feld stated a range of $74,000-$82,000 on the call. This is not an offer.",
            "channel": "phone",
        },
    )
    offline = subprocess.run(
        [PYTHON, str(REPO / "db" / "sync.py"), "--db", str(db_path), "offline"],
        check=True,
        capture_output=True,
        text=True,
    )
    check("OFFLINE REMINDER" in offline.stdout, "offline reminder banner printed")
    check("unsynced updates queued" in offline.stdout, "offline reminder names the queued count")
    laptop = workspace / "sync" / "laptop_jobs.db"
    init_database(laptop)
    batch = workspace / "sync" / "batch.sql"
    prepare_batch(db_path, batch)
    check(batch.is_file() and batch.stat().st_size > 0, "sync batch landed on disk")
    report = apply_batch(db_path, laptop, batch)
    check("MATCH" in report and "MISMATCH" not in report, "apply printed matching row counts")
    acked = acknowledge(db_path, laptop)
    check("MATCH" in acked and "MISMATCH" not in acked, "ack printed matching row counts")
    status = subprocess.run(
        [PYTHON, str(REPO / "db" / "sync.py"), "--db", str(db_path), "status"],
        check=True,
        capture_output=True,
        text=True,
    )
    check(status.stdout.strip() == "PENDING 0", "ack cleared the pending queue")
    return report


def refuse_bad_facts(db_path: Path, opportunity_id: int) -> None:
    refused = subprocess.run(
        [
            PYTHON,
            str(REPO / "db" / "record_fact.py"),
            "--db",
            str(db_path),
            "--opportunity-id",
            str(opportunity_id),
            "--fact-type",
            "status",
            "--value",
            "applied",
            "--said-by",
            "unknown",
            "--source-type",
            "user_chat",
            "--source-ref",
            "should-not-write",
        ],
        capture_output=True,
        text=True,
    )
    check(refused.returncode == 2, "CLI refuses said_by=unknown")
    refused_offer = subprocess.run(
        [
            PYTHON,
            str(REPO / "db" / "record_fact.py"),
            "--db",
            str(db_path),
            "--opportunity-id",
            str(opportunity_id),
            "--fact-type",
            "offer",
            "--value",
            "$90,000",
            "--said-by",
            "counterparty",
            "--source-type",
            "call_log",
            "--source-ref",
            "call-without-email",
        ],
        capture_output=True,
        text=True,
    )
    check(refused_offer.returncode == 2, "CLI refuses a counterparty offer without an email source")
    try:
        record_fact(
            db_path,
            {
                "opportunity_id": opportunity_id,
                "fact_type": "interview",
                "value": "held",
                "said_by": "counterparty",
                "source_type": "email",
                "source_ref": "email:invite-only",
            },
        )
        raise SystemExit("DEMO FAILED: email invite was accepted as a held interview")
    except FactError:
        check(True, "email invite cannot be recorded as an interview that already happened")


def main() -> int:
    if WORKSPACE.exists():
        shutil.rmtree(WORKSPACE)
    config = {
        "full_name": "Jordan Morales",
        "city": "Austin",
        "state": "TX",
        "timezone": "America/Chicago",
        "phone": "512-555-0148",
        "linkedin_url": "https://linkedin.example/in/jordan-morales",
        "portfolio_url": "https://portfolio.example/jordan-morales",
        "primary_email": "jordan.morales@example.com",
        "fallback_email": "jordan.morales@example.org",
        "workspace_path": str(WORKSPACE),
        "archetype": "recent-grad",
        "target_roles": ["Entry-Level Data Analyst", "Junior Data Engineer", "Associate BI Developer"],
        "career_level": "New graduate",
        "comp_floor": 70000,
        "work_modes": ["hybrid", "onsite", "remote"],
        "geography": "Austin, TX hybrid or on-site, or United States remote",
        "exclusions": ["unpaid", "clearance required", "roles outside Austin or US remote"],
        "must_have_skills": ["SQL", "Python", "pandas"],
        "stretch_skills": ["Power BI"],
        "okr_targets": {"applications": 12, "networking_touches": 5, "prep_sessions": 2},
        "third_party_email": "careercenter@stateuniversity.example",
        "third_party_label": "State University career center",
        "voice": {"tone": "warm and specific", "avoid": ["synergy", "rockstar"]},
        "launch_search_wizard": True,
        "master_resume": str(DEMO / "fixtures" / "resume" / "Jordan_Morales_Resume.md"),
        "persona_answers": {
            "projects": "Transit capstone, ETL pipeline, civic dashboard.",
            "recommenders": "Professor Adele Okonkwo and Samira El-Sayed.",
            "activities": "Campus data club workshops and the Hill Country internship.",
        },
    }
    build_workspace(config, REPO, interactive=False)
    before = file_hashes(ARCHIVE_FIXTURES)
    archive = WORKSPACE / "career-archive"
    for source in ARCHIVE_FIXTURES.rglob("*"):
        if source.is_file():
            relative = source.relative_to(ARCHIVE_FIXTURES)
            copy_and_verify(source, archive / relative)
    write_docx(
        archive / "10-job-history" / "internship-summary.docx",
        [
            "Summer internship at Hill Country Civic Data",
            "Jordan Morales used SQL, Python, and pandas on the Friday reporting file.",
            "Samira El-Sayed reviewed the figures. The internship ran from 2025-06-02 to 2025-08-15.",
        ],
    )
    check(file_hashes(ARCHIVE_FIXTURES) == before, "fixture originals are unchanged after the copy")
    private_path = archive / "90-private" / "do-not-index.txt"
    private_hash = hashlib.sha256(private_path.read_bytes()).hexdigest()
    index_payload = index_archive(archive, WORKSPACE / "db" / "jobs.db", WORKSPACE)
    again = index_archive(archive, WORKSPACE / "db" / "jobs.db", WORKSPACE)
    check(hashlib.sha256(private_path.read_bytes()).hexdigest() == private_hash, "private file bytes did not change")
    check(file_hashes(ARCHIVE_FIXTURES) == before, "fixture originals are unchanged after indexing")
    check(all("90-private" not in document["path"] for document in index_payload["documents"]), "index skipped 90-private")
    check(any(document["extract_mode"] == "docx" for document in index_payload["documents"]), "docx text was extracted")
    blob = json.dumps(index_payload).lower()
    for skill in ("sql", "python", "pandas", "tableau", "power bi"):
        check(skill in blob, f"archive claims mention {skill}")
    conn = connect(WORKSPACE / "db" / "jobs.db")
    first_count = conn.execute("SELECT COUNT(*) FROM evidence").fetchone()[0]
    conn.close()
    check(first_count == sum(len(document["claims"]) for document in again["documents"]), "second index did not duplicate evidence")

    db_path = WORKSPACE / "db" / "jobs.db"
    conn = connect(db_path)
    evidence_paths = [row[0] for row in conn.execute("SELECT DISTINCT archive_path FROM evidence")]
    types = {row[0] for row in conn.execute("SELECT DISTINCT evidence_type FROM evidence")}
    conn.close()
    check(not any("90-private" in path for path in evidence_paths), "evidence table has no private-folder paths")
    for required in ("job_history", "education", "project", "paper", "recommendation", "certification", "portfolio", "award"):
        check(required in types, f"archive evidence includes {required}")

    opportunity_ids = seed_database(db_path)
    write_drafts(WORKSPACE, opportunity_ids)
    link_claims(db_path)
    search = run_search_setup(db_path, WORKSPACE)
    statuses = {row["test_status"] for row in search["queue"]}
    check({"passed", "failed", "blocked"} <= statuses, "queue keeps passed, failed, and blocked sources")
    enabled = [row for row in search["queue"] if row["enabled"] == 1]
    disabled = [row for row in search["queue"] if row["enabled"] == 0]
    check(all(row["last_run_at"] for row in enabled), "enabled queue rows were run")
    check(all(row["last_tested_at"] for row in search["queue"]), "every supplied source was test-fetched")
    check(all(row["notes"] for row in disabled), "failed and blocked sources kept notes")
    check(len([row for row in search["queue"] if row["supplied_by"] == "user"]) == 5, "five user-supplied URLs are in the queue")

    conn = connect(db_path)
    funnel = {scope: stage_rows(conn, scope) for scope in ("all", "user", "bot", "referral", "third_party")}
    targets = conn.execute("SELECT COUNT(*) FROM v_target_companies").fetchone()[0]
    local_rows = [dict(row) for row in conn.execute("SELECT * FROM v_local_warm_targets")]
    network_rows = [dict(row) for row in conn.execute("SELECT * FROM v_networking_activity")]
    pipeline = [dict(row) for row in conn.execute(
        "SELECT company, role, skills_fit, experience_fit, stage, priority_score, next_step, warm_contacts FROM v_active_pipeline ORDER BY priority_score DESC"
    )]
    apps_per_company = conn.execute(
        """
        SELECT c.name, COUNT(*) AS n
        FROM applications a
        JOIN opportunities o ON o.opportunity_id = a.opportunity_id
        JOIN companies c ON c.company_id = o.company_id
        GROUP BY c.name
        """
    ).fetchall()
    conn.close()
    check(funnel["all"] == {
        "discovered": 18, "applied": 14, "screen": 6, "interview": 3,
        "final": 2, "offer": 1, "rejected": 4, "ghosted": 2,
    }, "overall funnel is 18 → 14 → 6 → 3 → 2 → 1 with 4 rejections and 2 ghosted")
    check(funnel["referral"]["offer"] == 1 and funnel["referral"]["screen"] == 2, "referral source produced the offer")
    check(funnel["bot"]["ghosted"] == 2, "bot source accounts for both ghosted applications")
    check(funnel["third_party"]["rejected"] == 2, "third-party source accounts for two rejections")
    check(targets == 8, "eight target companies are visible in v_target_companies")
    check(sum(1 for row in local_rows if row["is_local"] == 1) >= 5, "at least five local companies")
    check(sum(1 for row in local_rows if row["has_warm_contact"] == 1) >= 4, "at least four warm-contact companies")
    check(all(row["careers_url"] and row["target_tier"] for row in local_rows), "local and warm companies have careers URLs and tiers")
    check(network_rows and network_rows[0]["paired_outreach_pct"] == 83.3, "paired outreach rate is 83.3 percent")
    check(network_rows[0]["overdue_followups"] == 2, "two follow-ups are overdue")
    check(sum(row["touches"] for row in network_rows) == 11, "eleven networking touches were logged")
    check(all(row["n"] <= 2 for row in apps_per_company), "no direct employer has more than two applications")
    check([row["company"] for row in pipeline[:5]] == [
        "Northstar Analytics",
        "Bluebonnet HealthTech",
        "Bluebonnet HealthTech",
        "Hill Country Civic Data",
        "Cedar Creek Logistics",
    ], "top five ranked roles match the fit formula")

    refuse_bad_facts(db_path, opportunity_ids["ns-jda"])
    provenance = subprocess.run(
        [PYTHON, str(REPO / "db" / "provenance_check.py"), "--db", str(db_path)],
        capture_output=True,
        text=True,
    )
    check(provenance.returncode == 0, "provenance check exits 0")
    check("Recent violations: 0." in provenance.stdout, "provenance report shows zero recent violations")
    audit_result = audit(db_path)
    check(not audit_result["recent"], "audit helper agrees there are no recent violations")

    sync_report = offline_and_sync(db_path, WORKSPACE, opportunity_ids["rw-abi"])
    provenance_after = subprocess.run(
        [PYTHON, str(REPO / "db" / "provenance_check.py"), "--db", str(db_path)],
        capture_output=True,
        text=True,
    )
    check(provenance_after.returncode == 0, "provenance check still exits 0 after the offline call")

    dashboard_path = DEMO / "dashboard.html"
    data = build_dashboard(db_path, dashboard_path, WORKSPACE / "profile.json")
    copy_and_verify(dashboard_path, WORKSPACE / "dashboard" / "index.html")
    page = dashboard_path.read_text(encoding="utf-8")
    check("<svg" in page and "fonts.googleapis" not in page and "<script src" not in page.lower(), "dashboard is self-contained HTML")
    summary = summarize(data)
    print(summary)

    showcase = {
        "funnel": funnel,
        "top5": pipeline[:5],
        "local_warm": [
            {
                "name": row["name"],
                "is_local": row["is_local"],
                "has_warm_contact": row["has_warm_contact"],
                "target_tier": row["target_tier"],
                "careers_url": row["careers_url"],
                "last_careers_check_at": row["last_careers_check_at"],
            }
            for row in local_rows
        ],
        "networking": {
            "touches": sum(row["touches"] for row in network_rows),
            "paired_outreach_pct": network_rows[0]["paired_outreach_pct"],
            "overdue_followups": network_rows[0]["overdue_followups"],
            "by_channel": [
                {"week_start": row["week_start"], "channel": row["channel"], "outcome": row["outcome"], "touches": row["touches"]}
                for row in network_rows
            ],
        },
        "traps": search["traps"],
        "locked_query": LOCKED_QUERY,
        "queue": [
            {
                "label": row["label"],
                "source_type": row["source_type"],
                "test_status": row["test_status"],
                "enabled": row["enabled"],
                "last_run_at": row["last_run_at"],
                "postings_found": row["postings_found"],
            }
            for row in search["queue"]
        ],
    }
    (DEMO / "showcase.json").write_text(json.dumps(showcase, indent=2) + "\n", encoding="utf-8")
    transcript = f"""# Search-setup transcript — Jordan Morales

Fictional demo. No applications were submitted during setup.

## Step 1 — Archive read

The index found SQL, Python, pandas, Tableau, and Power BI in the capstone, the ETL README, the civic dashboard, the coursework summary, and the internship note. Jordan confirmed healthcare analytics or civic analytics, Austin hybrid or on-site or United States remote, and a true level of one summer internship plus academic projects (about 0–1 years).

Title families: Data Analyst, Junior Data Engineer, BI Analyst, Analytics Associate, and new-grad rotational analyst programs.

## Step 2 — Calibration

Exploratory corpus: 25 fictional postings. Five early-career labels required 3–5 years and were flagged as level traps:

{chr(10).join('- ' + title for title in search['traps'])}

Jordan reviewed 10 postings. Six early-career matches were thumbs up. Three traps and one senior title were thumbs down. The locked query is:

```
{LOCKED_QUERY}
```

Level ceiling: 2 years. A second saved search covers junior data engineer titles.

## Step 2b — Source tests

Five user-supplied fixtures were test-fetched. Passing sources were enabled in search_queue. The blocked ATS page and the senior-only niche board stayed in the queue with notes and enabled = 0. Enabled rows were run on 2026-12-18.

## Step 3 — Targets and warm list

Eight target companies were saved with careers URLs, ATS board types, and program notes. Local companies and warm contacts were tagged with tiers A or B. The weekly networking target is 5 touches.
"""
    (DEMO / "wizard-transcript.md").write_text(transcript, encoding="utf-8")
    scaffold_all_archetypes()
    assert_no_hardcoded_seniority()
    print(sync_report)
    print("DEMO_OK")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (FactError, sqlite3.IntegrityError, subprocess.CalledProcessError) as exc:
        print(f"DEMO FAILED: {exc}", file=sys.stderr)
        if isinstance(exc, subprocess.CalledProcessError):
            print(exc.stdout or "", file=sys.stderr)
            print(exc.stderr or "", file=sys.stderr)
        sys.exit(1)
