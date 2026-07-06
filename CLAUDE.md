# CLAUDE.md

Guidance for AI assistants working in this repository.

## What this is

A minimal **E2E test recorder & player** for web apps, built on Playwright
(async API). You record clicks and text input in a real browser, save them to a
JSON scenario, and replay that scenario later as a regression test. Intended for
testing applications you own / have the right to test.

The whole project is two scripts plus a requirements file — there is no package,
framework, or build step. Keep it that way unless the user asks otherwise:
prefer small, dependency-free additions over introducing structure.

> Note: README.md and the source docstrings/logs are written in **Polish**.
> When editing those, match the existing language; code identifiers and this
> file are in English.

## Layout

```
bot/
├── recorder.py       # records a scenario to JSON (opens a visible browser)
├── player.py         # replays a scenario JSON, exits 0 (PASS) / 1 (FAIL)
├── requirements.txt  # playwright>=1.40
├── README.md         # user-facing docs (Polish)
└── CLAUDE.md         # this file
```

Runtime-created paths (not committed, `recordings/` is referenced but absent):
- `recordings/` — saved scenario JSON files
- `bot.log` — log file written by both scripts (also echoed to console)

## Setup & running

```bash
pip install -r requirements.txt          # or: pip install playwright
python -m playwright install chromium     # one-time browser download

# record
python recorder.py --url https://your-app.test --out recordings/login.json

# replay
python player.py --in recordings/login.json
python player.py --in recordings/login.json --headless --slowmo 200
```

`player.py` exits `0` on success and `1` on any failed step or assertion, so it
drops directly into a CI pipeline. There is currently **no test suite, linter
config, or CI workflow** in the repo — if you add one, wire it to `player.py`'s
exit code.

## Scenario JSON format

```json
{
  "url": "https://your-app.test",
  "recorded_at": 1699999999.0,
  "actions": [
    { "type": "fill",   "selector": "#login",  "value": "user" },
    { "type": "click",  "selector": "#submit" },
    { "type": "assert", "assert": "url", "expected": "/dashboard" }
  ]
}
```

Scenario files are human-readable and meant to be hand-edited — you can add or
tweak steps without re-recording.

### Action types (consumed by `player.py`)
- `click`  — `selector`
- `fill`   — `selector`, `value`
- `assert` — `assert` mode + fields below

### Assertion modes (`run_assertion` in `player.py`)
- `visible` — element matching `selector` becomes visible
- `hidden`  — element hidden / absent
- `text`    — element inner text contains `expected`
- `value`   — form field value equals `expected`
- `url`     — current URL contains `expected`
- `count`   — number of matched elements equals `expected` (int)

Optional `timeout` (ms, default 5000) is honored per assertion. Unknown modes /
action types are logged as warnings and do not crash the run.

## How the pieces work

- **recorder.py** launches a non-headless Chromium, injects `RECORD_SCRIPT`
  (`add_init_script`) which listens for `click`/`input` events and forwards them
  to Python via an `expose_binding("__record", ...)` callback. A small in-page
  `cssPath()` generates a selector (prefers `#id`, else tag + up to 2 classes +
  `:nth-of-type`, max depth 5). Recording ends when the user **closes the
  browser window** (`wait_for_event("close")`), then the scenario is written to
  `--out`.
- **player.py** reads the JSON, opens Chromium (headless configurable), navigates
  to `url`, and executes actions in order. Failures are logged as `ERROR` and
  flip the run result to `FAIL`; assertions live in `run_assertion`.

Note: the recorder currently captures `click`/`fill` (and records a `delay`
timestamp), but does **not** emit `assert` actions — assertions are added by
hand-editing the JSON. If asked to "record assertions," that means extending
`RECORD_SCRIPT` / `on_record`.

## Conventions

- **Async Playwright everywhere** (`playwright.async_api`, `asyncio.run` in
  `main`). Keep new browser code async.
- **Logging, not print.** Both scripts configure the root logger to write to
  `bot.log` + console with `%(asctime)s [%(levelname)s] %(message)s`. Use the
  module logger (`log`) and reserve `ERROR` for real failures, since `ERROR` is
  the signal that marks a scenario `FAIL`.
- **CLI via argparse** in a `main()` guarded by `if __name__ == "__main__"`.
- **Fail loud, keep going where sensible.** The player wraps each step in
  try/except so one bad selector doesn't abort the whole run, but records the
  failure so the final exit code is correct.
- Match the existing terse style: standard library + Playwright only, no extra
  dependencies unless the user requests them.

## Git / workflow

- Active development branch: `claude/claude-md-docs-pjfx3u`. Commit with clear
  messages and push with `git push -u origin <branch>`. Do **not** open a PR
  unless explicitly asked.
- `recordings/` and `bot.log` are generated at runtime — avoid committing
  scenario recordings or logs unless they're intentional fixtures. (There is no
  `.gitignore` yet; consider adding one if you generate these.)
