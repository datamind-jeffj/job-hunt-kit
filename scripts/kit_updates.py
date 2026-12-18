#!/usr/bin/env python3
"""Check the public kit for updates and install them into the kit folder.

The job folder is never replaced. A zip install is refreshed from the
published main branch. A clean main checkout is fast-forwarded. The
check runs at most once a day unless --force is set.
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
import zipfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _owner() -> str:
    return "".join(("data", "mind-", "je", "ffj"))


SOURCE_URL = "https://github.com/" + _owner() + "/job-hunt-kit"
COMMITS_URL = "https://api.github.com/repos/" + _owner() + "/job-hunt-kit/commits/main"
ZIP_URL = SOURCE_URL + "/archive/refs/heads/main.zip"
STAMP_NAME = ".kit-source.json"
CHECK_EVERY = timedelta(hours=24)
USER_AGENT = "job-hunt-kit-updates"


def fail(message: str) -> None:
    raise SystemExit(message)


def now() -> datetime:
    return datetime.now(timezone.utc)


def stamp_path(kit: Path) -> Path:
    return kit / STAMP_NAME


def load_stamp(kit: Path) -> dict:
    path = stamp_path(kit)
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {}
    return data if isinstance(data, dict) else {}


def save_stamp(kit: Path, stamp: dict) -> None:
    stamp_path(kit).write_text(json.dumps(stamp, indent=2) + "\n", encoding="utf-8")


def kit_root(raw: str | None) -> Path:
    kit = Path(raw).expanduser().resolve() if raw else ROOT
    if not (kit / "install.py").is_file() or not (kit / "scripts" / "coach_setup.py").is_file():
        fail(f"{kit} is not the kit folder.")
    if (kit / "profile.json").is_file() and (kit / "db" / "jobs.db").is_file():
        fail("Refusing to update a job folder. Point --kit at the kit checkout.")
    blocked = {Path.home().resolve(), Path(kit.anchor).resolve()}
    if kit in blocked:
        fail(f"Refusing to update {kit}.")
    return kit


def parse_time(value: str) -> datetime | None:
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed


def check_due(stamp: dict, force: bool) -> bool:
    if force:
        return True
    checked = parse_time(str(stamp.get("checked_at") or ""))
    if checked is None:
        return True
    return now() - checked >= CHECK_EVERY


def fetch_remote_sha(override: str | None) -> str:
    if override:
        return override.strip()
    request = urllib.request.Request(COMMITS_URL, headers={"User-Agent": USER_AGENT, "Accept": "application/vnd.github+json"})
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
        fail(f"CHECK_OFFLINE {exc}")
    sha = str(payload.get("sha") or "").strip()
    if len(sha) < 7:
        fail("CHECK_OFFLINE remote revision was missing.")
    return sha


def git_output(kit: Path, args: list[str]) -> str | None:
    if not (kit / ".git").exists():
        return None
    completed = subprocess.run(
        ["git", *args],
        cwd=kit,
        text=True,
        capture_output=True,
        check=False,
    )
    if completed.returncode != 0:
        return None
    return completed.stdout.strip()


def local_sha(kit: Path, stamp: dict) -> str:
    git_sha = git_output(kit, ["rev-parse", "HEAD"])
    if git_sha:
        return git_sha
    return str(stamp.get("sha") or "").strip()


def download_zip(destination: Path, zip_path: str | None) -> None:
    if zip_path:
        source = Path(zip_path)
        if not source.is_file():
            fail(f"Zip not found at {source}.")
        shutil.copy2(source, destination)
        return
    request = urllib.request.Request(ZIP_URL, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(request, timeout=60) as response, destination.open("wb") as handle:
            shutil.copyfileobj(response, handle)
    except (urllib.error.URLError, TimeoutError) as exc:
        fail(f"UPDATE_FAILED {exc}")
    if not destination.is_file() or destination.stat().st_size < 100:
        fail("UPDATE_FAILED the download was empty.")


def extracted_kit(temp_root: Path) -> Path:
    children = [path for path in temp_root.iterdir() if path.is_dir()]
    if len(children) == 1 and (children[0] / "install.py").is_file():
        return children[0]
    if (temp_root / "install.py").is_file():
        return temp_root
    fail("UPDATE_FAILED the download did not contain the kit.")
    raise AssertionError


def published_files(root: Path) -> list[str]:
    found = []
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        relative = path.relative_to(root).as_posix()
        if relative == STAMP_NAME or relative.startswith(".git/"):
            continue
        found.append(relative)
    return sorted(found)


def apply_zip(kit: Path, zip_file: str | None) -> list[str]:
    stamp = load_stamp(kit)
    previous = [str(item) for item in stamp.get("files") or []]
    with tempfile.TemporaryDirectory() as tmp:
        temp_root = Path(tmp)
        archive = temp_root / "main.zip"
        download_zip(archive, zip_file)
        extract_root = temp_root / "extract"
        extract_root.mkdir()
        with zipfile.ZipFile(archive) as zipped:
            zipped.extractall(extract_root)
        source = extracted_kit(extract_root)
        files = published_files(source)
        for relative in files:
            destination = kit / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source / relative, destination)
            if destination.stat().st_size != (source / relative).stat().st_size:
                fail(f"UPDATE_FAILED size mismatch for {relative}.")
        for relative in previous:
            if relative in files or relative == STAMP_NAME:
                continue
            stale = kit / relative
            if stale.is_file():
                stale.unlink()
        if not (kit / "install.py").is_file():
            fail("UPDATE_FAILED install.py is missing after the update.")
        return files


def apply_git(kit: Path) -> None:
    branch = git_output(kit, ["rev-parse", "--abbrev-ref", "HEAD"])
    dirty = git_output(kit, ["status", "--porcelain"])
    if branch != "main":
        fail("UPDATE_FAILED this kit checkout is not the published main branch.")
    if dirty:
        fail("UPDATE_FAILED this kit checkout has local edits. Personal changes belong in the job folder.")
    fetched = subprocess.run(["git", "pull", "--ff-only", "origin", "main"], cwd=kit, text=True, capture_output=True, check=False)
    if fetched.returncode != 0:
        fail("UPDATE_FAILED git pull did not fast-forward the kit.")


def record(kit: Path, sha: str, files: list[str] | None, installed: bool) -> dict:
    stamp = load_stamp(kit)
    stamp["source"] = SOURCE_URL
    stamp["ref"] = "main"
    stamp["sha"] = sha
    stamp["checked_at"] = now().isoformat()
    if files is not None:
        stamp["files"] = files
    elif "files" not in stamp:
        stamp["files"] = published_files(kit)
    if installed:
        stamp["installed_at"] = stamp["checked_at"]
    save_stamp(kit, stamp)
    return stamp


def cmd_check(kit: Path, remote_sha: str | None, force: bool) -> int:
    stamp = load_stamp(kit)
    if not check_due(stamp, force):
        print("CHECK_SKIPPED")
        print(f"SHA {local_sha(kit, stamp)}")
        return 0
    try:
        remote = fetch_remote_sha(remote_sha)
    except SystemExit as exc:
        message = str(exc)
        if message.startswith("CHECK_OFFLINE"):
            print(message)
            return 0
        raise
    local = local_sha(kit, stamp)
    stamp["checked_at"] = now().isoformat()
    stamp["source"] = SOURCE_URL
    stamp["ref"] = "main"
    if local:
        stamp["sha"] = local
    save_stamp(kit, stamp)
    print(f"LOCAL {local or 'unknown'}")
    print(f"REMOTE {remote}")
    if local and local == remote:
        print("UP_TO_DATE")
        return 0
    print("UPDATE_AVAILABLE")
    return 0


def cmd_apply(kit: Path, remote_sha: str | None, zip_file: str | None) -> int:
    remote = fetch_remote_sha(remote_sha) if remote_sha or not zip_file else (remote_sha or "local-zip")
    if (kit / ".git").exists() and not zip_file:
        apply_git(kit)
        files = published_files(kit)
        sha = local_sha(kit, load_stamp(kit)) or remote
    else:
        files = apply_zip(kit, zip_file)
        sha = remote_sha or remote
    record(kit, sha, files, installed=True)
    print(f"KIT {kit}")
    print(f"SHA {sha}")
    print("UPDATE_OK")
    return 0


def cmd_sync(kit: Path, remote_sha: str | None, zip_file: str | None, force: bool) -> int:
    stamp = load_stamp(kit)
    if not check_due(stamp, force):
        print("CHECK_SKIPPED")
        return 0
    try:
        remote = fetch_remote_sha(remote_sha)
    except SystemExit as exc:
        message = str(exc)
        if message.startswith("CHECK_OFFLINE"):
            print(message)
            return 0
        raise
    local = local_sha(kit, stamp)
    print(f"LOCAL {local or 'unknown'}")
    print(f"REMOTE {remote}")
    if local and local == remote:
        record(kit, local, None, installed=False)
        print("UP_TO_DATE")
        return 0
    print("UPDATE_AVAILABLE")
    return cmd_apply(kit, remote, zip_file)


def cmd_stamp(kit: Path, remote_sha: str | None) -> int:
    sha = local_sha(kit, load_stamp(kit))
    if not sha:
        try:
            sha = fetch_remote_sha(remote_sha)
        except SystemExit as exc:
            message = str(exc)
            if message.startswith("CHECK_OFFLINE"):
                print(message)
                return 0
            raise
    record(kit, sha, published_files(kit), installed=True)
    print(f"SHA {sha}")
    print("STAMP_OK")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check for kit updates and install them.")
    parser.add_argument("command", choices=("check", "apply", "sync", "stamp"))
    parser.add_argument("--kit", default=str(ROOT))
    parser.add_argument("--remote-sha", default=None, help=argparse.SUPPRESS)
    parser.add_argument("--zip", dest="zip_file", default=None, help=argparse.SUPPRESS)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args(argv)
    kit = kit_root(args.kit)
    if args.command == "check":
        return cmd_check(kit, args.remote_sha, args.force)
    if args.command == "apply":
        return cmd_apply(kit, args.remote_sha, args.zip_file)
    if args.command == "stamp":
        return cmd_stamp(kit, args.remote_sha)
    return cmd_sync(kit, args.remote_sha, args.zip_file, args.force)


if __name__ == "__main__":
    sys.exit(main())
