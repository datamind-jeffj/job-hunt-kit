"""Export job-board results from the user's own computer.

Cloud hosts are often rate-limited by job boards. Run this on a residential
connection, or point --input at an HTML page you already saved. The script
writes JSON and CSV into the workspace. It does not log in, solve captchas,
or send applications.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
import urllib.request
from html.parser import HTMLParser
from pathlib import Path


class CardParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.rows: list[dict] = []
        self._current: dict | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        data = {key: value or "" for key, value in attrs}
        if tag == "article" and "posting" in data.get("class", "").split():
            self._current = {
                "title": data.get("data-title") or "",
                "company": data.get("data-company") or "",
                "location": data.get("data-location") or "",
                "years": data.get("data-years") or "",
                "level": data.get("data-level") or "",
                "skills": data.get("data-skills") or "",
                "url": data.get("data-url") or "",
            }
            self.rows.append(self._current)
            self._current = None


def load_html(source: str, from_url: bool) -> str:
    if from_url:
        request = urllib.request.Request(source, headers={"User-Agent": "job-hunt-kit-local-export"})
        with urllib.request.urlopen(request, timeout=30) as response:
            return response.read().decode("utf-8", errors="replace")
    return Path(source).read_text(encoding="utf-8")


def export_cards(html_text: str, out_dir: Path, label: str) -> dict:
    parser = CardParser()
    parser.feed(html_text)
    out_dir.mkdir(parents=True, exist_ok=True)
    json_path = out_dir / f"{label}.json"
    csv_path = out_dir / f"{label}.csv"
    payload = {"label": label, "count": len(parser.rows), "postings": parser.rows}
    json_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    fields = ["title", "company", "location", "years", "level", "skills", "url"]
    with csv_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for row in parser.rows:
            writer.writerow({key: row.get(key, "") for key in fields})
    if not json_path.is_file() or not csv_path.is_file():
        raise RuntimeError("Export files did not land in the output directory.")
    return {"json": str(json_path), "csv": str(csv_path), "count": len(parser.rows)}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Export saved job-board HTML to JSON and CSV.")
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--input", help="Local HTML file saved from your browser.")
    source.add_argument("--url", help="Page to fetch from this computer's own network connection.")
    parser.add_argument("--out-dir", required=True)
    parser.add_argument("--label", default="board-export")
    args = parser.parse_args(argv)
    try:
        if args.url:
            html_text = load_html(args.url, from_url=True)
        else:
            html_text = load_html(args.input, from_url=False)
        result = export_cards(html_text, Path(args.out_dir), args.label)
    except Exception as exc:
        print(f"EXPORT FAILED {exc}", file=sys.stderr)
        return 1
    print(f"EXPORTED {result['count']} postings -> {result['json']} and {result['csv']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
