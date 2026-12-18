# Fresh-bot setup sequence

This is the setup path for a bot that has no memory of a job seeker and no permission to use a connected account.

## Isolation rules

- Do not open email, calendar, contacts, a vault, or prior chat.
- Do not read `examples/demo-recent-grad/` or any workspace that already exists for someone else.
- Do not copy a name, employer, résumé, or target list from a connected account. The only person in this run is Casey Nguyen, and only because `blank-config.json` says so.
- If a tool offers a mailbox or a saved login, leave it unused.
- Success is the line `FRESH_OK`. Anything else is a failed setup.

## One command

From the repository root:

```bash
python3 examples/fresh-bot/run_fresh.py
```

The runner deletes only `examples/fresh-bot/workspace/`, then performs the steps below. Pass `--workspace` to use another empty folder outside the sample demo.

## What the runner does

1. Load `examples/fresh-bot/blank-config.json` and point `workspace_path` at an empty folder.
2. Run `python3 install.py --non-interactive --config <that file>` and require `SMOKE_OK`.
3. Write one project note under `career-archive/30-projects-and-papers/` and a file under `career-archive/90-private/`.
4. Run `python3 archive/archive_indexer.py` and require the private file to be absent from `archive-index.json`.
5. Insert one fictional employer, Lantern Library Cooperative, and one discovered role through `create_opportunity` with `said_by=user`, `source_type=user_chat`, and a real `source_ref`.
6. Run `python3 db/provenance_check.py` and require exit 0.
7. Flag level-trap postings with the ceiling stored in the new `profile.json`, not a number typed into the runner.
8. Run `python3 dashboard/build_dashboard.py` and require the page to name Casey Nguyen and to stay self-contained.
9. Scan the new workspace for the sample persona and for the sample employers. A hit fails the run.

The dashboard is `examples/fresh-bot/workspace/dashboard/index.html`. That folder is gitignored. Re-running the command deletes it and starts again.
