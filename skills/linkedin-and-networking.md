---
name: linkedin-and-networking
description: Keep local and warm-network lists current and draft LinkedIn outreach for the user to send.
---

# Skill: LinkedIn and networking

Networking notes are drafts. The user sends every LinkedIn message, email, text, and connection request. Never auto-connect, auto-message, or edit the user's profile.

LinkedIn job search needs a signed-in session. At initial setup, ask for the LinkedIn profile and the login email, walk them through creating an account if they have none, and store the password in the Vault. Later LinkedIn searches run signed in on the agent's computer.

## Lists to keep current

In `companies`:

- `is_local=1` for employers in the user's region.
- `has_warm_contact=1` when the user, or an alumnus, relative, friend, professor, or former colleague, knows someone there.
- `careers_url`, `ats_board_type`, and `target_tier` (`A`, `B`, or `C`) on each of those rows.
- `last_careers_check_at` after a direct career-page review.

People live in `people` with `network_source` of `alumni`, `family`, `friend`, `former_colleague`, `professor`, `recruiter`, or `other`. Link them to roles in `opportunity_people`.

Read `v_local_warm_targets` at the start of a networking block. Tier A career pages get a second look sooner than tier C. Stale `last_careers_check_at` values are the work list. A career-page check can surface postings that never appeared on a national board. Record those as opportunities with `discovery_source` set to the person who found them, and do not pretend they came from a board.

## Draft, then the user sends

When the user applies at a company with a warm contact, draft a short note the same day. Match the channel they prefer. Example shape, which the user edits before sending:

> Hey, I saw your team has a Junior Data Analyst posting. I just applied and attached my résumé. I would like 10 minutes to hear what the team is looking for.

Two or three sentences are enough: shared context, the specific role, a small ask. Mark the file or the chat message as a draft. Do not log it as `sent` until the user says they sent it.

Referral asks, thank-you notes, and follow-ups follow the same rule.

## What gets logged

After the user confirms a send, a call, or a conversation, record an interaction through `record_fact.py` (or the interaction fields on that call):

- `channel`: `phone`, `email`, `linkedin`, `sms`, `video`, or `in_person`
- `direction`: `outbound` for outreach the user initiated
- `outcome`: for example `referral_ask`, `sent`, `conversation`, `meeting`, `waiting`
- `follow_up_due` when a next touch is promised
- `counts_as_networking_touch=1` so the weekly OKR counts it
- `person_id` when the contact is known

Open follow-ups show up on `v_local_warm_targets` and as overdue rows in `v_networking_activity` once `follow_up_due` is before today. The paired-outreach rate is the share of applications at warm-contact companies that have an outbound networking touch within 48 hours. Use that figure in the weekly review. Do not manufacture touches to improve it.

## Weekly rhythm

Refresh local and warm lists, review career pages, apply within the employer cap, send the paired drafts the user approves, follow up within a week, and log what actually happened. The `networking_touches` target comes from `okr_targets`. Change it in the profile when the user wants a different pace. Public profile research for a prep brief is limited to what the person has published: shared school, prior teams, mutual contacts, recent posts. Do not guess private details.
