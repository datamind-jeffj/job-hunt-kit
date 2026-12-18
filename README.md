# job-hunt-kit

A portable, privacy-first job-search operating system. Prompts, skills, rules, and the database schema travel with the repository. Your résumés, career archive, SQLite file, and dashboard stay in a workspace you choose. Credentials stay in a password manager.

The kit adapts to a profile archetype instead of assuming one career stage. `recent-grad`, `career-switcher`, `individual-contributor`, `executive`, and `custom` each bring their own archive folders, intake questions, level calibration, résumé section order, and weekly targets. Those defaults live in `templates/folder-presets/*.json`. Modules read the JSON. You can rename folders, rewrite questions, combine archetypes, and change targets without editing Python.

Core scripts (`install.py`, `db/record_fact.py`, `db/provenance_check.py`, `db/sync.py`, `dashboard/build_dashboard.py`, `archive/archive_indexer.py`) use the Python 3.10+ standard library only.

The people, employers, and messages in `examples/demo-recent-grad/` are fictional. They exist so the dashboard and the tests can be checked in public without anyone's real search.

## Architecture

Portable intelligence is the repository. User state is the workspace.

```text
job-hunt-kit/                         examples stay fictional and public
├── install.py                        questionnaire, folders, jobs.db, smoke test
├── prompts/                          Grok Bot, Claude, ChatGPT, search wizard
├── skills/                           seven procedures the agent follows
├── db/schema.sql                     tables plus 11 views
├── db/record_fact.py                 single writer, lock, backup, provenance
├── db/provenance_check.py            fails on unsourced status in the last 7 days
├── db/sync.py                        offline queue, idempotent upserts, two-sided counts
├── archive/archive_indexer.py        checksums and claims; skips 90-private/
├── dashboard/build_dashboard.py      one static HTML file, no network assets
├── scripts/local_board_export.py     residential-IP or saved-page export
├── scripts/kit_updates.py            daily check, then download and install
├── scripts/log_issue.py              public issue draft with no personal info
├── rules/                            Outlook and Gmail filing starters
└── templates/folder-presets/*.json   archetype behavior

<workspace>/                          yours, not committed by the demo
├── profile.json                      targets, weights, voice; no passwords
├── workspace.json                    folder map, preset, enabled modules
├── db/jobs.db
├── career-archive/                   copies only; 90-private/ is never indexed
├── resumes/master/                   canonical résumé, never silently rewritten
├── resumes/variants/
├── searches/
├── prep/<id>-<slug>/                 JD.md, dossier.md, interviewers.md, notes.md
├── dashboard/index.html
└── sync/
```

```mermaid
flowchart LR
  subgraph kit [Repository]
    prompts[Prompts and skills]
    schema[schema.sql]
    writer[record_fact.py]
  end
  subgraph workspace [Your computer]
    archive[career-archive]
    db[(jobs.db)]
    html[dashboard/index.html]
  end
  prompts --> writer
  schema --> db
  archive --> writer
  writer --> db
  db --> html
  writer --> queue[sync_queue]
  queue --> laptop[(laptop jobs.db)]
```

Phone and car views on Grok Bot read the same figures after a triage or a call log. The laptop file is the offline copy. When the laptop is unreachable, writes still commit and `sync_queue` keeps them pending.

## Five-minute quickstart

A new Grok bot can do the setup. Paste `prompts/grok-bot.md` into the bot, then say:

```text
i need a new job - download and install https://github.com/datamind-jeffj/job-hunt-kit
```

The bot acts as the job coach. It requests approval when a step needs file, Vault, mail, or calendar access. It installs Python 3.10 or newer when the PC does not have it, and it downloads the kit into `%USERPROFILE%\job-hunt-kit-app`. If the job folder already has files, the kit goes in `<job folder>\job-hunt-kit-app`. You name the job folder, or you include that path in the first message. On Windows the coach runs `python`. On macOS or Linux it runs `python3`. The bot builds the tracker, copies your career files in, builds the dashboard, interviews you, and writes job-site account names to `vault-logins.md`. Passwords stay in the Vault.

On a Windows PC, the same start is one downloaded file. Git is not required:

```text
https://github.com/datamind-jeffj/job-hunt-kit/raw/main/scripts/Start-JobHunt.cmd
```

Download `Start-JobHunt.cmd` and open it. It fetches `scripts/Start-JobHunt.ps1`, installs Python if needed, and prints `KIT_READY`. Then give the coach the folder path.

You can personalize the job folder, the questions, and the wording. A setup bug or any other systematic kit issue goes to the public repository. Draft it with `scripts/log_issue.py`. The draft records the date and time, describes the issue, and says why it belongs in the published codebase. It includes no personal information. Open that issue on `https://github.com/datamind-jeffj/job-hunt-kit`. If the fix belongs in the kit, send it as a pull request. Do not upload the job folder.

The coach checks `https://github.com/datamind-jeffj/job-hunt-kit` for published updates at setup and then at most once a day. `python3 scripts/kit_updates.py sync --kit <kit folder>` downloads a newer kit and installs it in the kit folder. The job folder stays as it is.

A machine that already has Git and Python can clone the kit and run `python3 install.py`. `scripts/Install-JobHuntKit.ps1` is the sample-test installer. Its default sequence builds the fictional Casey Nguyen workspace, which is the empty-context check, and it does not set up a real search.

From a checkout, the same manual path is:

```bash
git clone https://github.com/datamind-jeffj/job-hunt-kit.git job-hunt-kit
cd job-hunt-kit
python3 install.py
```

The installer asks for contact details, a workspace path, an archetype, targets, and weekly numbers. It creates the folders, initializes `jobs.db`, copies the email-rule starters, indexes whatever is already in the archive, and writes `dashboard/index.html`.

Non-interactive install:

```bash
python3 install.py --non-interactive --config my-answers.json
```

Then copy evidence into the archive (the kit never moves originals), re-index, and rebuild the dashboard:

```bash
python3 archive/archive_indexer.py \
  --archive "$WORKSPACE/career-archive" \
  --db "$WORKSPACE/db/jobs.db" \
  --workspace "$WORKSPACE"
python3 dashboard/build_dashboard.py \
  --db "$WORKSPACE/db/jobs.db" \
  --out "$WORKSPACE/dashboard/index.html"
```

Open the HTML file in a browser. Record later changes with `python3 db/record_fact.py` rather than editing the database by hand. After inbox triage, run `python3 db/provenance_check.py --db "$WORKSPACE/db/jobs.db"`.

Reproduce the fictional class-of-2026 showcase:

```bash
python3 examples/demo-recent-grad/run_demo.py
```

That command sets `JOBHUNT_TODAY=2026-12-18`, rebuilds the demo workspace, and refreshes `examples/demo-recent-grad/dashboard.html`.

### Fresh bot, empty context

Use this when you want to prove setup with no prior user. The sequence does not open email, calendar, a vault, or `examples/demo-recent-grad/`. It deletes only `examples/fresh-bot/workspace/`, installs fictional seeker Casey Nguyen from `examples/fresh-bot/blank-config.json`, and checks that the new database does not contain the sample persona.

```bash
python3 examples/fresh-bot/run_fresh.py
```

A bot with no chat history can follow [`examples/fresh-bot/SEQUENCE.md`](examples/fresh-bot/SEQUENCE.md) and [`prompts/fresh-bot.md`](prompts/fresh-bot.md). Success prints `FRESH_OK`. The dashboard is `examples/fresh-bot/workspace/dashboard/index.html` (that workspace is gitignored).

## Platform setup

<details>
<summary>Grok Bot</summary>

1. Add `prompts/grok-bot.md` as the bot instructions and `skills/*.md` as skills.
2. Connect email and calendar. Consumer Outlook and Hotmail (`hotmail.com`, `outlook.com`, `live.com`) are read, file, and draft only. API sends from those mailboxes often bounce with `550 5.7.501`. The user presses Send, or mail goes out through a different connected mailbox.
3. Put ATS logins in the platform Vault. Do not paste them into `profile.json`.
4. Point the bot at the workspace. After each triage or call, it runs `record_fact.py`, `provenance_check.py`, `sync.py`, and `build_dashboard.py`, and refreshes the Canvas page from the same numbers.

</details>

<details>
<summary>Claude</summary>

1. Use `prompts/claude.md` as Project instructions.
2. Add `skills/*.md` as project knowledge or slash commands.
3. Run the Python scripts in the workspace with Claude Code or a local terminal. The HTML dashboard is the view you open on the laptop.

</details>

<details>
<summary>ChatGPT</summary>

1. Create a Custom GPT with `prompts/chatgpt.md`.
2. Upload `skills/*.md` as knowledge.
3. Keep the database on your computer. The GPT proposes commands; you run `install.py`, `record_fact.py`, `sync.py`, and `build_dashboard.py` locally and paste the output back.

</details>

Full intake, vault, and mailbox-folder notes are in `templates/onboarding-questionnaire.md`.

## How a persona changes the kit

| Archetype | Extra archive folders | Résumé order starts with | Wizard default | Weekly metrics |
| --- | --- | --- | --- | --- |
| Recent grad | the eight base folders only | Education, Projects | on | applications 12, networking touches 5, prep sessions 2 |
| Career switcher | `45-transferable-and-freelance/` | Skills, Projects | on | targeted applications, informational interviews, skill milestones |
| Individual contributor | `55-technical-samples/` | Experience, Skills | off | quality applications, referrals, technical screens |
| Executive | `15-leadership-outcomes/`, `65-board-and-press/` | Leadership, Experience | off | recruiter conversations, warm introductions, pipeline reviews |
| Custom | base folders only | Summary, Experience | off | one user-defined weekly action |

Level cues and year ceilings live in each preset's `level_calibration`. A null ceiling means the wizard does not invent a year cutoff. Combine archetypes with `combine_archetypes` in the install config: extra folders and questions are added; the primary preset keeps calibration, résumé order, and OKR defaults. Rename an archive folder in `workspace.json` and on disk, and the next index follows the new name. `90-private/` stays unindexed.

## Guardrails

| # | Failure the rule prevents | Permanent rule |
| --- | --- | --- |
| 1 | Raw SQL updates erase history and leave a status with no source | Single-writer ledger. `record_fact.py` locks, backs up, appends a fact, and updates current state in one transaction. `said_by=unknown` is refused. A counterparty offer requires an email source. |
| 2 | Offline syncs and file copies report success without landing | Pending rows stay in `sync_queue`. `sync.py` prints `SYNCRESULT` with row counts from both databases. Copies are checked at the destination path. |
| 3 | Forwarded mail creates duplicate applications and the wrong source | Triage first. Attribute source from recipient headers, not folder names. Dedupe on company plus title and on URL. |
| 4 | Invented names, inflated skills, or a "submitted" that never happened | Zero fabrication. An email invite is `scheduled`, not `held`. Submission waits for a receipt or a confirmation screen. |
| 5 | Mail goes out early, or consumer Outlook bounces it | Draft first. The user approves the recipient and the body. Consumer Outlook and Hotmail stay draft-only (`550 5.7.501`). |
| 6 | The master résumé is overwritten, or an ATS form is paraphrased | Master file is read-only. Variants are new files. Work-history fields are copied verbatim. Approved `.docx` and `.pdf` pairs are verified on disk. |
| 7 | Title-only matches and a pile of applications at one employer | Score skills and required experience separately. Cap direct employers at 2 applications. Honor the user's exclusions. |
| 8 | LinkedIn automation or hammering a blocked board | Never auto-connect or auto-message. On a block, captcha, or 2FA prompt, stop. Use `scripts/local_board_export.py` on the user's computer. |
| 9 | National boards hide local employers and people you already know | `is_local`, `has_warm_contact`, `careers_url`, and `target_tier` are first-class. Pair warm-company applications with outreach the user sends. `networking_touches` is a weekly OKR. |
| 10 | A query goes live before anyone looks at the results | Test-fetch with the user. Enable passing sources in `search_queue`. Keep failed and blocked rows, with notes, disabled. |

The same ten rules are the operating instructions in `prompts/grok-bot.md`, `prompts/claude.md`, and `prompts/chatgpt.md`.

## Live test run showcase

Persona: **Jordan Morales**, B.S. Data Science and Computer Science, State University, class of 2026, Austin, Texas. Open to Austin hybrid or on-site work, or remote work in the United States. Targets: Entry-Level Data Analyst, Junior Data Engineer, Associate BI Developer, floor $70,000. Email in the demo is `jordan.morales@example.com`. Every company and contact below is invented.

The run is `examples/demo-recent-grad/run_demo.py`. It installs the recent-grad preset, indexes a synthetic archive, flags level traps, locks two searches, fills 18 opportunities at 14 companies, logs 11 networking touches, syncs to a second database, and writes the dashboard. As of the frozen clock **2026-12-18**.

### Funnel

Cumulative stages, then current outcomes. Conversion is the stage divided by the previous stage. Rejected and ghosted are divided by applied.

```text
Discovered  ██████████████████  18
Applied     ██████████████      14   77.8% of discovered
Screen      ██████               6   42.9% of applied
Interview   ███                  3   50.0% of screen
Final       ██                   2   66.7% of interview
Offer       █                    1   50.0% of final
Rejected    ████                 4   28.6% of applied
Ghosted     ██                   2   14.3% of applied
```

| Source | Discovered | Applied | Screen | Interview | Final | Offer | Rejected | Ghosted |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| All | 18 | 14 | 6 | 3 | 2 | 1 | 4 | 2 |
| User | 8 | 5 | 2 | 1 | 0 | 0 | 2 | 0 |
| Bot | 4 | 3 | 1 | 0 | 0 | 0 | 0 | 2 |
| Referral | 3 | 3 | 2 | 2 | 2 | 1 | 0 | 0 |
| 3rd party | 3 | 3 | 1 | 0 | 0 | 0 | 2 | 0 |

The offer is the Northstar Analytics junior analyst role. The offer fact is sourced to an email. Referral is the only source that reached a final round. Both ghosted applications came through the bot. No direct employer has more than two applications. Northstar and Bluebonnet each have two.

### Ranked active pipeline

Priority is overall fit times the company score. Rejected and ghosted roles are excluded.

| Priority | Company | Role | Skills / experience | Stage | Warm contacts | Next step |
| ---: | --- | --- | --- | --- | ---: | --- |
| 24.0 | Northstar Analytics | Junior Data Analyst | 5 / 4 | offer | 3 | Review the written offer and reply by 2026-12-22 |
| 23.0 | Bluebonnet HealthTech | Entry-Level Data Analyst | 5 / 4 | final | 2 | Send thank-you notes and wait for the panel decision |
| 18.4 | Bluebonnet HealthTech | BI Analyst | 4 / 3 | applied | 1 | Wait for a recruiter screen |
| 18.0 | Hill Country Civic Data | Data Analyst | 5 / 4 | applied | 1 | Send the capstone portfolio link to Samira El-Sayed |
| 16.8 | Cedar Creek Logistics | Junior Data Engineer | 4 / 3 | interview | 1 | Technical interview on 2026-12-21 at 10:00 CT |

### Weekly OKRs

Targets: 12 applications, 5 networking touches, 2 prep sessions. Four completed weeks are snapshots. The week of 2026-12-14 is the live count.

| Week of | Applications | Networking touches | Prep sessions |
| --- | ---: | ---: | ---: |
| 2026-11-16 | 3 | 3 | 1 |
| 2026-11-23 | 4 | 1 | 0 |
| 2026-11-30 | 3 | 3 | 2 |
| 2026-12-07 | 3 | 2 | 1 |
| 2026-12-14 (live) | 1 | 2 | 0 |

### Archive and evidence

The indexer recorded checksums for the internship note, coursework summary, capstone, ETL README, civic dashboard, research abstract (stored as a paper), letter from Professor Adele Okonkwo, reference list, certificate, portfolio note, and campus data club note. A generated `.docx` of the internship was extracted as text. `90-private/do-not-index.txt` is still on disk and does not appear in `archive-index.json` or in `evidence`. Fixture originals were unchanged.

The capstone bullet and one interview story link to `capstone-transit-ridership.md` through `claim_evidence`. This unsupported line is the gap in `v_evidence_gaps`: "Cut warehouse costs by 37 percent as the lead engineer on a forty-person data platform."

### Search-setup wizard

Full transcript: `examples/demo-recent-grad/wizard-transcript.md`.

Step 1. The index found SQL, Python, pandas, Tableau, and Power BI. Jordan confirmed healthcare or civic analytics, Austin hybrid or on-site or United States remote, and about 0–1 years (one summer internship plus academic projects). Title families: Data Analyst, Junior Data Engineer, BI Analyst, Analytics Associate, and new-grad rotational programs.

Step 2. A 25-posting fictional corpus included five early-career labels that ask for 3–5 years. All five were flagged:

- Entry-Level Data Analyst, 5 years
- Junior Data Engineer, 4 years
- Entry Level BI Analyst, 3 years
- Associate Data Analyst, 5 years
- New Grad Data Analyst, 3 years

Jordan voted on 10 postings: six up, four down. Three refinement rounds went 25 → 17 → 12. The locked query, approved and active in `saved_searches`:

```text
("data analyst" OR "data engineer" OR "bi analyst" OR "analytics associate" OR "bi developer")
AND SQL AND (Python OR pandas) AND (Tableau OR "Power BI")
NOT (senior OR staff OR principal OR director OR vp OR "head of" OR "3+ years" OR "4+ years" OR "5+ years")
```

A second locked search covers junior data engineer titles. The level filter stores the recent-grad ceiling of 2 years and the preset's cues. Nothing was submitted during setup.

### Search queue

Five user-supplied fixtures were test-fetched. Passing sources were enabled. The senior-only niche board failed. The ATS fixture was blocked. Both stayed in the queue with notes and `enabled=0`. Enabled rows were run on 2026-12-18. `v_search_queue_status` shows:

| Source | Type | Status | Enabled | Last run found |
| --- | --- | --- | ---: | ---: |
| Saved early-career board search | saved board search | passed | yes | 3 |
| Hill Country Civic Data careers | company careers | passed | yes | 2 |
| Northstar Analytics careers | company careers | passed | yes | 1 |
| Niche board that returned senior roles | niche board | failed | no | — |
| ATS board that blocked the fetch | ATS board | blocked | no | — |
| Locked early-career boolean | boolean query | passed | yes | 12 |
| Locked junior data engineer boolean | boolean query | passed | yes | 1 |

### Target companies

Eight companies are `is_target=1` and visible in `v_target_companies`.

| Company | Where | Tier | Local | Warm | ATS | Careers page |
| --- | --- | --- | --- | --- | --- | --- |
| Northstar Analytics | Austin | A | yes | yes | greenhouse | `https://careers.example/northstar-analytics` |
| Bluebonnet HealthTech | Austin | A | yes | yes | lever | `https://careers.example/bluebonnet-healthtech` |
| Sunbelt Retail Group | Austin | A | yes | yes | icims | `https://careers.example/sunbelt-retail-group` |
| Hill Country Civic Data | Austin | A | yes | yes | greenhouse | `https://careers.example/hill-country-civic-data` |
| Lighthouse Education Labs | US remote | A | no | no | smartrecruiters | `https://careers.example/lighthouse-education-labs` |
| Cedar Creek Logistics | Austin | B | yes | no | ashby | `https://careers.example/cedar-creek-logistics` |
| Redwood FinTech | US remote | B | no | no | workday | `https://careers.example/redwood-fintech` |
| Switchgrass Energy | Austin | B | yes | no | lever | `https://careers.example/switchgrass-energy` |

### Local and warm-network views

`v_local_warm_targets` returns the six local companies. Four have a warm contact: Marlow Ibarra (alumni, Northstar), Priya Raman (alumni, Bluebonnet) and Professor Adele Okonkwo, Theo Marlow (family, Sunbelt), and Samira El-Sayed (former colleague, Hill Country). Each local row has a careers URL, a tier, and `last_careers_check_at` of 2026-12-17. The Hill Country careers-page check is what surfaced the Data Analyst application and the unapplied Analytics Associate posting, which were not in the national board sample.

`v_networking_activity` counts 11 touches across phone, email, LinkedIn, SMS, and video, including two referral asks. Six applications sit at warm-contact companies. Five of them have an outbound touch within 48 hours, so the paired-outreach rate is **83.3%**. The unpaired one is the Northstar Analytics Associate application. Two follow-ups are overdue (Professor Okonkwo, due 2026-12-12, and Samira El-Sayed, due 2026-12-17). Six outreach drafts for those warm-company applications are on disk and marked **not sent**.

An offline recruiter call on 2026-12-18 logged a next step for Redwood FinTech ("SQL technical screen on Tuesday at 2:00 PM CT") and a stated range of $74,000–$82,000 as compensation, not an offer. `sync.py offline` printed the pending-queue reminder. Prepare, apply, and ack against a second database printed `MATCH`, and the pending count returned to 0. Provenance stayed at zero recent violations. `record_fact.py` still refuses `said_by=unknown`, a counterparty offer that is not from email, and an interview marked held from an email invite alone.

### Dashboard preview

These pictures are of the committed sample file [`examples/demo-recent-grad/dashboard.html`](examples/demo-recent-grad/dashboard.html). They are not a screenshot of a connected account. The file is self-contained: system fonts, one stylesheet, one inline script, no CDN, no `@import`, no external images.

![Sample dashboard overview: OKRs, all-source funnel, and conversion table](examples/demo-recent-grad/snapshots/overview.png)

The light overview shows weekly OKR cards for networking touches (2 of 5), applications (1 of 12), and prep sessions (0 of 2). The all-source funnel is 18, 14, 6, 3, 2, 1, plus 4 rejected and 2 ghosted. The conversion column shows 77.8, 42.9, 50.0, 66.7, 50.0, 28.6, and 14.3.

![Referral filter on the sample funnel](examples/demo-recent-grad/snapshots/funnel-referral.png)

Source buttons All, User, Bot, Referral, and 3rd Party swap a pre-rendered SVG and table. Referral is the offer. Bot is the two ghosted rows.

![Northstar Junior Data Analyst dossier on the sample pipeline](examples/demo-recent-grad/snapshots/dossier.png)

The ranked table lists Northstar's offer first at priority 24.0. Search filters by company or role. Column headers sort. "Show dossier" unfolds the people on that role and the sourced facts.

![Sample dashboard in the dark theme](examples/demo-recent-grad/snapshots/overview-dark.png)

"Toggle theme" switches light and dark. The page also follows `prefers-color-scheme` until you toggle.

The same page is written to the demo workspace at `dashboard/index.html` when you re-run the script. The workspace database is gitignored; the HTML showcase and these snapshots are committed.

## Tests

```bash
python3 -m unittest discover -s tests -v
python3 examples/fresh-bot/run_fresh.py
python3 examples/demo-recent-grad/run_demo.py
python3 db/provenance_check.py --db examples/demo-recent-grad/workspace/db/jobs.db
python3 dashboard/build_dashboard.py \
  --db examples/demo-recent-grad/workspace/db/jobs.db \
  --out examples/demo-recent-grad/dashboard.html
```

Provenance on the demo database exits 0. The unit tests cover fact refusals, a raw status update that fails the 7-day audit, sync match, archive privacy, all five archetype scaffolds, search traps and fixture statuses, a self-contained dashboard, the local export helper, the public issue draft, the kit update check, and a sanitization scan.

## License

MIT. See [LICENSE](LICENSE).
