---
name: inbox-triage-and-tracker-sync
description: Triage job mail before scanning boards or applying, then keep the fact ledger in sync with sourced inbox events.
---

# Skill: inbox triage and tracker sync

Triage job mail before scanning boards or applying. A quiet inbox is what keeps the fact ledger honest.

## Incremental read

Store the last successful filing time in the workspace as `sync/last_filing_run.txt`. On the next run, request messages since that timestamp minus one hour. Page through them in batches of about 10 to 15. Do not rescan the whole mailbox.

## Two buckets

1. `Job Search / Notifications` — automated confirmations, ATS receipts, portal pings, and rejections. File them and mark them read.
2. `Job Search / Follow Ups` — a person wrote: recruiter, hiring manager, coordinator, interview invite, or a request for information. Leave these for a draft reply.

Optional third label: `Job Search / 3rd Party` for a career center, coach, or external applier. Starter rules live in `rules/outlook-rules.ps1` and `rules/gmail-filters.xml`. They route `no-reply` senders and known ATS mail hosts toward Notifications. Review the rules before installing them. They do not send mail.

## Attribution

Set `applications.source` from the original recipient headers: `To`, `X-Original-To`, `Delivered-To`, `X-Forwarded-To`. A message that arrived via the career-center address is `third_party` even if it was later moved into the user's inbox. Record that address in `original_to_header`. Never infer the source from the folder name.

Before inserting an opportunity, dedupe on company plus title and on URL across user, bot, referral, and third-party rows.

## Facts from mail

- A receipt or a confirmation screen can support status `applied` with `source_type=email` or `application` and a message id in `source_ref`.
- A rejection email can support status `rejected` when the sender is the counterparty and the source ref points at that message.
- An offer email can support status `offer` and an `offer` fact. A counterparty offer without an email source is refused by `record_fact.py`. Say so, and ask the user to save the email.
- An interview invite supports interview value `scheduled`. It does not support `held`. Ask the user after the meeting time.
- Do not mark `ghosted` from silence alone unless the user says the role is stale.

Write each of those through `record_fact.py`. Then run `provenance_check.py`. Recent violations stop the sync until they are sourced or corrected.

## Calendar

Read events from yesterday through ten days ahead. Match invites to threads. Flag a double-book or an invite that has no fact yet. Do not edit the calendar unless the user approves that change.

## Sync and dashboard

Queue the new rows. If the laptop is online, `sync.py prepare`, `apply`, and `ack`, and read both columns of `SYNCRESULT`. If it is not, run `sync.py offline` and tell the user:

> You have N unsynced updates queued—log into your laptop when you're back so I can sync your local database and HTML dashboard.

Rebuild the HTML dashboard either way so the local file matches the database you just wrote. Consumer Outlook and Hotmail mailboxes stay draft-only on the way out (`550 5.7.501`).
