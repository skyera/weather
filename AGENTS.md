# Agent Instructions

Instructions for agents working on the Scripture & Skies weather station.

For any issue, feature, review or change:

1.  **Research** the request and the code to find the root cause.
2.  **Show the plan** before changing code.
3.  **Wait for approval** unless the user has given auto-approval.
4.  **Implement** small, focused changes with clear error handling.
5.  **Verify** the change. Never assume it works.

## Project

| Path                   | Purpose                                      |
|------------------------|----------------------------------------------|
| `app.py`               | Flask routes, data sources, SQLite, camera   |
| `bme280.py`            | BME280 sensor driver (I2C)                   |
| `templates/html.html`  | `/`, server-rendered dashboard               |
| `templates/index.html` | `/modern`, JavaScript dashboard              |
| `*.json`               | Local content (movies, tips, algorithms)     |

*   Production runs `gunicorn --workers 2 app:app` as the
    `scripture-skies` service. Locks and caches are per worker.
*   The deployment host is `raspberrypi.local`, with the project in
    `~/test/weather`. It runs **Python 3.7**: do not use newer syntax or
    library features (for example `:=`).
*   On that host, `speedtest` is the Ookla CLI in `/snap/bin`, which a
    non-interactive SSH shell does not have on its `PATH`.
*   The camera and sensor differ between machines. Check which tools exist
    on the machine in question before drawing conclusions.

## Side Effects to Know Before Testing

*   Importing `app.py` creates `weather_history.db` beside it, loads the
    sensor driver and starts a background sampler. Test on a copy in a
    temporary directory, with a stub `bme280` module, and set
    `WEATHER_SAMPLER=0` to keep the sampler off.
*   `GET /` and `GET /api/data` can write a sensor reading to the database.
*   `POST /api/capture` and `/html/capture` take a photo and write files.
*   `POST /api/speedtest` and `/html/speedtest` use real bandwidth.
*   SQLite's `CURRENT_TIMESTAMP` is **UTC**. Do not compare it with local
    time.

## Questions and Checks

*   Inspect with read-only commands first. Never guess state.
*   Answer the question first, then give the cause and the evidence.
*   List the decisive commands, each with a one-line result.
*   Do not change files or system state unless asked.

## Changes and Fixes

Present these, then stop and wait:

1.  The problem, with a reproduction or evidence.
2.  The root cause, with `file:line` references.
3.  The design, including error messages.
4.  The verification plan.
5.  Sample output or a mockup, if something visible changes.
6.  One recommendation, and a before/after diff.

| Command                  | Meaning                                      |
|--------------------------|----------------------------------------------|
| `next`                   | Present the next issue. Do not change files. |
| `doit` / `do it`         | Implement and verify. Do not commit.         |
| `commit`                 | Commit locally. Do not push.                 |
| `push`                   | Push local commits.                          |
| `ship`, `fix it`, `fix #N` | Implement, verify, commit and push.          |

*   One commit per issue.
*   If verification fails, report the output and do not commit or push.
*   Pushing is not deploying. Change or restart the deployment host only
    when the user asks.
*   After a commit or push, show the real commit, push and branch status.

## Code Style

*   Prefer readable code over compact code. One statement per line.
*   Four-space indentation. Keep lines to 80 characters where possible.
*   Use descriptive names that include units where they matter.
*   Keep functions focused and prefer early returns.
*   Comment intent and constraints, not what the next line does.
*   Keep formatting changes within the task's scope.
*   **Python**: use context managers, and name encodings for text files.
*   **Templates and JavaScript**: treat all external text as untrusted.
    Use `textContent` or escaping, never raw `innerHTML`.
*   **Shell**: quote variables and use one logical command per line.

## Errors

*   Never hide the real error behind a generic "Failed".
*   Say what failed, why, and how to fix it.
*   Never store or show fallback values as if they were real readings.

## Verification

Run the tests with `python3 -m unittest discover -s tests`. They need
Flask and `pytz`. Add tests with new behavior.

| Change type    | Minimum verification                                |
|----------------|-----------------------------------------------------|
| Bug fix        | Reproduce the failure, then show that it passes     |
| Feature        | Add a test and inspect real output                  |
| Error handling | Trigger the failure and check the exact message     |
| Dashboard      | Load the page and check what it displays            |
| Docs only      | Check that facts and commands are still correct     |

Run `git diff --check` before finishing. End with the real results, and say
what was not tested:

```
Verified:     <command> -> <result>
Not verified: <what and why>
```
