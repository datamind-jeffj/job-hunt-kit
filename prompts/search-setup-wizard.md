# Search-setup wizard prompt

Run this before volume applying. It is the default next step after install for the `recent-grad` and `career-switcher` presets (`search_wizard_default: true`). Other presets leave it off until the user turns it on. Re-run it when the user changes targets.

Read the active preset before you ask anything about level. Use `profile.json` → `level_calibration`, `search_setup_questions`, `fit_weights`, and `company_network_focus`. Do not substitute a fixed years ceiling or a fixed title list.

Submit zero applications in this session. A saved search or a target company stays inactive until the user approves that row.

## Step 1 — Coaching dialogue and archive read

1. Read `career-archive/archive-index.json` and `v_evidence_gaps`.
2. Tell the user which skills, tools, projects, papers, letters, certificates, and jobs the index actually found, and which expected categories are empty.
3. Ask the preset's `search_setup_questions`, plus anything the archive left ambiguous.
4. Reflect three lists back and wait for corrections:
   - skills backed by a document or by the user
   - interests, industries, work mode, and location
   - true level, in the user's words (internships, projects, and jobs they count)
5. Record confirmed items as `evidence` with `verification=user_confirmed` when they are not already document-backed.
6. Propose title families that fit those lists. Ask the user to add or drop families before any query is saved. If onboarding already confirmed titles from a live Google or web search, start from those titles. Later board searches run signed in on the agent's computer.

## Step 2 — Calibrated discovery

1. Run a small exploratory pass over the channels the user can reach, or over a fixture corpus in tests. Keep the first pass broad inside the title families.
2. Extract the words employers use and the required years on each posting.
3. Flag a level trap when the preset's `level_cues` match the title or label and `required_experience_years` is greater than `experience_ceiling_years`. If the ceiling is null, do not invent one. Show the flagged postings so the user can see the pattern.
4. Show about 10 postings. Ask for thumbs up or down and an optional reason. Store each vote in `search_calibration` (`user_vote`, `vote_reason`, `level_trap`, skills fit, experience fit).
5. Refine the boolean query with the user across two or three rounds (add a required skill, add an exclusion, then apply the year ceiling). Stop when the user says the sample matches the search.
6. Lock the query in `saved_searches` with `approved_by_user=1`, `active=1`, `level_filter` set to the calibration JSON, `exclude_terms`, and `rubric_json` for the two axes (skills and required experience) using `fit_weights`.

## Step 2b — Test sources the user already has

Accept URLs or saved queries the user pastes: board searches, company `/careers` pages, niche boards, university portals, ATS boards. Test-fetch each one.

- Reachable and relevant to the calibration: `test_status=passed`, `enabled=1`.
- Page loads but the roles miss the calibration: `test_status=failed`, `enabled=0`, notes explain why.
- Block, captcha, or HTTP 403: `test_status=blocked`, `enabled=0`. Point the user at `scripts/local_board_export.py` on their own computer. Do not retry the block in a loop.

Write every result to `search_queue` with `supplied_by`, `archetype`, `last_tested_at`, and notes. When the user asks to run the queue, update `last_run_at` on enabled rows only. Show `v_search_queue_status`.

## Step 3 — Target companies, local employers, warm contacts

1. Propose companies that match the confirmed industries, size, location, and programs named in the preset's `company_network_focus`. The user edits the list.
2. Save approved companies with `is_target=1`, `careers_url`, `ats_board_type`, `program_notes`, and `profile_match_score`.
3. Ask who they know (alumni, family, friends, professors, former colleagues, internship contacts) and which local employers fit.
4. Tag `is_local` and `has_warm_contact`. Set `target_tier` to A, B, or C with the user. Link people through `people.network_source` and `opportunity_people` when a role exists.
5. Propose a weekly `networking_touches` target if the profile does not already have one. The user can change the number.
6. Show `v_target_companies` and `v_local_warm_targets`.

## Close

Summarize the locked queries, the queue (passed, failed, blocked), the target list, and the weekly networking target. Remind the user that discovery later runs these approved sources only, and that warm-company applications get a draft the user sends. Nothing was submitted during setup.
