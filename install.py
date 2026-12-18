"""Create a local job-search workspace from a profile archetype.

Interactive by default. Automated runs pass --non-interactive --config file.json.
Passwords are never written. The command tells the user to put credentials in a vault.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from archive.archive_indexer import index_archive, read_document  # noqa: E402
from dashboard.build_dashboard import build_dashboard  # noqa: E402
from db.schema_tools import connect, ensure_resume_evidence_type, init_database  # noqa: E402

CREDENTIALS_NOTE = (
    "Passwords, ATS logins, and government IDs belong in your platform vault "
    "(or another password manager). This profile file must never contain secrets."
)


def available_archetypes(repo_root: Path | None = None) -> list[str]:
    folder = (repo_root or ROOT) / "templates" / "folder-presets"
    return sorted(path.stem for path in folder.glob("*.json"))


def load_preset(archetype: str, repo_root: Path | None = None) -> dict:
    folder = (repo_root or ROOT) / "templates" / "folder-presets"
    path = folder / f"{archetype}.json"
    if not path.is_file():
        known = ", ".join(available_archetypes(repo_root))
        raise SystemExit(f"Unknown archetype '{archetype}'. Choose one of: {known}.")
    return json.loads(path.read_text(encoding="utf-8"))


def _dedupe_questions(items: list[dict]) -> list[dict]:
    seen = set()
    ordered = []
    for item in items:
        key = item.get("id") or item.get("prompt")
        if key in seen:
            continue
        seen.add(key)
        ordered.append(item)
    return ordered


def merge_presets(primary: dict, extras: list[dict]) -> dict:
    """Combine archetypes. The primary preset wins on goals, résumé order, and calibration."""
    merged = json.loads(json.dumps(primary))
    folders = list(primary.get("archive_subfolders") or [])
    folders.extend(primary.get("extra_archive_subfolders") or [])
    questions = list(primary.get("questionnaire") or [])
    search_questions = list(primary.get("search_setup_questions") or [])
    focus = list(primary.get("company_network_focus") or [])
    expected = list(primary.get("expected_evidence") or [])
    for extra in extras:
        for bucket_name in ("archive_subfolders", "extra_archive_subfolders"):
            for folder in extra.get(bucket_name) or []:
                if folder["name"] not in {item["name"] for item in folders}:
                    folders.append(folder)
        questions.extend(extra.get("questionnaire") or [])
        search_questions.extend(extra.get("search_setup_questions") or [])
        for item in extra.get("company_network_focus") or []:
            if item not in focus:
                focus.append(item)
        for item in extra.get("expected_evidence") or []:
            if item not in expected:
                expected.append(item)
    merged["archive_folders"] = folders
    merged["questionnaire"] = _dedupe_questions(questions)
    merged["search_setup_questions"] = _dedupe_questions(search_questions)
    merged["company_network_focus"] = focus
    merged["expected_evidence"] = expected
    merged["combined_from"] = [primary.get("id")] + [extra.get("id") for extra in extras]
    return merged


def preset_folders(preset: dict) -> list[dict]:
    if "archive_folders" in preset:
        return list(preset["archive_folders"])
    return list(preset.get("archive_subfolders") or []) + list(preset.get("extra_archive_subfolders") or [])


def copy_and_verify(source: Path, destination: Path) -> str:
    """Copy a file and refuse success unless the bytes landed at the destination."""
    destination.parent.mkdir(parents=True, exist_ok=True)
    before = hashlib.sha256(source.read_bytes()).hexdigest()
    shutil.copy2(source, destination)
    if not destination.is_file():
        raise SystemExit(f"Copy did not land at {destination}.")
    after_source = hashlib.sha256(source.read_bytes()).hexdigest()
    copied = hashlib.sha256(destination.read_bytes()).hexdigest()
    if before != after_source:
        raise SystemExit(f"Source changed while copying {source}.")
    if copied != before or destination.stat().st_size != source.stat().st_size:
        raise SystemExit(f"Copy verification failed for {destination}.")
    return copied


def ats_parse_check(path: Path) -> dict:
    text, mode = read_document(path)
    lowered = text.lower()
    return {
        "path": str(path),
        "extract_mode": mode,
        "has_email": "@" in text,
        "has_phone": any(char.isdigit() for char in text),
        "has_section_heading": any(
            token in lowered for token in ("education", "experience", "skills", "projects", "summary")
        ),
        "characters": len(text.strip()),
    }


def default_timezone() -> str:
    """Use the computer's zone. Do not invent UTC when the person has not answered."""
    local = datetime.now().astimezone().tzinfo
    key = getattr(local, "key", None)
    if key:
        return str(key)
    env = os.environ.get("TZ", "").strip()
    if env:
        return env
    name = datetime.now().astimezone().tzname()
    return name or ""


def normalize_url(value: object) -> str:
    text = str(value or "").strip()
    if not text:
        return ""
    if text.startswith("//"):
        return "https:" + text
    if "://" not in text:
        return "https://" + text.lstrip("/")
    return text


def _value(config: dict, key: str, default=None, required: bool = False, interactive: bool = False, label: str = ""):
    if key in config and config[key] not in (None, ""):
        return config[key]
    if not interactive:
        if default is not None or not required:
            return default
        raise SystemExit(f"Missing required config field '{key}'.")
    suffix = f" [{default}]" if default not in (None, "") else ""
    answer = input(f"{label or key}{suffix}: ").strip()
    if not answer:
        answer = default
    if required and not answer:
        raise SystemExit(f"{label or key} is required.")
    return answer


def _as_list(value) -> list:
    if value is None:
        return []
    if isinstance(value, list):
        return value
    return [part.strip() for part in str(value).split(",") if part.strip()]


def collect_answers(config: dict, preset: dict, interactive: bool) -> dict:
    identity = {
        "full_name": _value(config, "full_name", required=True, interactive=interactive, label="Full name"),
        "city": _value(config, "city", "", interactive=interactive, label="City"),
        "state": _value(config, "state", "", interactive=interactive, label="State or region"),
        "timezone": _value(config, "timezone", default_timezone(), interactive=interactive, label="Timezone"),
        "phone": _value(config, "phone", "", interactive=interactive, label="Phone"),
        "linkedin_url": normalize_url(_value(config, "linkedin_url", "", interactive=interactive, label="LinkedIn URL")),
        "portfolio_url": normalize_url(_value(config, "portfolio_url", "", interactive=interactive, label="Portfolio or Git URL")),
        "primary_email": _value(
            config, "primary_email", required=True, interactive=interactive, label="Primary email"
        ),
        "fallback_email": _value(config, "fallback_email", "", interactive=interactive, label="Fallback email"),
    }
    if not identity["fallback_email"]:
        identity["fallback_email"] = identity["primary_email"]
    answers = {
        "identity": identity,
        "workspace_path": _value(
            config, "workspace_path", required=True, interactive=interactive, label="Local workspace path"
        ),
        "target_roles": _as_list(
            _value(config, "target_roles", [], interactive=interactive, label="Target roles (comma separated)")
        ),
        "career_level": _value(config, "career_level", preset.get("label"), interactive=interactive, label="Career level label"),
        "must_have_skills": _as_list(config.get("must_have_skills")),
        "stretch_skills": _as_list(config.get("stretch_skills")),
        "work_modes": _as_list(config.get("work_modes") or config.get("work_mode")),
        "geography": config.get("geography") or "",
        "comp_floor": config.get("comp_floor"),
        "exclusions": _as_list(config.get("exclusions")),
        "voice": config.get("voice") or {"tone": "direct", "avoid": []},
        "third_party_email": config.get("third_party_email") or "",
        "third_party_label": config.get("third_party_label") or "",
        "launch_search_wizard": config.get("launch_search_wizard", preset.get("search_wizard_default", False)),
        "persona_answers": config.get("persona_answers") or {},
    }
    if interactive:
        for question in preset.get("questionnaire") or []:
            if question["id"] not in answers["persona_answers"]:
                answers["persona_answers"][question["id"]] = input(f"{question['prompt']}: ").strip()
    return answers


def refresh_weekly_okr_view(conn) -> None:
    """Existing databases keep the view created at first install. Replace it in place."""
    schema = (ROOT / "db" / "schema.sql").read_text(encoding="utf-8")
    start = schema.index("CREATE VIEW v_weekly_okr_progress AS")
    end = schema.index("CREATE VIEW v_evidence_gaps AS")
    conn.execute("DROP VIEW IF EXISTS v_weekly_okr_progress")
    conn.executescript(schema[start:end])


def sync_okr_targets(conn, okr_rows: list[dict]) -> None:
    """Keep jobs.db weekly targets aligned with the profile the dashboard reads."""
    wanted = {row["metric_key"]: row for row in okr_rows}
    existing = {
        row["metric_key"]: row["okr_id"]
        for row in conn.execute("SELECT okr_id, metric_key FROM okr_targets")
    }
    for key, row in wanted.items():
        values = (
            row["objective"],
            row["key_result"],
            row["weekly_target"],
            row.get("overall_target"),
            key,
        )
        if key in existing:
            conn.execute(
                """
                UPDATE okr_targets
                SET objective=?, key_result=?, weekly_target=?, overall_target=?, active=1
                WHERE metric_key = ?
                """,
                values,
            )
        else:
            conn.execute(
                """
                INSERT INTO okr_targets (objective, key_result, metric_key, weekly_target, overall_target, active)
                VALUES (?, ?, ?, ?, ?, 1)
                """,
                (
                    row["objective"],
                    row["key_result"],
                    key,
                    row["weekly_target"],
                    row.get("overall_target"),
                ),
            )
    for key in existing:
        if key not in wanted:
            conn.execute("UPDATE okr_targets SET active = 0 WHERE metric_key = ?", (key,))


def _okr_rows(preset: dict, config: dict) -> list[dict]:
    rows = [dict(item) for item in preset.get("okr_defaults") or []]
    override = config.get("okr_targets")
    if isinstance(override, dict):
        by_key = {item["metric_key"]: item for item in rows}
        for key, target in override.items():
            if key in by_key:
                by_key[key]["weekly_target"] = target
            else:
                rows.append(
                    {
                        "metric_key": key,
                        "objective": "Custom target",
                        "key_result": key.replace("_", " "),
                        "weekly_target": target,
                        "overall_target": None,
                    }
                )
    elif isinstance(override, list) and override:
        rows = [dict(item) for item in override]
    return rows


def _modules(preset: dict, config: dict) -> dict:
    modules = dict(preset.get("modules_default") or {})
    modules.update(config.get("modules") or {})
    return modules


def build_workspace(config: dict, repo_root: Path | None = None, interactive: bool = False) -> Path:
    repo_root = repo_root or ROOT
    archetype = config.get("archetype") or config.get("preset")
    if not archetype:
        raise SystemExit("archetype is required. Choose a folder preset name.")
    primary = load_preset(archetype, repo_root)
    extras = [load_preset(name, repo_root) for name in config.get("combine_archetypes") or []]
    preset = merge_presets(primary, extras)
    answers = collect_answers(config, preset, interactive)
    workspace = Path(answers["workspace_path"]).expanduser().resolve()
    default_map = json.loads((repo_root / "templates" / "workspace.default.json").read_text(encoding="utf-8"))
    folders = dict(default_map["folders"])
    folders.update(config.get("folders") or {})

    archive_rel = config.get("archive_path") or folders["career_archive"]
    folders["career_archive"] = archive_rel
    archive_folders = preset_folders(preset)
    renamed = config.get("archive_subfolders")
    if renamed:
        # A user-supplied list replaces names but keeps evidence types when the name still matches.
        known = {item["name"]: item for item in archive_folders}
        archive_folders = []
        for name in renamed:
            archive_folders.append(known.get(name) or {"name": name, "evidence_type": "other", "private": name == "90-private"})

    for relative in folders.values():
        (workspace / relative).mkdir(parents=True, exist_ok=True)
    private_names = []
    folder_types = {}
    for folder in archive_folders:
        (workspace / folders["career_archive"] / folder["name"]).mkdir(parents=True, exist_ok=True)
        if folder.get("private") or folder["name"] == "90-private":
            private_names.append(folder["name"])
        elif folder.get("evidence_type"):
            folder_types[folder["name"]] = folder["evidence_type"]

    modules = _modules(preset, config)
    workspace_doc = {
        "preset": preset.get("id"),
        "archetype": preset.get("id"),
        "archetype_label": preset.get("label"),
        "combined_archetypes": [extra.get("id") for extra in extras],
        "folders": folders,
        "archive_subfolders": [folder["name"] for folder in archive_folders],
        "archive_folder_types": folder_types,
        "private_folders": private_names or ["90-private"],
        "enabled_modules": sorted(name for name, on in modules.items() if on),
    }
    (workspace / "workspace.json").write_text(json.dumps(workspace_doc, indent=2) + "\n", encoding="utf-8")

    okr_rows = _okr_rows(preset, config)
    profile = {
        "archetype": preset.get("id"),
        "archetype_label": preset.get("label"),
        "combined_archetypes": workspace_doc["combined_archetypes"],
        "identity": answers["identity"],
        "target_roles": answers["target_roles"],
        "career_level": answers["career_level"],
        "must_have_skills": answers["must_have_skills"],
        "stretch_skills": answers["stretch_skills"],
        "work_modes": answers["work_modes"],
        "geography": answers["geography"],
        "comp_floor": answers["comp_floor"],
        "exclusions": answers["exclusions"],
        "voice": answers["voice"],
        "third_party": {
            "email": answers["third_party_email"],
            "label": answers["third_party_label"],
        },
        "okr_targets": okr_rows,
        "fit_weights": preset.get("fit_weights") or {"skills": 0.34, "experience": 0.33, "company": 0.33},
        "employer_application_cap": 2,
        "level_calibration": preset.get("level_calibration") or {},
        "resume_section_order": preset.get("resume_section_order") or [],
        "company_network_focus": preset.get("company_network_focus") or [],
        "dashboard_emphasis": preset.get("dashboard_emphasis") or [],
        "questionnaire": preset.get("questionnaire") or [],
        "search_setup_questions": preset.get("search_setup_questions") or [],
        "persona_answers": answers["persona_answers"],
        "modules_enabled": workspace_doc["enabled_modules"],
        "search_wizard_requested": bool(answers["launch_search_wizard"]),
        "credentials_note": CREDENTIALS_NOTE,
    }
    (workspace / "profile.json").write_text(json.dumps(profile, indent=2) + "\n", encoding="utf-8")

    rules_dir = workspace / folders["rules"]
    for rule_name in ("outlook-rules.ps1", "gmail-filters.xml"):
        source = repo_root / "rules" / rule_name
        if source.is_file():
            copy_and_verify(source, rules_dir / rule_name)

    for item in config.get("archive_files") or []:
        source = Path(item["source"])
        destination = workspace / folders["career_archive"] / item["subfolder"] / item.get("dest_name", source.name)
        copy_and_verify(source, destination)

    resume_report = None
    if config.get("master_resume"):
        source = Path(config["master_resume"])
        destination = workspace / folders["resumes_master"] / source.name
        copy_and_verify(source, destination)
        resume_report = ats_parse_check(destination)

    db_path = workspace / folders["db"] / "jobs.db"
    if db_path.exists() and not config.get("reset_database"):
        pass
    else:
        if db_path.exists():
            db_path.unlink()
        init_database(db_path)
    conn = connect(db_path)
    try:
        ensure_resume_evidence_type(conn)
        refresh_weekly_okr_view(conn)
        sync_okr_targets(conn, okr_rows)
        for evidence_type in preset.get("expected_evidence") or []:
            conn.execute(
                """
                INSERT OR IGNORE INTO archive_expectations (archetype, evidence_type, notes)
                VALUES (?, ?, ?)
                """,
                (
                    preset.get("id"),
                    evidence_type,
                    f"Expected for the {preset.get('label')} archetype until the archive has a file.",
                ),
            )
        conn.commit()
        integrity = conn.execute("PRAGMA integrity_check").fetchone()[0]
        tables = {row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        okr_count = conn.execute("SELECT COUNT(*) FROM okr_targets WHERE active = 1").fetchone()[0]
    finally:
        conn.close()
    if integrity != "ok":
        raise SystemExit("Database integrity check failed.")
    required = {"companies", "opportunities", "facts", "sync_queue", "okr_targets", "search_queue"}
    missing = required - tables
    if missing:
        raise SystemExit(f"Database is missing tables: {', '.join(sorted(missing))}.")
    if okr_count < 1:
        raise SystemExit("okr_targets was not seeded.")

    archive_root = workspace / folders["career_archive"]
    index_payload = index_archive(archive_root, db_path, workspace)
    dashboard_path = workspace / folders["dashboard"] / "index.html"
    build_dashboard(db_path, dashboard_path, workspace / "profile.json")
    if not dashboard_path.is_file():
        raise SystemExit(f"Dashboard did not land at {dashboard_path}.")

    claim_count = sum(len(document["claims"]) for document in index_payload["documents"])
    report = {
        "workspace": str(workspace),
        "archetype": preset.get("id"),
        "combined_archetypes": workspace_doc["combined_archetypes"],
        "archive_subfolders": workspace_doc["archive_subfolders"],
        "documents_indexed": index_payload["document_count"],
        "claims_indexed": claim_count,
        "search_wizard_requested": bool(answers["launch_search_wizard"]),
        "resume_check": resume_report,
        "credentials_note": CREDENTIALS_NOTE,
        "smoke": "ok",
    }
    (workspace / "setup-report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"Workspace ready at {workspace}")
    print(f"Archetype: {preset.get('label')} ({preset.get('id')})")
    print(f"Indexed documents: {index_payload['document_count']}; extracted claims: {claim_count}")
    print(CREDENTIALS_NOTE)
    if answers["launch_search_wizard"]:
        print("Search-setup wizard is on. Next: skills/search-setup-wizard.md. Nothing is submitted during setup.")
    else:
        print("Search-setup wizard is off for this preset. Turn it on in profile.json if you want the guided pass.")
    print("SMOKE_OK")
    return workspace


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Set up a local job-hunt-kit workspace.")
    parser.add_argument("--non-interactive", action="store_true")
    parser.add_argument("--config", default=None, help="JSON file of answers for a non-interactive run.")
    args = parser.parse_args(argv)
    config = {}
    if args.config:
        config = json.loads(Path(args.config).read_text(encoding="utf-8"))
    interactive = not args.non_interactive
    if interactive and not sys.stdin.isatty() and not args.config:
        print("Refusing an interactive install without a terminal. Pass --non-interactive --config.", file=sys.stderr)
        return 2
    try:
        build_workspace(config, ROOT, interactive=interactive and not args.non_interactive)
    except SystemExit as exc:
        if exc.code in (None, 0):
            return 0
        if isinstance(exc.code, int):
            return exc.code
        print(exc.code, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
