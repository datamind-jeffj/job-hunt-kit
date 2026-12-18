# Onboarding questionnaire

`python install.py` asks these questions and writes `profile.json` plus `workspace.json`. Pass `--non-interactive --config answers.json` when you already have the answers. The coach writes the same keys with `scripts/coach_setup.py apply-answers`. The accepted keys are listed in `templates/apply-answers.example.json`. The installer never stores a password. ATS logins belong in a vault. The profile file only keeps this reminder: passwords, ATS logins, and government IDs stay out of the workspace.

Core questions are always in play. Persona questions come from the chosen preset and can be skipped, rewritten, or extended in `templates/folder-presets/<archetype>.json`.

## 1. Identity and contact

- Full name
- City, state or region, timezone
- Phone
- LinkedIn URL and portfolio or Git URL
- Primary email and fallback email (some ATS forms reject a custom domain)
- Which job sites they already use, including LinkedIn and Indeed
- The login email for each of those sites

Set up the Vault first. Those job sites need to be signed in. If they have no account on a site they want to use, walk them through creating one, then get them logged in. Passwords stay in the Vault. `vault-logins.md` stores site, username, and Vault item name only.

## 2. Résumé upload

One or more `.docx`, `.pdf`, or Markdown résumés. The installer copies the canonical file into `<workspace>/resumes/master/` and runs a plain-text parse check. Originals are not moved or edited. The copy is verified by size and checksum.

## 3. Workspace location

A folder on this computer, for example `~/Documents/JobSearch` or a synced-drive path. The installer creates `db/jobs.db`, `resumes/master/`, `resumes/variants/`, `prep/`, `dashboard/`, `sync/`, `rules/`, `searches/`, and the career archive. Names can be changed in `workspace.json`.

## 4. Target roles and career level

- Target titles
- The label you use for your stage (the presets do not force one)
- Must-have skills and stretch skills

If the person is unsure of target titles, do not wait for the search-setup wizard. Offer 5-8 titles drawn from their résumé plus currently active postings in their location. The first job-search list can be a generic web search or Google for jobs matching those titles. Open each posting, skip 404 or 410 pages, and show a few live examples with links. On an aggregator listing, treat the listed employer and salary with caution: the description may name a different employer. Save only titles they confirm to `target_roles`. If `target_roles` is still empty after this section, stay on title discovery. Do not treat the search as ready. That first search also starts setting up the job-search sites on the agent's computer so later searches can run signed in. The wizard can still run after onboarding to calibrate saved searches.

## 5. Logistics and exclusions

- Geography and work mode (on-site, hybrid, remote)
- Compensation floor
- Work-authorization notes you want remembered (not a government ID)
- Industries, employers, travel, or other exclusions

## 6. Weekly OKR targets

Defaults ship inside the preset: applications, networking touches, prep sessions, or the preset's own metric keys. Edit the numbers now or later in `profile.json`. Networking touches count calls, texts, emails, and LinkedIn notes the user actually sent.

## 7. Voice

Tone (direct, warm, analytical, enthusiastic) and phrases to avoid. Drafts follow this. Sends still wait for approval.

## 8. Third-party collaborators (optional)

Email addresses or domains for a university career center, a coach, or an external applier. Their submissions are stored as `applications.source=third_party` with the original recipient header. Use example addresses in demos. Use your real collaborator's address only in your private workspace, which is not part of the public kit.

## 9. Profile archetype

Choose one: `recent-grad`, `career-switcher`, `individual-contributor`, `executive`, or `custom`. Optional `combine_archetypes` merges extra folders and questions. The primary preset keeps calibration, résumé order, and OKR defaults. Every default can be edited after install.

## 10. Career archive

Default path: `<workspace>/career-archive/`. Confirm or rename subfolders. `90-private/` is never indexed. Then copy in what you have. The installer does not take the originals.

Everyone can add past résumés, offer or appointment letters, reviews, certificates, portfolio pieces, and awards.

- Recent graduates: class projects, papers, capstone, coursework, letters, internships, competitions, club or volunteer roles.
- Career switchers: proof of transferable skills, courses, freelance or volunteer work in the new field (`45-transferable-and-freelance/` when that preset is selected).
- Individual contributors: project write-ups and technical samples (`55-technical-samples/` when that preset is selected).
- Executives: leadership results that have a source, board material and press you are allowed to share (`15-leadership-outcomes/`, `65-board-and-press/`).

The indexer prints document-backed claims and leaves gaps in `v_evidence_gaps` (for example, no letter yet).

## 11. Search-setup wizard

On by default for recent-grad and career-switcher. Off by default otherwise. Set `launch_search_wizard` to choose. The wizard reads the archive, calibrates queries, test-fetches sources into `search_queue`, and saves target companies. It does not submit applications. People who already know their titles can skip title discovery and type the titles in section 4. People who are unsure still get the live title-discovery fallback in section 4 during the interview. The wizard remains the later step that locks calibrated searches.

## 11a. Sources you already use

Paste saved board searches, company career pages, niche boards, university portals, or ATS boards. Each one is test-fetched. Passing sources are enabled. Blocked or irrelevant ones stay in the queue with notes.

## 12. Modules

Toggle skills in the preset's `modules_default` or in the config's `modules` object: résumé builder, discovery, local board helper, networking drafts, inbox triage, interview prep, search wizard, weekly OKR review, third-party attribution, mobile call logging.

## 13. Network and local employers

Who do you know (alumni, family, friends, professors, former colleagues), and which local employers matter? The answers seed `is_local`, `has_warm_contact`, `target_tier`, and the networking OKR. Outreach is drafted for you to send.

## After install

1. Connect email and calendar. Consumer Outlook and Hotmail (`hotmail.com`, `outlook.com`, `live.com`) are read, file, and draft only. API sends from those mailboxes often bounce with `550 5.7.501`. Save the draft and press Send yourself, or send from another connected mailbox.
2. Job-site and ATS logins belong in the Vault from initial setup: LinkedIn, Indeed, other boards they use, and per-company Workday, Greenhouse, Lever, Ashby, iCIMS, Taleo, and ADP accounts. Those sites need to be signed in. Also store legal name, address, phone, work authorization, and graduation date there if you do not want them in `profile.json`.
3. Import `rules/gmail-filters.xml` or review `rules/outlook-rules.ps1` to create `Job Search / Notifications`, `Job Search / Follow Ups`, and `Job Search / 3rd Party`.
4. After a recruiter call, send two sentences. Example: "Just finished a 15-minute screen with Reese Calder at Northstar Analytics for the Junior Data Analyst role. Next step is a SQL screen on Tuesday at 2:00 PM. They stated $72,000–$85,000." The operator records a call-log fact, a compensation fact (not an offer), and the next step, then queues a laptop sync if the computer is offline.

Open `dashboard/index.html` in a browser when you want the funnel, the weekly pace, and the ranked pipeline.
