---
name: ats-resume-builder
description: Build and tailor résumés from the career archive and the master file without inventing metrics, tools, titles, or outcomes.
---

# Skill: ATS résumé builder

Build and tailor résumés from the career archive and the master file. The master is canon. This skill never invents a metric, a tool, a title, or an outcome.

## Before writing

1. Read `profile.json` → `resume_section_order`. Use that order. A recent-grad preset may put Education and Projects ahead of Experience. An executive preset may lead with Leadership. Do not reorder because of an assumption about seniority.
2. Read `career-archive/archive-index.json` and `v_evidence_gaps`.
3. Mine document-backed claims: projects, papers, reviews, letters, certificates, transcripts, internships. Map every proposed bullet to an archive path. Link the chosen bullets in `claim_evidence` with `used_in=resume`.
4. If a bullet wants a number the archive does not contain, ask the user. Leave the bullet out until they answer. Do not round, estimate, or borrow a figure from a similar story.
5. Claims with `verification=unverified`, and résumé lines whose `claim_evidence.evidence_id` is null, stay out of the file. Show them to the user as gaps.

## Canonical shape

- One column. Standard headings the preset's section order names, falling back to Summary, Experience, Education, and Skills only when the preset's list is empty.
- Reverse-chronological entries inside each section.
- Contact details in the body, not in a header, footer, or text box.
- No tables used for layout, no icons, no text inside images.
- Dates, employer names, and titles in their own plain lines so a parser reads them in order.

## Parse check

Run `install.py`'s plain-text extraction on the master (it already checks `.md`, `.docx`, and `.pdf` via `pdftotext` when that program is installed). Confirm the contact line, each date, each title, and the bullets survive in reading order. Flag broken dates and filler that says nothing. Do not flag ordinary domain words such as governance, architecture, or strategy.

## Variants, only when the user asks

For a role whose skills fit and experience fit are both at least 4, and only after the user asks for a variant:

- The headline may mirror the posting title when that title is true of the user's background.
- Phrase bullets so true overlap with the posting is easy to see. Do not stuff keywords the archive does not support.
- A cover letter, when the posting asks for one, is at most two paragraphs. The first says why this role fits the user's stated interests. The second gives proof from the archive and asks for an interview.
- Save approved files as `<First>_<Last>_Resume_<Company>_<Role>_<MmmYY>.docx` and the same stem as `.pdf`, in the company prep folder and in `resumes/variants/`. Verify both paths exist and the sizes are non-zero. Do not overwrite `resumes/master/`.

## Form fill

When an ATS form asks for work history, copy employer, title, dates, and the short role summary from the master, verbatim. Do not tighten or embellish inside the form.

Thin work history is not a reason to pad Experience. Use the sections the preset named, built only from archive evidence.
