#!/usr/bin/env python3
"""Write a public issue draft with no personal information.

Use this for a systematic kit bug, especially a setup bug. Personal
tweaks stay in the user's workspace and are not issues.
"""

from __future__ import annotations

import argparse
import re
import sys
from datetime import datetime
from pathlib import Path

EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
PHONE_RE = re.compile(r"\b(?:\+?1[-.\s]?)?(?:\(?\d{3}\)?[-.\s]?)\d{3}[-.\s]?\d{4}\b")
USER_PATH_RE = re.compile(r"(?i)(?:[A-Z]:\\Users\\|\/Users\/|\/home\/)[^\s\\/]+")
ALLOWED_EMAIL_DOMAINS = {"example.com", "example.org", "example.net"}


def fail(message: str) -> None:
    raise SystemExit(message)


def personal_hits(text: str) -> list[str]:
    hits = []
    for email in EMAIL_RE.findall(text):
        domain = email.split("@", 1)[1].lower()
        if domain not in ALLOWED_EMAIL_DOMAINS and not domain.endswith(".example"):
            hits.append(f"email {email}")
    for phone in PHONE_RE.findall(text):
        if "555" not in phone:
            hits.append(f"phone {phone}")
    for path in USER_PATH_RE.findall(text):
        hits.append(f"personal path {path}")
    return hits


def build_issue(title: str, description: str, systematic: str, when: datetime) -> str:
    stamp_date = when.strftime("%Y-%m-%d")
    stamp_time = when.strftime("%H:%M %Z") or when.strftime("%H:%M")
    return (
        f"# {title.strip()}\n\n"
        f"- Date: {stamp_date}\n"
        f"- Time: {stamp_time}\n"
        f"- Repository: https://github.com/datamind-jeffj/job-hunt-kit\n\n"
        f"## Description\n\n{description.strip()}\n\n"
        f"## Why this is systematic\n\n{systematic.strip()}\n\n"
        "## Personal information\n\n"
        "None. This report omits names, contact details, résumé text, folder paths, and vault contents.\n"
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Draft a public kit issue with no personal information.")
    parser.add_argument("--title", required=True)
    parser.add_argument("--description", required=True)
    parser.add_argument("--systematic", required=True, help="Why the issue belongs in the published codebase.")
    parser.add_argument("--out", required=True)
    args = parser.parse_args(argv)
    blob = "\n".join([args.title, args.description, args.systematic])
    hits = personal_hits(blob)
    if hits:
        fail("Refusing to log personal information: " + "; ".join(hits))
    if len(args.description.strip()) < 20 or len(args.systematic.strip()) < 20:
        fail("Description and systematic reason must each be a real sentence.")
    body = build_issue(args.title, args.description, args.systematic, datetime.now().astimezone())
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(body, encoding="utf-8")
    if not out.is_file() or out.stat().st_size < 80:
        fail(f"Issue draft did not land at {out}.")
    print(f"ISSUE_DRAFT {out}")
    print("ISSUE_OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
