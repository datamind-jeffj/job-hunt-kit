# Skill: job discovery and fit scoring

Find roles and score them on two axes. Ongoing scans use the locked searches, the target-company list, and the enabled `search_queue` rows from the search-setup wizard. They do not freestyle a new query.

## What to run

On demand, for each `search_queue` row with `enabled=1`:

- Boolean rows use the locked query and the level filter stored with it.
- URL rows are the user's saved board searches, company career pages, niche boards, university portals, and ATS boards that already passed a test fetch.
- Stamp `last_run_at`. Record how many postings came back.
- Skip rows with `test_status` of `failed` or `blocked`. Those stay in the queue with their notes so the user can see them in `v_search_queue_status`.

Channel ideas, when the user wants a fresh exploratory pass during setup (not during a routine scan): direct career pages, ATS boards, and narrow `site:` queries such as `site:boards.greenhouse.io`, `site:jobs.lever.co`, `site:jobs.ashbyhq.com`, and `site:jobs.smartrecruiters.com`. If a host blocks the cloud IP, switch to `scripts/local_board_export.py` on the user's computer. Do not keep requesting a blocked page.

## Two-axis score

Read weights from `profile.json` → `fit_weights`. Default shape is skills, required experience, and company quality.

- Skills and tools fit, 1–5: required skills the archive or the user has confirmed, against the posting. Missing evidence is a gap, not a match.
- Required-experience fit, 1–5: years, scope, and constraints on the posting, against the user's confirmed level and the preset's `level_calibration`. A title that says early-career while asking for more years than the ceiling is a level trap, not a high experience fit.
- Company score: the `composite_score` already stored, or a score you record only from sources you can cite.

Do not rank on title alone. Priority for the dashboard is `ROUND(overall_fit * COALESCE(composite_score, 3), 2)` inside `v_active_pipeline`. Set `overall_fit` from the weighted axes and write the reasoning in `fit_notes` with the archive paths you used.

## Dedupe and the employer cap

Before you show or submit a role, look up normalized company plus title, and the canonical URL. `UNIQUE(company_id, title)` will reject a second row. If the role is already tracked, update it through `record_fact.py` instead of inserting another opportunity.

Direct employers: at most 2 applications. Staffing firms the user has marked as such are exempt. If a third role at the same employer looks strong, say so and wait. Do not apply.

Enforce `comp_floor`, geography, work mode, and `exclusions` from the profile before a role reaches the apply list.

## Hand-off

New opportunities go in through `create_opportunity` / `record_fact.py` with a real source. Applications store `source` (`user`, `bot`, `referral`, `third_party`, `inbound`), `source_confidence`, and `original_to_header` when mail is involved. Do not mark an application submitted until a receipt or a confirmation screen exists.
