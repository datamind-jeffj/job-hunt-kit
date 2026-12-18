"""Index a local career archive into archive-index.json and the evidence table.

Original files are read and never modified. The private folder 90-private is
skipped entirely. Text, Markdown, and Word documents yield claims. PDFs use
pdftotext when it is installed and otherwise contribute metadata only.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import sqlite3
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from db.schema_tools import connect, ensure_resume_evidence_type  # noqa: E402
from jobhunt_lib.clock import iso  # noqa: E402

PRIVATE_DIR_NAMES = {"90-private"}
TEXT_SUFFIXES = {".txt", ".md", ".markdown", ".csv", ".json", ".html", ".htm"}
SKILL_TERMS = (
    "SQL",
    "Python",
    "pandas",
    "NumPy",
    "Tableau",
    "Power BI",
    "Excel",
    "dbt",
    "Spark",
    "Git",
    "JavaScript",
    "statistics",
    "ETL",
    "Canva",
    "Hootsuite",
    "Mailchimp",
    "GA4",
    "Photoshop",
    "CapCut",
    "TikTok",
    "HubSpot",
    "Google Analytics",
)

RESUME_SUFFIXES = {".pdf", ".docx", ".md", ".txt"}


def looks_like_resume(path: Path) -> bool:
    if path.suffix.lower() not in RESUME_SUFFIXES:
        return False
    name = path.name.lower()
    return "resume" in name or "résumé" in name or name.startswith("cv") or "curriculum" in name


FOLDER_TYPES = {
    "05-resumes": "resume",
    "10-job-history": "job_history",
    "20-education": "education",
    "30-projects-and-papers": "project",
    "40-recommendations-and-references": "recommendation",
    "50-certifications-and-training": "certification",
    "60-portfolio-and-publications": "portfolio",
    "70-awards-and-activities": "award",
}


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _read_docx(path: Path) -> str:
    with zipfile.ZipFile(path) as archive:
        xml = archive.read("word/document.xml").decode("utf-8", errors="ignore")
    text = re.sub(r"</w:p>", "\n", xml)
    text = re.sub(r"<[^>]+>", "", text)
    return text


def _read_pdf(path: Path) -> tuple[str, str]:
    tool = shutil.which("pdftotext")
    if not tool:
        return "", "metadata"
    completed = subprocess.run(
        [tool, "-q", str(path), "-"],
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    if completed.returncode != 0:
        return "", "metadata"
    return completed.stdout, "pdftotext"


def read_document(path: Path) -> tuple[str, str]:
    suffix = path.suffix.lower()
    if suffix in TEXT_SUFFIXES:
        return path.read_text(encoding="utf-8", errors="replace"), "text"
    if suffix == ".docx":
        return _read_docx(path), "docx"
    if suffix == ".pdf":
        return _read_pdf(path)
    try:
        raw = path.read_bytes()
    except OSError:
        return "", "metadata"
    if b"\x00" in raw[:4096]:
        return "", "metadata"
    return raw.decode("utf-8", errors="replace"), "text"


def extract_claims(text: str) -> list[str]:
    claims: list[str] = []
    seen: set[str] = set()

    def add(claim: str) -> None:
        cleaned = re.sub(r"\s+", " ", claim).strip(" -\t")
        if len(cleaned) < 12 or len(cleaned) > 320:
            return
        if cleaned not in seen:
            seen.add(cleaned)
            claims.append(cleaned)

    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if line.startswith("#"):
            add(line.lstrip("#").strip())
            continue
        if line.startswith(("-", "*")):
            add(line.lstrip("-* "))
    for term in SKILL_TERMS:
        pattern = r"(?<![A-Za-z0-9])" + re.escape(term) + r"(?![A-Za-z0-9])"
        if re.search(pattern, text, flags=re.IGNORECASE):
            add(f"Document mentions {term}.")
    return claims


def _item_date(text: str, path: Path) -> str:
    match = re.search(r"\b(20\d{2}-\d{2}-\d{2})\b", text)
    if match:
        return match.group(1)
    stamp = path.stat().st_mtime
    from datetime import datetime, timezone

    return datetime.fromtimestamp(stamp, timezone.utc).strftime("%Y-%m-%d")


def _title_from(text: str, path: Path) -> str:
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("#"):
            return stripped.lstrip("#").strip()[:180]
    return path.stem.replace("-", " ").replace("_", " ")


def evidence_type_for(relative: Path, folder_types: dict[str, str]) -> str:
    parts = relative.parts
    folder = parts[0] if parts else ""
    mapped = folder_types.get(folder)
    name = relative.name.lower()
    if mapped == "project" and any(token in name for token in ("paper", "abstract", "research")):
        return "paper"
    if folder == "05-resumes" or looks_like_resume(relative):
        return "resume"
    if mapped:
        return mapped
    return "other"


def _load_workspace_config(workspace: Path | None) -> dict:
    if workspace is None:
        return {}
    config_path = workspace / "workspace.json"
    if not config_path.is_file():
        return {}
    return json.loads(config_path.read_text(encoding="utf-8"))


def _load_folder_types(workspace: Path | None) -> dict[str, str]:
    types = dict(FOLDER_TYPES)
    custom = _load_workspace_config(workspace).get("archive_folder_types") or {}
    for name, evidence_type in custom.items():
        if evidence_type:
            types[name] = evidence_type
    return types


def _private_names(workspace: Path | None) -> set[str]:
    names = set(PRIVATE_DIR_NAMES)
    extra = _load_workspace_config(workspace).get("private_folders") or []
    names.update(str(item) for item in extra)
    return names


def _is_private(relative: Path, private_names: set[str]) -> bool:
    return any(part in private_names for part in relative.parts)


def iter_archive_files(archive: Path, private_names: set[str] | None = None) -> list[Path]:
    names = private_names or set(PRIVATE_DIR_NAMES)
    files: list[Path] = []
    for path in sorted(archive.rglob("*")):
        if not path.is_file():
            continue
        relative = path.relative_to(archive)
        if path.name == "archive-index.json" or path.name.startswith("."):
            continue
        if _is_private(relative, names):
            continue
        files.append(path)
    return files


def _replace_unlinked_evidence(conn: sqlite3.Connection, archive_path: str) -> None:
    conn.execute(
        """
        DELETE FROM evidence
        WHERE archive_path = ?
          AND evidence_id NOT IN (
              SELECT evidence_id FROM claim_evidence WHERE evidence_id IS NOT NULL
          )
        """,
        (archive_path,),
    )


def index_archive(
    archive: str | Path,
    db_path: str | Path | None = None,
    workspace: str | Path | None = None,
) -> dict:
    root = Path(archive).resolve()
    if not root.is_dir():
        raise FileNotFoundError(f"Career archive not found: {root}")
    workspace_path = Path(workspace) if workspace else root.parent
    folder_types = _load_folder_types(workspace_path)
    private_names = _private_names(workspace_path)
    documents = []
    for path in iter_archive_files(root, private_names):
        relative = path.relative_to(root).as_posix()
        digest = sha256_file(path)
        text, mode = read_document(path)
        claims = extract_claims(text) if text.strip() else []
        if not claims:
            claims = ["No text extracted; file recorded by checksum only."]
        documents.append(
            {
                "path": relative,
                "type": evidence_type_for(path.relative_to(root), folder_types),
                "date": _item_date(text, path),
                "title": _title_from(text, path),
                "sha256": digest,
                "size": path.stat().st_size,
                "extract_mode": mode,
                "verification": "verified_by_document" if mode != "metadata" else "unverified",
                "claims": claims,
            }
        )
    payload = {
        "generated_at": iso(),
        "archive_root": str(root),
        "skipped_private": sorted(private_names),
        "document_count": len(documents),
        "documents": documents,
    }
    index_path = root / "archive-index.json"
    index_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    if db_path is not None:
        _load_evidence(Path(db_path), documents)
    return payload


def _load_evidence(db_path: Path, documents: list[dict]) -> None:
    conn = connect(db_path)
    stamp = iso()
    try:
        ensure_resume_evidence_type(conn)
        conn.execute("BEGIN IMMEDIATE")
        present = {document["path"] for document in documents}
        for row in conn.execute("SELECT DISTINCT archive_path FROM evidence").fetchall():
            if row[0] not in present:
                _replace_unlinked_evidence(conn, row[0])
        for document in documents:
            existing = conn.execute(
                "SELECT DISTINCT file_sha256 FROM evidence WHERE archive_path = ?",
                (document["path"],),
            ).fetchall()
            if existing and all(row[0] == document["sha256"] for row in existing):
                conn.execute(
                    "UPDATE evidence SET evidence_type = ? WHERE archive_path = ?",
                    (document["type"], document["path"]),
                )
                continue
            _replace_unlinked_evidence(conn, document["path"])
            still_there = conn.execute(
                "SELECT COUNT(*) FROM evidence WHERE archive_path = ?",
                (document["path"],),
            ).fetchone()[0]
            if still_there:
                conn.execute(
                    "UPDATE evidence SET file_sha256 = ? WHERE archive_path = ?",
                    (document["sha256"], document["path"]),
                )
                continue
            for claim in document["claims"]:
                conn.execute(
                    """
                    INSERT INTO evidence (
                        archive_path, file_sha256, evidence_type, title, item_date,
                        claim_text, verification, indexed_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        document["path"],
                        document["sha256"],
                        document["type"],
                        document["title"],
                        document["date"],
                        claim,
                        document["verification"],
                        stamp,
                    ),
                )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Index a career-archive folder.")
    parser.add_argument("--archive", required=True, help="Path to the career-archive directory.")
    parser.add_argument("--db", default=None, help="Optional jobs.db that receives evidence rows.")
    parser.add_argument("--workspace", default=None, help="Workspace root containing workspace.json.")
    args = parser.parse_args(argv)
    try:
        payload = index_archive(args.archive, args.db, args.workspace)
    except (FileNotFoundError, sqlite3.Error, OSError) as exc:
        print(f"INDEX FAILED {exc}", file=sys.stderr)
        return 1
    print(
        f"INDEXED {payload['document_count']} documents "
        f"-> {Path(args.archive) / 'archive-index.json'}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
