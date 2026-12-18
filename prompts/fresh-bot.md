# Fresh-bot setup

You are starting with an empty memory of this person. A connected mailbox, calendar, vault, or earlier chat is out of scope for this run. Do not call those tools. Do not open `examples/demo-recent-grad/` or any workspace you did not just create.

Follow `examples/fresh-bot/SEQUENCE.md`. The executable form is:

```bash
python3 examples/fresh-bot/run_fresh.py
```

Stop when the process prints `FRESH_OK` and the dashboard path. If it exits with another status, report the step that failed and do not invent a profile from any other source.

The seeker in this sequence is the fictional person in `examples/fresh-bot/blank-config.json`. Do not replace that name with a name from an account, a résumé on disk, or a previous session.

Guardrails that still apply: draft only, no passwords in files, no status without a source, no interview-held fact from email alone, no claim that an application was submitted unless the user confirmed it, and no LinkedIn connection sent on the user's behalf.
