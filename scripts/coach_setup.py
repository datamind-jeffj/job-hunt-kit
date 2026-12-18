#!/usr/bin/env python3
"""Build a real job-search workspace after the user names a folder.

The coach bot runs these commands. The user does not need git.
Passwords are refused. The vault list stores site, username, and vault
item name only.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from archive.archive_indexer import index_archive, looks_like_resume, read_document  # noqa: E402
from dashboard.build_dashboard import build_dashboard  # noqa: E402
from install import ats_parse_check, build_workspace  # noqa: E402

PENDING_NAME = "Setup in progress"
PENDING_EMAIL = "pending@example.com"
SECRET_KEYS = {"password", "passwd", "secret", "token", "passphrase", "api_key"}
DEMO_MARKERS = ("Jordan Morales", "Casey Nguyen", "Northstar Analytics", "Lantern Library Cooperative")
VAULT_HEADER = """# Job-site logins

Passwords live in the Vault. This file lists the accounts only.
Do not write a password, recovery code, or government ID here.

| Site | Username | Vault item | Status |
| --- | --- | --- | --- |
"""


def fail(message: str) -> None:
    raise SystemExit(message)


def workspace_path(raw: str) -> Path:
    path = Path(raw).expanduser().resolve()
    blocked = {ROOT.resolve(), Path.home().resolve(), Path(path.anchor).resolve()}
    if path in blocked:
        fail(f"Refusing to use {path} as the job folder.")
    demo = (ROOT / "examples" / "demo-recent-grad").resolve()
    fresh = (ROOT / "examples" / "fresh-bot").resolve()
    if path == demo or demo in path.parents or path == fresh or fresh in path.parents:
        fail("Refusing to build a real search inside the sample folders.")
    return path


def reject_secrets(payload: object, trail: str = "answers") -> None:
    if isinstance(payload, dict):
        for key, value in payload.items():
            if str(key).lower() in SECRET_KEYS:
                fail(f"{trail}.{key} is a secret. Store it in the Vault, not in a file.")
            reject_secrets(value, f"{trail}.{key}")
    elif isinstance(payload, list):
        for index, value in enumerate(payload):
            reject_secrets(value, f"{trail}[{index}]")


def answers_path(workspace: Path) -> Path:
    return workspace / "setup-answers.json"


def load_answers(workspace: Path) -> dict:
    path = answers_path(workspace)
    if not path.is_file():
        return {}
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        fail("setup-answers.json must be an object.")
    reject_secrets(data)
    return data


def save_answers(workspace: Path, answers: dict) -> None:
    reject_secrets(answers)
    answers_path(workspace).write_text(json.dumps(answers, indent=2) + "\n", encoding="utf-8")


def vault_path(workspace: Path) -> Path:
    return workspace / "vault-logins.md"


def ensure_vault_list(workspace: Path) -> Path:
    path = vault_path(workspace)
    if not path.is_file():
        path.write_text(VAULT_HEADER, encoding="utf-8")
    text = path.read_text(encoding="utf-8")
    lowered = text.lower()
    if "password:" in lowered or "| password |" in lowered:
        fail("vault-logins.md must not contain a password column or a password line.")
    return path


def rebuild(workspace: Path) -> None:
    db_path = workspace / "db" / "jobs.db"
    profile = workspace / "profile.json"
    dashboard = workspace / "dashboard" / "index.html"
    index_archive(workspace / "career-archive", db_path, workspace)
    build_dashboard(db_path, dashboard, profile)
    if not dashboard.is_file():
        fail(f"Dashboard did not land at {dashboard}.")


def kit_checkouts(workspace: Path) -> list[Path]:
    found = []
    for path in [workspace, *workspace.iterdir()] if workspace.is_dir() else []:
        if path.is_dir() and (path / "install.py").is_file() and (path / "scripts" / "coach_setup.py").is_file():
            found.append(path.resolve())
    return found


def scan_demo_leak(workspace: Path) -> None:
    skip = kit_checkouts(workspace)
    for path in workspace.rglob("*"):
        if not path.is_file() or path.suffix.lower() not in {".json", ".md", ".html", ".txt"}:
            continue
        resolved = path.resolve()
        if any(resolved == root or root in resolved.parents for root in skip):
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        for marker in DEMO_MARKERS:
            if marker in text:
                fail(f"Sample data leaked into {path.name}: {marker}")


def suggest_identity(text: str) -> dict:
    suggestion = {}
    email = re_search_email(text)
    if email:
        suggestion["primary_email"] = email
    linkedin = re_search_linkedin(text)
    if linkedin:
        suggestion["linkedin_url"] = linkedin
    for raw in text.splitlines():
        line = re_clean(raw)
        if not line or "@" in line or any(char.isdigit() for char in line):
            continue
        words = line.split()
        if 2 <= len(words) <= 4 and len(line) <= 60 and all(word[:1].isalpha() for word in words):
            suggestion["full_name"] = line
            break
    return suggestion


def re_clean(value: str) -> str:
    return " ".join(value.replace("\u00a0", " ").split())


def re_search_email(text: str) -> str:
    import re

    match = re.search(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", text)
    return match.group(0) if match else ""


def re_search_linkedin(text: str) -> str:
    import re

    match = re.search(r"(?:https?://)?(?:www\.)?linkedin\.com/in/[A-Za-z0-9_-]+/?", text, flags=re.IGNORECASE)
    if not match:
        return ""
    from install import normalize_url

    return normalize_url(match.group(0))


def route_archive_resumes(workspace: Path) -> None:
    """Move résumé files out of 00-inbox and into career-archive/05-resumes."""
    archive = workspace / "career-archive"
    inbox = archive / "00-inbox"
    destination_dir = archive / "05-resumes"
    destination_dir.mkdir(parents=True, exist_ok=True)
    if not inbox.is_dir():
        return
    for path in list(inbox.rglob("*")):
        if not path.is_file() or not looks_like_resume(path):
            continue
        destination = destination_dir / path.name
        if destination.exists() and destination.resolve() != path.resolve():
            if same_file_bytes(destination, path):
                path.unlink()
                continue
            stem = destination.stem
            suffix = destination.suffix
            n = 2
            while destination.exists():
                destination = destination.with_name(f"{stem}-{n}{suffix}")
                n += 1
                if destination.exists() and same_file_bytes(destination, path):
                    path.unlink()
                    destination = None
                    break
        if destination is not None and destination.resolve() != path.resolve():
            shutil.copy2(path, destination)
            if destination.stat().st_size != path.stat().st_size:
                fail(f"Resume archive copy size mismatch for {path.name}.")
            path.unlink()


def promote_resume(workspace: Path) -> dict | None:
    master = workspace / "resumes" / "master"
    master.mkdir(parents=True, exist_ok=True)
    existing = [path for path in master.iterdir() if path.is_file()]
    if existing:
        return ats_parse_check(existing[0])
    candidates = []
    for folder in (
        workspace / "inbox",
        workspace / "career-archive" / "00-inbox",
        workspace / "career-archive" / "05-resumes",
    ):
        if folder.is_dir():
            candidates.extend(path for path in folder.rglob("*") if path.is_file() and looks_like_resume(path))
    if not candidates:
        return None
    source = sorted(candidates, key=lambda path: path.name.lower())[0]
    destination = master / source.name
    shutil.copy2(source, destination)
    if destination.stat().st_size != source.stat().st_size:
        fail(f"Resume copy size mismatch for {source.name}.")
    return ats_parse_check(destination)


def apply_resume_suggestion(workspace: Path) -> None:
    master = workspace / "resumes" / "master"
    files = [path for path in master.iterdir() if path.is_file()] if master.is_dir() else []
    if not files:
        return
    text, _mode = read_document(files[0])
    suggestion = suggest_identity(text)
    if not suggestion:
        return
    profile_path = workspace / "profile.json"
    profile = json.loads(profile_path.read_text(encoding="utf-8"))
    identity = profile.setdefault("identity", {})
    changed = False
    if suggestion.get("full_name") and identity.get("full_name") in {None, "", PENDING_NAME, "Pending interview"}:
        identity["full_name"] = suggestion["full_name"]
        changed = True
    if suggestion.get("primary_email") and identity.get("primary_email") in {None, "", PENDING_EMAIL}:
        identity["primary_email"] = suggestion["primary_email"]
        if not identity.get("fallback_email") or identity.get("fallback_email") == PENDING_EMAIL:
            identity["fallback_email"] = suggestion["primary_email"]
        changed = True
    if suggestion.get("linkedin_url") and not identity.get("linkedin_url"):
        identity["linkedin_url"] = suggestion["linkedin_url"]
        changed = True
    if changed:
        profile["identity_unconfirmed"] = True
        profile_path.write_text(json.dumps(profile, indent=2) + "\n", encoding="utf-8")


def write_report(workspace: Path, resume_report: dict | None) -> None:
    index_path = workspace / "career-archive" / "archive-index.json"
    documents = 0
    claims = 0
    if index_path.is_file():
        payload = json.loads(index_path.read_text(encoding="utf-8"))
        documents = int(payload.get("document_count") or 0)
        claims = sum(len(item.get("claims") or []) for item in payload.get("documents") or [])
    profile = json.loads((workspace / "profile.json").read_text(encoding="utf-8"))
    report = {
        "workspace": str(workspace),
        "archetype": profile.get("archetype"),
        "documents_indexed": documents,
        "claims_indexed": claims,
        "resume_check": resume_report,
        "identity_unconfirmed": bool(profile.get("identity_unconfirmed")),
        "smoke": "ok",
    }
    (workspace / "setup-report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


def cmd_check() -> int:
    if sys.version_info < (3, 10):
        fail("Python 3.10 or newer is required.")
    print(f"PYTHON_OK {sys.version_info.major}.{sys.version_info.minor}")
    print(f"KIT {ROOT}")
    return 0


def cmd_init(workspace: Path) -> int:
    workspace.mkdir(parents=True, exist_ok=True)
    (workspace / "inbox").mkdir(exist_ok=True)
    answers = load_answers(workspace)
    config = {
        "full_name": answers.get("full_name") or PENDING_NAME,
        "primary_email": answers.get("primary_email") or PENDING_EMAIL,
        "workspace_path": str(workspace),
        "archetype": answers.get("archetype") or "custom",
        "launch_search_wizard": False,
    }
    for key in (
        "city",
        "state",
        "phone",
        "linkedin_url",
        "target_roles",
        "career_level",
        "comp_floor",
        "work_modes",
        "geography",
        "must_have_skills",
        "voice",
    ):
        if key in answers:
            config[key] = answers[key]
    build_workspace(config, ROOT, interactive=False)
    ensure_vault_list(workspace)
    write_report(workspace, None)
    scan_demo_leak(workspace)
    print(f"WORKSPACE {workspace}")
    print(f"DASHBOARD {workspace / 'dashboard' / 'index.html'}")
    print(f"INBOX {workspace / 'inbox'}")
    print(f"VAULT_LIST {vault_path(workspace)}")
    print("INIT_OK")
    return 0


def user_files(source: Path, workspace: Path) -> list[Path]:
    if source.is_file():
        return [source]
    skip_roots = kit_checkouts(workspace)
    owned = {
        "db",
        "career-archive",
        "dashboard",
        "inbox",
        "prep",
        "resumes",
        "rules",
        "searches",
        "sync",
    }
    files = []
    if source.resolve() == workspace.resolve():
        candidates = [path for path in source.iterdir() if path.is_file()]
    else:
        candidates = [path for path in source.rglob("*") if path.is_file()]
    for path in candidates:
        resolved = path.resolve()
        if any(resolved == root or root in resolved.parents for root in skip_roots):
            continue
        if source.resolve() == workspace.resolve() and path.name in owned:
            continue
        files.append(path)
    return files


def file_digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def same_file_bytes(left: Path, right: Path) -> bool:
    return left.stat().st_size == right.stat().st_size and file_digest(left) == file_digest(right)


def drop_identical_numbered_copies(folder: Path) -> None:
    """Remove stem-2 copies that match the original file byte for byte."""
    if not folder.is_dir():
        return
    for path in list(folder.rglob("*")):
        if not path.is_file():
            continue
        stem = path.stem
        if "-" not in stem:
            continue
        base, _, number = stem.rpartition("-")
        if not number.isdigit() or int(number) < 2 or not base:
            continue
        original = path.with_name(base + path.suffix)
        if original.is_file() and same_file_bytes(original, path):
            path.unlink()


def copy_into_inbox(source: Path, inbox: Path, workspace: Path) -> int:
    if not source.exists():
        fail(f"Nothing to ingest at {source}.")
    copied = 0
    files = user_files(source, workspace)
    for path in files:
        if path.name.startswith("."):
            continue
        relative = path.name if source.is_file() or source.resolve() == workspace.resolve() else path.relative_to(source)
        destination = inbox / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        if destination.exists() and same_file_bytes(destination, path):
            copied += 1
            continue
        if destination.exists():
            stem = destination.stem
            suffix = destination.suffix
            n = 2
            while destination.exists():
                destination = destination.with_name(f"{stem}-{n}{suffix}")
                n += 1
                if destination.exists() and same_file_bytes(destination, path):
                    break
            if destination.exists() and same_file_bytes(destination, path):
                copied += 1
                continue
        shutil.copy2(path, destination)
        if destination.stat().st_size != path.stat().st_size:
            fail(f"Copy size mismatch for {path.name}.")
        copied += 1
    return copied


def cmd_ingest(workspace: Path, source: Path) -> int:
    if not (workspace / "db" / "jobs.db").is_file():
        fail("Run init before ingest.")
    inbox = workspace / "inbox"
    inbox.mkdir(exist_ok=True)
    source = source.expanduser().resolve()
    if source == inbox.resolve():
        copied = sum(1 for path in inbox.rglob("*") if path.is_file())
    else:
        copied = copy_into_inbox(source, inbox, workspace)
    drop_identical_numbered_copies(inbox)
    archive_inbox = workspace / "career-archive" / "00-inbox"
    archive_inbox.mkdir(parents=True, exist_ok=True)
    for path in inbox.rglob("*"):
        if not path.is_file():
            continue
        destination = archive_inbox / path.relative_to(inbox)
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, destination)
        if destination.stat().st_size != path.stat().st_size:
            fail(f"Archive copy size mismatch for {path.name}.")
    route_archive_resumes(workspace)
    drop_identical_numbered_copies(inbox)
    drop_identical_numbered_copies(archive_inbox)
    drop_identical_numbered_copies(workspace / "career-archive" / "05-resumes")
    resume_report = promote_resume(workspace)
    apply_resume_suggestion(workspace)
    rebuild(workspace)
    write_report(workspace, resume_report)
    scan_demo_leak(workspace)
    print(f"INGESTED {copied}")
    if resume_report:
        print(f"MASTER_RESUME {resume_report['path']}")
    print("INGEST_OK")
    return 0


def cmd_apply(workspace: Path, answers_file: Path) -> int:
    incoming = json.loads(answers_file.read_text(encoding="utf-8"))
    if not isinstance(incoming, dict):
        fail("Answers file must be a JSON object.")
    reject_secrets(incoming)
    merged = load_answers(workspace)
    merged.update(incoming)
    profile_path = workspace / "profile.json"
    if profile_path.is_file() and "target_roles" not in incoming:
        existing = json.loads(profile_path.read_text(encoding="utf-8"))
        if "target_roles" not in merged and existing.get("target_roles"):
            merged["target_roles"] = existing["target_roles"]
    save_answers(workspace, merged)
    if not merged.get("full_name") or not merged.get("primary_email"):
        print("ANSWERS_SAVED")
        print("Need full_name and primary_email before the profile is final.")
        return 0
    config = dict(merged)
    config["workspace_path"] = str(workspace)
    config.setdefault("archetype", "custom")
    build_workspace(config, ROOT, interactive=False)
    ensure_vault_list(workspace)
    rebuild(workspace)
    profile = json.loads((workspace / "profile.json").read_text(encoding="utf-8"))
    profile.pop("identity_unconfirmed", None)
    (workspace / "profile.json").write_text(json.dumps(profile, indent=2) + "\n", encoding="utf-8")
    write_report(workspace, promote_resume(workspace))
    scan_demo_leak(workspace)
    if "password" in profile:
        fail("profile.json contains a password field.")
    print(f"PROFILE {profile['identity']['full_name']}")
    roles = profile.get("target_roles") or []
    print("TARGET_ROLES " + (", ".join(roles) if roles else "(none)"))
    print("ANSWERS_OK")
    return 0


def cmd_vault(workspace: Path, site: str, username: str, vault_item: str, status: str) -> int:
    if not site.strip() or not username.strip() or not vault_item.strip():
        fail("Site, username, and vault item are required.")
    blob = " ".join([site, username, vault_item, status]).lower()
    if "password" in blob or "passwd" in blob:
        fail("Do not put a password in the vault list.")
    path = ensure_vault_list(workspace)
    row = f"| {site.strip()} | {username.strip()} | {vault_item.strip()} | {status.strip() or 'stored'} |"
    text = path.read_text(encoding="utf-8")
    if row in text:
        print("VAULT_ROW_EXISTS")
        return 0
    path.write_text(text.rstrip() + "\n" + row + "\n", encoding="utf-8")
    ensure_vault_list(workspace)
    print(f"VAULT_LIST {path}")
    print("VAULT_OK")
    return 0


def cmd_status(workspace: Path) -> int:
    profile_path = workspace / "profile.json"
    if not profile_path.is_file():
        fail("This folder has not been initialized.")
    profile = json.loads(profile_path.read_text(encoding="utf-8"))
    name = (profile.get("identity") or {}).get("full_name") or ""
    stage = "interview" if profile.get("identity_unconfirmed") or name in {PENDING_NAME, "Pending interview"} else "ready"
    print(f"STAGE {stage}")
    print(f"NAME {name}")
    roles = profile.get("target_roles") or []
    print("TARGET_ROLES " + (", ".join(roles) if roles else "(none)"))
    print(f"DASHBOARD {workspace / 'dashboard' / 'index.html'}")
    print(f"VAULT_LIST {vault_path(workspace)}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Coach setup for a real job-search folder.")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("check")
    init = sub.add_parser("init")
    init.add_argument("--workspace", required=True)
    ingest = sub.add_parser("ingest")
    ingest.add_argument("--workspace", required=True)
    ingest.add_argument("--source", required=True)
    apply_cmd = sub.add_parser("apply-answers")
    apply_cmd.add_argument("--workspace", required=True)
    apply_cmd.add_argument("--answers", required=True)
    vault = sub.add_parser("vault-record")
    vault.add_argument("--workspace", required=True)
    vault.add_argument("--site", required=True)
    vault.add_argument("--username", required=True)
    vault.add_argument("--vault-item", required=True)
    vault.add_argument("--status", default="stored")
    status = sub.add_parser("status")
    status.add_argument("--workspace", required=True)
    args = parser.parse_args(argv)
    if args.command == "check":
        return cmd_check()
    workspace = workspace_path(args.workspace)
    if args.command == "init":
        return cmd_init(workspace)
    if args.command == "ingest":
        return cmd_ingest(workspace, Path(args.source))
    if args.command == "apply-answers":
        return cmd_apply(workspace, Path(args.answers))
    if args.command == "vault-record":
        return cmd_vault(workspace, args.site, args.username, args.vault_item, args.status)
    if args.command == "status":
        return cmd_status(workspace)
    fail(f"Unknown command {args.command}")
    return 1


if __name__ == "__main__":
    sys.exit(main())
