# Skill: anti-bot and ATS navigation

Job boards often block cloud hosts. The kit does not dodge those blocks. It moves the fetch to the user's own computer, or it hands the browser to the user.

## Local export helper

`scripts/local_board_export.py` runs on the user's machine. It reads HTML the user already saved, or fetches a URL from that machine's network. It writes JSON and CSV. It does not log in, solve a captcha, or submit an application.

Saved page:

```text
python3 scripts/local_board_export.py --input saved-page.html --out-dir <workspace>/sync --label board
```

Page the user can open from home:

```text
python3 scripts/local_board_export.py --url https://boards.example/saved-search --out-dir <workspace>/sync --label board
```

The agent then scores, dedupes, and ranks the export. Fixture pages in tests use `<article class="posting" data-title="..." data-company="..." data-years="..." data-level="..." data-skills="...">`.

If a test fetch returns HTTP 403, a captcha, or `data-status="blocked"`, set `search_queue.test_status=blocked`, `enabled=0`, and write the note. Offer the helper once. Do not loop.

## Signed-in ATS

Workday, Greenhouse, Lever, Ashby, iCIMS, Taleo, ADP, and similar sites may ask for a login, a captcha, or a second factor.

- Credentials come from the platform Vault at the moment of use. They are not copied into the workspace, the prompt, or the chat log.
- On captcha or a second-factor prompt, stop and hand the browser to the user. Describe the screen. Wait.
- Some portals reject a custom-domain address. The profile has `primary_email` and `fallback_email`. Switch to the fallback only when the form rejects the primary, and record which address was used on the application row.

## After a human confirms submit

Record the application with `source` set honestly (`user` if they clicked submit, `bot` if an approved assistant flow did, `third_party` if a career center or coach did). Store the receipt in the interaction summary and the source ref. Then stop. Do not submit a second time to "make sure."
