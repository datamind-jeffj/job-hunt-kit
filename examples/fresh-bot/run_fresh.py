#!/usr/bin/env python3
"""Run setup as a fresh bot with no prior user workspace.

The sample demo and any connected account stay unread. This process deletes
only the fresh workspace it owns, installs Casey Nguyen from blank-config.json,
and checks that the sample persona did not leak in.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sqlite3
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from db.record_fact import FactError, create_opportunity  # noqa: E402
from db.schema_tools import connect  # noqa: E402
from search.setup import flag_level_traps  # noqa: E402

CONFIG_PATH = ROOT / "examples" / "fresh-bot" / "blank-config.json"
DEFAULT_WORKSPACE = ROOT / "examples" / "fresh-bot" / "workspace"
DEMO_ROOT = ROOT / "examples" / "demo-recent-grad"

# Names and employers that belong to the committed sample, not to this run.
SAMPLE_MARKERS = (
    "Jordan Morales",
    "jordan.morales",
    "Northstar",
    "Bluebonnet",
    "Switchgrass",
    "Hill Country",
    "Cedar Creek",
)

NOTE_RELATIVE = "30-projects-and-papers/library-loan-notebook.md"
NOTE_BODY = (
    "# Library loan notebook\n\n"
    "- Casey Nguyen wrote a class notebook that uses SQL to count library loans.\n"
)
PRIVATE_RELATIVE = "90-private/spare-note.txt"
PRIVATE_BODY = "This spare note stays out of the index.\n"

POSTINGS = [
    {
        "title": "Entry-Level Data Analyst",
        "level_label": "entry-level",
        "required_experience_years": 5,
        "skills": ["SQL", "Python"],
    },
    {
        "title": "Junior Data Analyst",
        "level_label": "junior",
        "required_experience_years": 0,
        "skills": ["SQL", "Python"],
    },
    {
        "title": "Senior Data Analyst",
        "level_label": "senior",
        "required_experience_years": 6,
        "skills": ["SQL"],
    },
]


def check(condition: bool, message: str) -> None:
    if not condition:
        raise SystemExit(message)


def step(number: int, message: str) -> None:
    print(f"STEP {number}  {message}")


def assert_safe_workspace(workspace: Path) -> Path:
    resolved = workspace.expanduser().resolve()
    demo = DEMO_ROOT.resolve()
    blocked = {ROOT.resolve(), Path.home().resolve(), Path(resolved.anchor).resolve()}
    if resolved in blocked or resolved == demo or demo in resolved.parents or resolved in demo.parents:
        raise SystemExit(f"Refusing to reset {resolved}.")
    allowed = DEFAULT_WORKSPACE.resolve()
    inside_repo = resolved == ROOT.resolve() or ROOT.resolve() in resolved.parents
    if inside_repo and resolved != allowed:
        raise SystemExit(
            "Inside the repository, the fresh workspace must be examples/fresh-bot/workspace."
        )
    return resolved


def file_digest(path: Path) -> str | None:
    if not path.is_file():
        return None
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run_command(args: list[str]) -> subprocess.CompletedProcess[str]:
    print("+ " + " ".join(args))
    completed = subprocess.run(
        args,
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )
    if completed.stdout:
        print(completed.stdout, end="" if completed.stdout.endswith("\n") else "\n")
    if completed.returncode != 0:
        if completed.stderr:
            print(completed.stderr, file=sys.stderr, end="" if completed.stderr.endswith("\n") else "\n")
        raise SystemExit(f"Command failed ({completed.returncode}): {' '.join(args)}")
    return completed


def scan_workspace(workspace: Path) -> list[str]:
    problems = []
    for path in workspace.rglob("*"):
        if not path.is_file():
            continue
        if path.suffix.lower() not in {".json", ".md", ".html", ".txt", ".xml", ".ps1"}:
            continue
        if "90-private" in path.parts:
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        for marker in SAMPLE_MARKERS:
            if marker in text:
                problems.append(f"{path.relative_to(workspace)}: {marker}")
    return problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Set up a workspace with no prior user context.")
    parser.add_argument("--workspace", default=str(DEFAULT_WORKSPACE))
    args = parser.parse_args(argv)
    workspace = assert_safe_workspace(Path(args.workspace))
    demo_db = DEMO_ROOT / "workspace" / "db" / "jobs.db"
    demo_before = file_digest(demo_db)

    step(1, "Ignore mail, calendar, vault, prior chat, and the sample demo.")
    print("Account tools stay unused. The sample demo database is not opened.")

    step(2, f"Reset the fresh workspace at {workspace}.")
    if workspace.exists():
        shutil.rmtree(workspace)
    workspace.mkdir(parents=True, exist_ok=True)

    step(3, "Install from examples/fresh-bot/blank-config.json.")
    config = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    config["workspace_path"] = str(workspace)
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as handle:
        json.dump(config, handle)
        config_file = Path(handle.name)
    try:
        installed = run_command(
            [sys.executable, "install.py", "--non-interactive", "--config", str(config_file)]
        )
    finally:
        config_file.unlink(missing_ok=True)
    check("SMOKE_OK" in installed.stdout, "Install did not print SMOKE_OK.")

    profile_path = workspace / "profile.json"
    profile = json.loads(profile_path.read_text(encoding="utf-8"))
    check(profile["identity"]["full_name"] == "Casey Nguyen", "Profile name was not Casey Nguyen.")
    check(profile["identity"]["primary_email"] == "casey.nguyen@example.com", "Profile email changed.")
    check(profile["search_wizard_requested"] is True, "Recent-grad preset did not request the search wizard.")
    check("password" not in profile, "Profile contains a password field.")
    check("never contain secrets" in profile["credentials_note"], "Credentials note missing.")
    check((workspace / "db" / "jobs.db").is_file(), "jobs.db missing.")

    step(4, "Add one project note and one private file, then index the archive.")
    archive = workspace / "career-archive"
    note_path = archive / NOTE_RELATIVE
    private_path = archive / PRIVATE_RELATIVE
    note_path.parent.mkdir(parents=True, exist_ok=True)
    private_path.parent.mkdir(parents=True, exist_ok=True)
    note_path.write_text(NOTE_BODY, encoding="utf-8")
    private_path.write_text(PRIVATE_BODY, encoding="utf-8")
    db_path = workspace / "db" / "jobs.db"
    run_command(
        [
            sys.executable,
            "archive/archive_indexer.py",
            "--archive",
            str(archive),
            "--db",
            str(db_path),
            "--workspace",
            str(workspace),
        ]
    )
    index = json.loads((archive / "archive-index.json").read_text(encoding="utf-8"))
    indexed_paths = [item["path"] for item in index["documents"]]
    check(NOTE_RELATIVE in indexed_paths, "Project note was not indexed.")
    check(all("90-private" not in path for path in indexed_paths), "Private folder was indexed.")
    check(PRIVATE_BODY.strip() not in json.dumps(index), "Private text leaked into the index.")
    check(private_path.read_text(encoding="utf-8") == PRIVATE_BODY, "Private original was modified.")

    step(5, "Confirm the sample persona is absent from the new workspace.")
    leaked = scan_workspace(workspace)
    check(not leaked, "Sample data leaked into the fresh workspace: " + "; ".join(leaked))

    step(6, "Record one sourced discovery for Lantern Library Cooperative.")
    conn = connect(db_path)
    try:
        company_id = int(
            conn.execute(
                """
                INSERT INTO companies (
                    name, hq, website, careers_url, is_target, is_local, target_tier
                ) VALUES (?, ?, ?, ?, 1, 1, 'B')
                """,
                (
                    "Lantern Library Cooperative",
                    "Boise, ID",
                    "https://lanternlibrary.example",
                    "https://careers.example/lantern-library",
                ),
            ).lastrowid
        )
        conn.commit()
    finally:
        conn.close()
    created = create_opportunity(
        db_path,
        {
            "company_id": company_id,
            "title": "Junior Data Analyst",
            "location": "Boise, ID",
            "work_mode": "hybrid",
            "discovery_source": "user",
            "skills_fit": 4,
            "experience_fit": 3,
            "overall_fit": 4,
        },
        {
            "fact_type": "status",
            "value": "discovered",
            "said_by": "user",
            "source_type": "user_chat",
            "source_ref": "note:fresh-setup:lantern-jda",
            "recorded_by": "bot",
            "summary": "Casey Nguyen asked to save this role during fresh setup.",
        },
    )
    check(created["status"] == "discovered", "Opening status was not discovered.")
    conn = connect(db_path)
    try:
        names = [row[0] for row in conn.execute("SELECT name FROM companies ORDER BY name")]
        fact = conn.execute(
            "SELECT said_by, source_type, source_ref FROM facts WHERE fact_id = ?",
            (created["fact_id"],),
        ).fetchone()
    finally:
        conn.close()
    check(names == ["Lantern Library Cooperative"], f"Unexpected companies: {names}")
    check(tuple(fact) == ("user", "user_chat", "note:fresh-setup:lantern-jda"), "Fact provenance changed.")

    step(7, "Run provenance_check on the fresh database.")
    provenance = run_command([sys.executable, "db/provenance_check.py", "--db", str(db_path)])
    check("Recent violations: 0." in provenance.stdout, "Fresh database has a provenance violation.")

    step(8, "Flag level traps from the workspace profile, not a hardcoded ceiling.")
    calibration = profile["level_calibration"]
    check(calibration.get("experience_ceiling_years") is not None, "Profile has no experience ceiling.")
    traps = flag_level_traps(POSTINGS, calibration)
    trap_titles = [item["title"] for item in traps]
    check(trap_titles == ["Entry-Level Data Analyst"], f"Unexpected traps: {trap_titles}")

    step(9, "Build the dashboard and confirm it names only this seeker.")
    dashboard_path = workspace / "dashboard" / "index.html"
    run_command(
        [
            sys.executable,
            "dashboard/build_dashboard.py",
            "--db",
            str(db_path),
            "--out",
            str(dashboard_path),
            "--profile",
            str(profile_path),
        ]
    )
    page = dashboard_path.read_text(encoding="utf-8")
    check("Casey Nguyen" in page, "Dashboard omitted Casey Nguyen.")
    check("Jordan Morales" not in page, "Dashboard included the sample persona.")
    check("fonts.googleapis" not in page and "cdnjs" not in page, "Dashboard requested a CDN.")
    check("<script src=" not in page.lower(), "Dashboard loaded an external script.")
    check(file_digest(demo_db) == demo_before, "The sample demo database changed during fresh setup.")

    leaked = scan_workspace(workspace)
    check(not leaked, "Sample data leaked after the dashboard build: " + "; ".join(leaked))
    print(f"DASHBOARD {dashboard_path}")
    print("FRESH_OK")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (sqlite3.IntegrityError, OSError, FactError) as exc:
        print(str(exc), file=sys.stderr)
        sys.exit(1)
