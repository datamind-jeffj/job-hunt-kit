---
name: search-setup-wizard
description: Coach the user into a small set of approved searches that match the archive and their corrections.
---

# Skill: search-setup wizard

Coach the user into a small set of searches that match their archive and their own corrections. The procedure is `prompts/search-setup-wizard.md`. This file is the operator's checklist. Apply to nothing while it runs.

If titles were still unknown during onboarding, section 4 of the questionnaire already ran a live title-discovery fallback. Reuse the titles the user confirmed. The first exploratory list can be a generic web search or Google. Later board searches run signed in on the agent's computer.

Level rules, title cues, and the default on/off switch come from the active preset (`search_wizard_default`, `level_calibration`, `search_setup_questions`, `company_network_focus`). A null experience ceiling means you do not apply a year cutoff. Empty cues mean you do not flag level traps.

## Step 1 — Archive read and dialogue

Read the index. Report skills and tools the files actually mention, and categories still empty in `v_evidence_gaps`. Interview with the preset's questions. Reflect skills, interests, and true level. Correct the map with the user. Store confirmations as `user_confirmed` evidence. Propose title families and wait for an edit.

## Step 2 — Keywords, traps, votes, lock

Run a short exploratory sample. Read required years. Flag postings whose early-career cue is in the preset and whose required years exceed the preset ceiling. Show the traps. Show about 10 postings for thumbs up or down. Record votes in `search_calibration`.

Refine in rounds with the user until they say the sample is the search they want. A typical early-career round adds required skills, then exclusions, then the year ceiling. Other archetypes use their own cues and exclusions from JSON. Lock the boolean query, the level filter, the exclude terms, and the two-axis rubric in `saved_searches` with `approved_by_user=1`.

## Step 2b — User-supplied sources

Test-fetch each URL or query the user supplies. Passing rows are enabled in `search_queue`. Failed and blocked rows stay, disabled, with notes. Stamp `last_tested_at`. A later on-demand run stamps `last_run_at` on enabled rows only. Show `v_search_queue_status`. Blocked hosts go to `scripts/local_board_export.py` once, not to a retry loop.

## Step 3 — Targets, local employers, warm contacts

Save the user-approved companies with `is_target=1`, `careers_url`, `ats_board_type`, `program_notes`, and `profile_match_score`. Ask who they know and which local employers fit. Tag `is_local`, `has_warm_contact`, and `target_tier`. Link people and set `network_source`. Propose or confirm the weekly `networking_touches` OKR. Show `v_target_companies` and `v_local_warm_targets`.

Direct career-page checks are part of later discovery, alongside the locked queries. Deduplicate against rows already stored.

## Guardrails

Respect blocks and rate limits. No applications in this session. No saved search and no target company drives a scan until that row is user-approved. Do not log outreach as sent during setup. Drafts wait in the prep folder.
