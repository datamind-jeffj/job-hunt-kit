---
name: interview-prep-and-call-log
description: Build interview prep packets and call notes from archive evidence and sourced facts.
---

# Skill: interview prep and call log

Prep packets and call notes stay tied to archive evidence and to sourced facts.

## Folder for each live role

Create `<workspace>/prep/<opportunity_id>-<company-slug>/` with:

- `JD.md` — the job description verbatim, plus the source URL, the requisition id if one was published, and the date captured. Do not paraphrase the posting in this file.
- `dossier.md` — what the company does, the role as written, the posted compensation, and the fit notes. Strengths and gaps cite archive paths. Unknowns stay as questions.
- `interviewers.md` — people already in `opportunity_people`, likely topics drawn from the posting, and questions the user wants to ask. Bios use public information only.
- `notes.md` — live notes and the post-call debrief.
- Optional `outreach-draft.md` — marked as a draft until the user sends it.

Add an approved résumé variant only when the user asked for one. See `ats-resume-builder`.

## Story bank

Build stories from `career-archive/`: project reports, papers, letters, reviews, portfolio pieces. Each story cites the file, for example a capstone report or a professor's letter. Link it in `claim_evidence` with `used_in=interview_story`.

Use a simple shape: situation, what the user did, what the document says happened, what they would repeat. If the archive does not support a result, the story does not claim that result. Ask the user instead.

Recommenders named in the archive become `people` rows when the user wants them on the reference list, with `network_source` set honestly (`professor`, `former_colleague`, and so on). Suggest asking them early. Do not contact them yourself.

## After a call

The user sends two sentences from the phone or the car. Example of the shape, not a script they must repeat:

> Just finished a 15-minute screen with Reese Calder at Northstar Analytics for the Junior Data Analyst role. Next step is a SQL screen on Tuesday at 2:00 PM. The range they stated was $72,000–$85,000.

Then:

1. Match company, opportunity, and person. If the match is ambiguous, ask before writing.
2. Record facts with `record_fact.py`. A range stated on the call is `fact_type=comp` with `source_type=call_log`. It is not an offer. An offer still needs the email.
3. Record the next step and, if they gave a day and time, a `next_step_date`.
4. If they said the interview happened, `fact_type=interview` and `value=held` with `said_by=user`. If they only received an invite, `value=scheduled`.
5. Draft a thank-you note. The user sends it.
6. Queue sync. If the laptop is offline, commit anyway, print the offline reminder, and refresh the dashboard data you do have.

Check the calendar, read-only, for the time they named. Report a conflict. Do not move other events.
