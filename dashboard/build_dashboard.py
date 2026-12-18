"""Build a self-contained Tufte-style HTML dashboard from jobs.db.

The page embeds its CSS, SVG, and data. It does not request fonts, scripts,
or stylesheets from the network.
"""

from __future__ import annotations

import argparse
import html
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from db.schema_tools import connect  # noqa: E402
from jobhunt_lib.clock import iso  # noqa: E402

PROGRESS_STAGES = ("discovered", "applied", "screen", "interview", "final", "offer")
OUTCOME_STAGES = ("rejected", "ghosted")
STAGE_LABELS = {
    "discovered": "Discovered",
    "applied": "Applied",
    "screen": "Screen",
    "interview": "Interview",
    "final": "Final",
    "offer": "Offer",
    "rejected": "Rejected",
    "ghosted": "Ghosted",
}
SOURCE_SCOPES = ("all", "user", "bot", "referral", "third_party")
SOURCE_LABELS = {
    "all": "All",
    "user": "User",
    "bot": "Bot",
    "referral": "Referral",
    "third_party": "3rd Party",
}


def _esc(value: object) -> str:
    return html.escape("" if value is None else str(value), quote=True)


def _load_profile(db_path: Path, profile_path: str | Path | None) -> dict:
    candidate = Path(profile_path) if profile_path else db_path.resolve().parent.parent / "profile.json"
    if candidate.is_file():
        return json.loads(candidate.read_text(encoding="utf-8"))
    return {}


def _rows(conn, sql: str, params: tuple = ()) -> list[dict]:
    return [dict(row) for row in conn.execute(sql, params)]


def load_dashboard_data(db_path: str | Path, profile_path: str | Path | None = None) -> dict:
    path = Path(db_path)
    profile = _load_profile(path, profile_path)
    conn = connect(path)
    try:
        funnel_rows = _rows(
            conn,
            """
            SELECT source_scope, stage, stage_order, opportunity_count, prior_count, conversion_pct
            FROM v_application_funnel
            ORDER BY source_scope, stage_order
            """,
        )
        okr_rows = _rows(
            conn,
            """
            SELECT series, week_start, okr_id, metric_key, objective, key_result,
                   weekly_target, actual_value, pct_of_target, notes
            FROM v_weekly_okr_progress
            ORDER BY week_start, metric_key, series
            """,
        )
        pipeline = _rows(
            conn,
            """
            SELECT * FROM v_active_pipeline
            ORDER BY priority_score IS NULL, priority_score DESC, company, role
            """,
        )
        for item in pipeline:
            item["people"] = _rows(
                conn,
                """
                SELECT p.full_name, p.title AS person_title, p.relationship_type,
                       p.network_source, p.email, op.role_in_process
                FROM opportunity_people op
                JOIN people p ON p.person_id = op.person_id
                WHERE op.opportunity_id = ?
                ORDER BY p.full_name
                """,
                (item["opportunity_id"],),
            )
            item["facts"] = _rows(
                conn,
                """
                SELECT fact_id, fact_type, value, said_by, said_at, source_type,
                       source_ref, supersedes_fact_id
                FROM facts
                WHERE opportunity_id = ?
                ORDER BY fact_id
                """,
                (item["opportunity_id"],),
            )
    finally:
        conn.close()

    funnel: dict[str, list[dict]] = {scope: [] for scope in SOURCE_SCOPES}
    for row in funnel_rows:
        funnel.setdefault(row["source_scope"], []).append(row)

    emphasis = list(profile.get("dashboard_emphasis") or [])
    grouped: dict[str, dict] = {}
    for row in okr_rows:
        bucket = grouped.setdefault(
            row["metric_key"],
            {
                "metric_key": row["metric_key"],
                "objective": row["objective"],
                "key_result": row["key_result"],
                "weekly_target": row["weekly_target"],
                "history": [],
            },
        )
        bucket["history"].append(
            {
                "series": row["series"],
                "week_start": row["week_start"],
                "actual_value": row["actual_value"],
                "weekly_target": row["weekly_target"],
                "pct_of_target": row["pct_of_target"],
                "notes": row["notes"],
            }
        )
    for bucket in grouped.values():
        live = [point for point in bucket["history"] if point["series"] == "live"]
        snapshots = [point for point in bucket["history"] if point["series"] == "snapshot"]
        if live:
            bucket["actual_value"] = live[0]["actual_value"]
            bucket["weekly_target"] = live[0]["weekly_target"]
            bucket["pct_of_target"] = live[0]["pct_of_target"]
        elif snapshots:
            last = snapshots[-1]
            bucket["actual_value"] = last["actual_value"]
            bucket["weekly_target"] = last["weekly_target"]
            bucket["pct_of_target"] = last["pct_of_target"]
        else:
            bucket["actual_value"] = 0
            bucket["pct_of_target"] = 0
        # One point per week: the live figure wins when a snapshot shares its week.
        by_week = {}
        for point in snapshots + live:
            by_week[point["week_start"]] = point
        bucket["history"] = [by_week[key] for key in sorted(by_week)]

    def okr_sort_key(item: dict) -> tuple:
        key = item["metric_key"]
        if key in emphasis:
            return (0, emphasis.index(key))
        return (1, key)

    identity = profile.get("identity") or {}
    return {
        "as_of": iso()[:10],
        "candidate": identity.get("full_name") or profile.get("full_name") or "Job search",
        "archetype": profile.get("archetype") or "",
        "archetype_label": profile.get("archetype_label") or profile.get("archetype") or "Custom profile",
        "target_roles": [str(role) for role in (profile.get("target_roles") or []) if str(role).strip()],
        "funnel": funnel,
        "okr": sorted(grouped.values(), key=okr_sort_key),
        "pipeline": pipeline,
    }


def _fmt_num(value: object) -> str:
    if value is None:
        return "0"
    number = float(value)
    if number.is_integer():
        return str(int(number))
    return f"{number:.1f}"


def _funnel_svg(rows: list[dict]) -> str:
    by_stage = {row["stage"]: row for row in rows}
    max_count = max((int(by_stage.get(stage, {}).get("opportunity_count") or 0) for stage in PROGRESS_STAGES), default=1)
    max_count = max(max_count, 1)
    width = 760
    label_x = 8
    bar_x = 132
    bar_max = 430
    parts = [
        f'<svg viewBox="0 0 {width} 360" role="img" aria-labelledby="funnelTitle">',
        '<title id="funnelTitle">Application funnel from discovered through offer, plus rejected and ghosted</title>',
    ]
    y = 28

    def add_row(stage: str, css: str) -> None:
        nonlocal y
        row = by_stage.get(stage, {})
        count = int(row.get("opportunity_count") or 0)
        bar_w = 4 if count == 0 else max(4, round(bar_max * count / max_count))
        conversion = row.get("conversion_pct")
        conversion_text = "starting point" if conversion is None else f"{float(conversion):.1f}% of prior"
        if stage in OUTCOME_STAGES:
            conversion_text = "of applied" if conversion is not None else ""
        parts.append(
            f'<text class="svg-label" x="{label_x}" y="{y}">{_esc(STAGE_LABELS[stage])}</text>'
        )
        parts.append(f'<rect class="bar {css}" x="{bar_x}" y="{y - 14}" width="{bar_w}" height="16"></rect>')
        parts.append(
            f'<text class="svg-count" x="{bar_x + bar_w + 10}" y="{y}">{count}</text>'
        )
        parts.append(
            f'<text class="svg-note" x="{bar_x + bar_max + 48}" y="{y}">{_esc(conversion_text)}</text>'
        )
        y += 36

    for stage in PROGRESS_STAGES:
        add_row(stage, "bar-progress")
    y += 8
    parts.append(f'<line class="rule-line" x1="{bar_x}" y1="{y - 18}" x2="{bar_x + bar_max}" y2="{y - 18}"></line>')
    for stage in OUTCOME_STAGES:
        add_row(stage, "bar-rejected" if stage == "rejected" else "bar-ghosted")
    parts.append("</svg>")
    return "".join(parts)


def _funnel_table_rows(rows: list[dict]) -> str:
    ordered = sorted(rows, key=lambda row: row["stage_order"])
    body = []
    for row in ordered:
        conversion = row.get("conversion_pct")
        conversion_text = "—" if conversion is None else f"{float(conversion):.1f}%"
        body.append(
            "<tr>"
            f"<td>{_esc(STAGE_LABELS.get(row['stage'], row['stage']))}</td>"
            f"<td class=\"num\">{int(row['opportunity_count'])}</td>"
            f"<td class=\"num\">{conversion_text}</td>"
            "</tr>"
        )
    return "".join(body)


def _okr_cards(okr: list[dict]) -> str:
    cards = []
    for item in okr:
        actual = item.get("actual_value") or 0
        target = item.get("weekly_target") or 0
        pct = item.get("pct_of_target")
        width = 0 if not pct else max(0, min(100, float(pct)))
        history_rows = []
        for point in item["history"]:
            label = "this week" if point["series"] == "live" else point["week_start"]
            history_rows.append(
                "<tr>"
                f"<td>{_esc(label if point['series'] == 'live' else point['week_start'])}</td>"
                f"<td class=\"num\">{_fmt_num(point['actual_value'])}</td>"
                f"<td class=\"num\">{_fmt_num(point['weekly_target'])}</td>"
                f"<td class=\"num\">{'—' if point['pct_of_target'] is None else _fmt_num(point['pct_of_target']) + '%'}</td>"
                "</tr>"
            )
        cards.append(
            f"""
            <article class="okr-card">
              <p class="eyebrow">{_esc(item['objective'])}</p>
              <h3>{_esc(item['key_result'])}</h3>
              <p class="okr-figure"><span>{_fmt_num(actual)}</span> <small>/ {_fmt_num(target)} this week</small></p>
              <div class="meter" aria-hidden="true"><span style="width:{width:.1f}%"></span></div>
              <details>
                <summary>Week by week</summary>
                <table>
                  <thead><tr><th>Week</th><th>Actual</th><th>Target</th><th>Pace</th></tr></thead>
                  <tbody>{''.join(history_rows) or '<tr><td colspan="4">No history yet.</td></tr>'}</tbody>
                </table>
              </details>
            </article>
            """
        )
    if not cards:
        return '<p class="empty">No weekly targets yet. Add them to profile.json and seed okr_targets.</p>'
    return "".join(cards)


def _pipeline_table(pipeline: list[dict]) -> str:
    bodies = []
    for item in pipeline:
        skills = "—" if item.get("skills_fit") is None else str(item["skills_fit"])
        experience = "—" if item.get("experience_fit") is None else str(item["experience_fit"])
        people = item["people"] or []
        people_html = "".join(
            "<li>"
            f"<strong>{_esc(person['full_name'])}</strong> "
            f"· {_esc(person.get('role_in_process') or person.get('relationship_type') or 'contact')} "
            f"· {_esc(person.get('network_source') or 'unspecified')}"
            "</li>"
            for person in people
        ) or "<li>No mapped contacts yet.</li>"
        facts_html = "".join(
            "<li>"
            f"<code>{_esc(fact['fact_type'])}</code> {_esc(fact['value'])} "
            f"— {_esc(fact['said_by'])} via {_esc(fact['source_type'])} "
            f"({_esc(fact['source_ref'])}) on {_esc(fact['said_at'])}"
            + (
                f", supersedes #{fact['supersedes_fact_id']}"
                if fact.get("supersedes_fact_id")
                else ""
            )
            + "</li>"
            for fact in item["facts"]
        ) or "<li>No facts recorded.</li>"
        flags = []
        if item.get("is_local"):
            flags.append("local")
        if item.get("has_warm_contact"):
            flags.append("warm contact")
        if item.get("target_tier"):
            flags.append(f"tier {item['target_tier']}")
        flag_text = ", ".join(flags) or "not tagged local or warm"
        bodies.append(
            f"""
            <tbody data-company="{_esc(item['company'])}" data-role="{_esc(item['role'])}" data-priority="{item.get('priority_score') or 0}" data-stage="{_esc(item['stage'])}">
              <tr>
                <td>{_esc(item['company'])}</td>
                <td>{_esc(item['role'])}</td>
                <td class="num" title="skills {skills}, experience {experience}, overall {_esc(item.get('overall_fit'))}">{skills}/{experience}</td>
                <td>{_esc(STAGE_LABELS.get(item['stage'], item['stage']))}</td>
                <td>{_esc(item.get('next_step') or '—')}</td>
                <td class="num">{int(item.get('warm_contacts') or 0)}</td>
                <td><button type="button" class="unfold" aria-expanded="false">Show dossier</button></td>
              </tr>
              <tr class="dossier" hidden>
                <td colspan="7">
                  <div class="dossier-grid">
                    <section>
                      <h4>Company</h4>
                      <p>{_esc(item.get('industry') or 'Industry not recorded')} · {_esc(item.get('hq') or 'Location not recorded')}</p>
                      <p>{_esc(flag_text)}. Careers page: {_esc(item.get('careers_url') or 'not saved')}.</p>
                      <p>{_esc(item.get('program_notes') or 'No program notes yet.')}</p>
                      <p>Fit notes: {_esc(item.get('fit_notes') or '—')}</p>
                      <p>Priority score {_esc(item.get('priority_score'))} from overall fit {_esc(item.get('overall_fit'))} × company score {_esc(item.get('composite_score'))}.</p>
                    </section>
                    <section>
                      <h4>People</h4>
                      <ul>{people_html}</ul>
                    </section>
                    <section>
                      <h4>Sourced facts</h4>
                      <ul class="facts">{facts_html}</ul>
                    </section>
                  </div>
                </td>
              </tr>
            </tbody>
            """
        )
    return "".join(bodies)


def render_html(data: dict) -> str:
    funnel_svgs = {scope: _funnel_svg(data["funnel"].get(scope, [])) for scope in SOURCE_SCOPES}
    funnel_tables = {scope: _funnel_table_rows(data["funnel"].get(scope, [])) for scope in SOURCE_SCOPES}
    buttons = []
    for scope in SOURCE_SCOPES:
        pressed = "true" if scope == "all" else "false"
        buttons.append(
            f'<button type="button" role="radio" data-source="{scope}" aria-checked="{pressed}">{SOURCE_LABELS[scope]}</button>'
        )
    payload = {
        "funnel_svg": funnel_svgs,
        "funnel_rows": funnel_tables,
    }
    blob = json.dumps(payload).replace("<", "\\u003c")
    title = f"Job search — {_esc(data['candidate'])}"
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{title}</title>
  <style>
    :root {{
      color-scheme: light;
      --paper: #f3efe6;
      --ink: #1b1814;
      --muted: #5c564c;
      --rule: #d5cec1;
      --accent: #8d1d18;
      --meter: #1b1814;
      --soft: #e7e1d6;
    }}
    @media (prefers-color-scheme: dark) {{
      :root:not([data-theme="light"]) {{
        color-scheme: dark;
        --paper: #161411;
        --ink: #f4efe6;
        --muted: #c2b8a8;
        --rule: #3c362e;
        --accent: #f0b2a8;
        --meter: #f4efe6;
        --soft: #241f1a;
      }}
    }}
    :root[data-theme="dark"] {{
      color-scheme: dark;
      --paper: #161411;
      --ink: #f4efe6;
      --muted: #c2b8a8;
      --rule: #3c362e;
      --accent: #f0b2a8;
      --meter: #f4efe6;
      --soft: #241f1a;
    }}
    :root[data-theme="light"] {{
      color-scheme: light;
      --paper: #f3efe6;
      --ink: #1b1814;
      --muted: #5c564c;
      --rule: #d5cec1;
      --accent: #8d1d18;
      --meter: #1b1814;
      --soft: #e7e1d6;
    }}
    * {{ box-sizing: border-box; }}
    html {{ background: var(--paper); }}
    body {{
      margin: 0 auto;
      max-width: 1080px;
      padding: 2.5rem 1.4rem 4rem;
      color: var(--ink);
      background: var(--paper);
      font-family: "Iowan Old Style", Palatino, "Palatino Linotype", "Book Antiqua", Georgia, serif;
      font-size: 1.05rem;
      line-height: 1.45;
    }}
    header {{ display: flex; justify-content: space-between; gap: 1rem; align-items: flex-end; border-bottom: 1px solid var(--ink); padding-bottom: 0.8rem; }}
    h1 {{ font-weight: 500; font-size: 2rem; letter-spacing: -0.02em; margin: 0; }}
    h2 {{ font-weight: 500; font-size: 1.35rem; margin: 2.4rem 0 0.4rem; }}
    h3 {{ font-weight: 500; font-size: 1.05rem; margin: 0.2rem 0; }}
    h4 {{ margin: 0 0 0.3rem; font-size: 0.95rem; }}
    p {{ margin: 0.35rem 0; }}
    .eyebrow, .svg-note {{ font-variant: small-caps; letter-spacing: 0.08em; font-size: 0.78rem; color: var(--muted); }}
    .lede {{ max-width: 42rem; color: var(--muted); }}
    button, input {{ font: inherit; color: inherit; background: transparent; }}
    button {{ border: 1px solid var(--rule); padding: 0.25rem 0.6rem; cursor: pointer; }}
    button[aria-checked="true"], button[aria-expanded="true"] {{ border-color: var(--ink); background: var(--soft); }}
    #theme-toggle {{ border-color: var(--ink); }}
    .filters {{ display: flex; flex-wrap: wrap; gap: 0.4rem; margin: 0.8rem 0; }}
    .okr-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 1.2rem; }}
    .okr-card {{ border-top: 1px solid var(--ink); padding-top: 0.6rem; }}
    .okr-figure {{ font-size: 2rem; margin: 0.4rem 0; }}
    .okr-figure small {{ font-size: 0.95rem; color: var(--muted); }}
    .meter {{ height: 4px; background: var(--rule); }}
    .meter span {{ display: block; height: 100%; background: var(--meter); }}
    details {{ margin-top: 0.6rem; }}
    summary {{ cursor: pointer; color: var(--muted); }}
    table {{ width: 100%; border-collapse: collapse; margin-top: 0.6rem; }}
    th {{ text-align: left; font-weight: 500; font-size: 0.82rem; letter-spacing: 0.04em; border-bottom: 1px solid var(--ink); padding: 0.35rem 0.4rem; }}
    td {{ border-bottom: 1px solid var(--rule); padding: 0.45rem 0.4rem; vertical-align: top; }}
    td.num, th.num {{ text-align: right; font-variant-numeric: tabular-nums; }}
    .chart-wrap, .table-scroll {{ overflow-x: auto; }}
    #pipeline {{ min-width: 46rem; }}
    svg {{ width: 100%; height: auto; color: var(--ink); }}
    .svg-label {{ font-size: 13px; fill: currentColor; }}
    .svg-count {{ font-size: 13px; fill: currentColor; }}
    .svg-note {{ font-size: 12px; fill: var(--muted); }}
    .bar {{ fill: currentColor; }}
    .bar-rejected {{ fill: var(--accent); }}
    .bar-ghosted {{ fill: var(--muted); }}
    .rule-line {{ stroke: var(--rule); stroke-width: 1; }}
    .toolbar {{ display: flex; justify-content: space-between; gap: 1rem; align-items: center; margin: 0.6rem 0; }}
    label.search {{ display: flex; gap: 0.4rem; align-items: center; color: var(--muted); }}
    input[type="search"] {{ border: none; border-bottom: 1px solid var(--ink); padding: 0.2rem 0; min-width: 14rem; }}
    .dossier-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 1rem; padding: 0.4rem 0 0.8rem; }}
    ul {{ margin: 0.2rem 0 0; padding-left: 1.1rem; }}
    code {{ font-family: ui-monospace, "Cascadia Code", "Source Code Pro", monospace; font-size: 0.82rem; }}
    .empty {{ color: var(--muted); }}
    footer {{ margin-top: 3rem; color: var(--muted); font-size: 0.9rem; border-top: 1px solid var(--rule); padding-top: 0.8rem; }}
    @media (max-width: 720px) {{
      body {{ padding: 1.2rem 0.8rem 3rem; }}
      header {{ flex-direction: column; align-items: flex-start; }}
      .toolbar {{ flex-direction: column; align-items: stretch; }}
    }}
    @media (prefers-reduced-motion: reduce) {{
      * {{ scroll-behavior: auto; }}
    }}
    @media print {{
      #theme-toggle, .filters, .unfold, .search {{ display: none; }}
      .dossier {{ display: table-row !important; }}
      body {{ max-width: none; }}
    }}
  </style>
</head>
<body>
  <header>
    <div>
      <p class="eyebrow">{_esc(data['archetype_label'])}</p>
      <h1>{_esc(data['candidate'])}</h1>
    </div>
    <button type="button" id="theme-toggle">Toggle theme</button>
  </header>
  <p class="lede">Target roles: {_esc(", ".join(data['target_roles']) if data['target_roles'] else "not confirmed yet")}</p>
  <p class="lede">Weekly pace, the application funnel, and the ranked live pipeline. Figures come from the local database. Nothing on this page is loaded from the network.</p>
  <p class="eyebrow">As of {_esc(data['as_of'])}</p>

  <section aria-labelledby="okr-heading">
    <h2 id="okr-heading">Weekly OKR pacing</h2>
    <div class="okr-grid">
      {_okr_cards(data['okr'])}
    </div>
  </section>

  <section aria-labelledby="funnel-heading">
    <h2 id="funnel-heading">Application funnel</h2>
    <p class="lede">Stages through the offer are cumulative. Rejected and ghosted are current outcomes, shown against the applied count.</p>
    <div class="filters" role="radiogroup" aria-label="Filter the funnel by application source">
      {''.join(buttons)}
    </div>
    <div class="chart-wrap" id="funnel-chart">{funnel_svgs['all']}</div>
    <table>
      <caption class="eyebrow">Stage counts for the selected source</caption>
      <thead><tr><th>Stage</th><th class="num">Count</th><th class="num">Conversion</th></tr></thead>
      <tbody id="funnel-body">{funnel_tables['all']}</tbody>
    </table>
  </section>

  <section aria-labelledby="pipeline-heading">
    <h2 id="pipeline-heading">Ranked active pipeline</h2>
    <p class="lede">Sorted by overall fit times the company score. Fit is shown as skills / required-experience, each on a 1–5 scale.</p>
    <div class="toolbar">
      <label class="search">Find <input id="pipeline-search" type="search" placeholder="Company or role"></label>
    </div>
    {"" if data["pipeline"] else '<p class="empty">No active opportunities yet. Discovered roles show up here after the first sourced status.</p>'}
    <div class="table-scroll">
    <table id="pipeline">
      <thead>
        <tr>
          <th data-sort="company">Company</th>
          <th data-sort="role">Role</th>
          <th class="num" data-sort="priority">Fit (skills/exp)</th>
          <th data-sort="stage">Stage</th>
          <th>Next step</th>
          <th class="num">Warm contacts</th>
          <th></th>
        </tr>
      </thead>
      {"" if not data["pipeline"] else _pipeline_table(data["pipeline"])}
    </table>
    </div>
  </section>

  <footer>
    <p>Open this file in any browser. Source filters, search, sorting, and dossiers run on this page. Credentials stay in your vault, not in this file.</p>
  </footer>
  <script type="application/json" id="dashboard-data">{blob}</script>
  <script>
    const payload = JSON.parse(document.getElementById("dashboard-data").textContent);
    const chart = document.getElementById("funnel-chart");
    const funnelBody = document.getElementById("funnel-body");
    document.querySelectorAll("[data-source]").forEach((button) => {{
      button.addEventListener("click", () => {{
        const source = button.getAttribute("data-source");
        chart.innerHTML = payload.funnel_svg[source] || "";
        funnelBody.innerHTML = payload.funnel_rows[source] || "";
        document.querySelectorAll("[data-source]").forEach((other) => {{
          other.setAttribute("aria-checked", other === button ? "true" : "false");
        }});
      }});
    }});
    const search = document.getElementById("pipeline-search");
    const table = document.getElementById("pipeline");
    function pipelineBodies() {{
      return Array.from(table.querySelectorAll("tbody"));
    }}
    if (search) {{
      search.addEventListener("input", () => {{
        const query = search.value.trim().toLowerCase();
        pipelineBodies().forEach((body) => {{
          const haystack = (body.dataset.company + " " + body.dataset.role).toLowerCase();
          body.hidden = query.length > 0 && !haystack.includes(query);
        }});
      }});
    }}
    document.querySelectorAll("#pipeline thead th[data-sort]").forEach((header) => {{
      header.style.cursor = "pointer";
      header.addEventListener("click", () => {{
        const key = header.getAttribute("data-sort");
        const bodies = pipelineBodies();
        const direction = header.dataset.dir === "asc" ? "desc" : "asc";
        document.querySelectorAll("#pipeline thead th").forEach((item) => delete item.dataset.dir);
        header.dataset.dir = direction;
        bodies.sort((left, right) => {{
          const a = key === "priority" ? parseFloat(left.dataset.priority || "0") : (left.dataset[key] || "").toLowerCase();
          const b = key === "priority" ? parseFloat(right.dataset.priority || "0") : (right.dataset[key] || "").toLowerCase();
          if (a < b) return direction === "asc" ? -1 : 1;
          if (a > b) return direction === "asc" ? 1 : -1;
          return 0;
        }});
        bodies.forEach((body) => table.appendChild(body));
      }});
    }});
    document.querySelectorAll(".unfold").forEach((button) => {{
      button.addEventListener("click", () => {{
        const dossier = button.closest("tbody").querySelector(".dossier");
        const open = dossier.hasAttribute("hidden");
        if (open) {{
          dossier.removeAttribute("hidden");
        }} else {{
          dossier.setAttribute("hidden", "");
        }}
        button.setAttribute("aria-expanded", open ? "true" : "false");
        button.textContent = open ? "Hide dossier" : "Show dossier";
      }});
    }});
    const themeButton = document.getElementById("theme-toggle");
    const root = document.documentElement;
    themeButton.addEventListener("click", () => {{
      const current = root.getAttribute("data-theme")
        || (window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light");
      const next = current === "dark" ? "light" : "dark";
      root.setAttribute("data-theme", next);
    }});
  </script>
</body>
</html>
"""


def summarize(data: dict) -> str:
    lines = ["DASHBOARD SUMMARY", f"candidate={data['candidate']}", f"as_of={data['as_of']}"]
    lines.append("FUNNEL")
    for row in data["funnel"].get("all", []):
        conversion = "na" if row.get("conversion_pct") is None else f"{float(row['conversion_pct']):.1f}"
        lines.append(f"{row['stage']}={int(row['opportunity_count'])} conversion={conversion}")
    lines.append("TOP5")
    for item in data["pipeline"][:5]:
        lines.append(
            f"{item['company']} | {item['role']} | fit={item.get('skills_fit')}/{item.get('experience_fit')} "
            f"| stage={item['stage']} | priority={item.get('priority_score')} | next={item.get('next_step') or ''}"
        )
    lines.append("OKR")
    for item in data["okr"]:
        lines.append(
            f"{item['metric_key']} actual={_fmt_num(item.get('actual_value'))} "
            f"target={_fmt_num(item.get('weekly_target'))} pct={_fmt_num(item.get('pct_of_target'))}"
        )
        for point in item["history"]:
            lines.append(
                f"  {point['week_start']} {point['series']} actual={_fmt_num(point['actual_value'])} "
                f"target={_fmt_num(point['weekly_target'])}"
            )
    return "\n".join(lines)


def assert_self_contained(page: str) -> None:
    lowered = page.lower()
    banned = ("fonts.googleapis", "cdnjs", "unpkg.com", "jsdelivr", "<script src", "<link rel", "@import")
    for token in banned:
        if token in lowered:
            raise RuntimeError(f"Dashboard is not self-contained; found {token}.")


def build_dashboard(db_path: str | Path, out_path: str | Path, profile_path: str | Path | None = None) -> dict:
    data = load_dashboard_data(db_path, profile_path)
    page = render_html(data)
    assert_self_contained(page)
    destination = Path(out_path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(page, encoding="utf-8")
    if not destination.is_file() or destination.stat().st_size < 500:
        raise RuntimeError(f"Dashboard did not land at {destination}.")
    data["out"] = str(destination)
    return data


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Generate the static job-search dashboard.")
    parser.add_argument("--db", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--profile", default=None)
    args = parser.parse_args(argv)
    try:
        data = build_dashboard(args.db, args.out, args.profile)
    except Exception as exc:
        print(f"DASHBOARD FAILED {exc}", file=sys.stderr)
        return 1
    print(summarize(data))
    print(f"WROTE {data['out']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
