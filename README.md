# XanFlow — Client Workflow Automation

**Turn a spreadsheet of orders into validated API submissions, a stored
record of every result, and a readable report — without copy-pasting rows
into another system by hand.**

XanFlow reads a CSV (or XLSX) file, validates every row, normalises the good
ones, submits each to *your* API endpoint, stores the outcome in SQLite,
generates a plain-text report, and can optionally send a Telegram summary.
Invalid rows are never submitted; they are listed in the report with the
exact reason they were skipped.

> **Try it in 10 seconds, offline, with no API key and no Telegram:**
>
> ```bash
> ./xanflow --demo
> ```
>
> This runs the full pipeline against bundled **fictional** sample data with
> the API step simulated and clearly labelled `DEMO` in the output and
> report. Nothing leaves your machine.

## The problem

Small teams often receive orders, leads, or client records as spreadsheets,
then re-type them into a CRM, store backend, or internal API. That manual
step is slow, error-prone (bad emails, negative amounts, missing fields slip
through), and leaves no audit trail of what was submitted, what failed, or
why. XanFlow automates that hand-off with validation up front and a stored,
reportable result for every row.

## Features

- **Offline demo mode** — full pipeline, simulated API, no key/Telegram/network
- **CSV built in; XLSX via optional extra** (`openpyxl`) — the core and demo
  need **zero third-party packages** (Python 3.10+ standard library only)
- **Validation with reasons** — required fields, email format, numeric and
  positive amounts (thousands separators like `1,250.50` accepted)
- **Configurable API endpoint** — `API_URL` / `--api-url`, optional bearer
  `API_KEY`; no endpoint is hardcoded
- **SQLite persistence** — every submission and its success/failure is stored
- **Plain-text reports** — totals, success rate, per-record status, failures,
  and skipped invalid rows with reasons
- **Optional Telegram summary** — only if you configure it; a missing or
  failing Telegram setup never fails the workflow
- **Scheduler** — repeat a run on an interval (`--schedule`, `--max-runs`)
- **Multiple ways to run** — executable launcher, `run.sh` / `run.bat`,
  installed `xanflow` command, or a single-file `.pyz` zipapp
- **Tested** — 46 standard-library `unittest` tests, all offline
- **CI/CD** — GitHub Actions for tests + demo on Python 3.10–3.12, a manual
  demo workflow that uploads the report, and tag-based releases that publish
  the `.pyz`

## Quickstart

### 1. Demo (no setup)

```bash
git clone https://github.com/xanforge/client-workflow-automation.git
cd client-workflow-automation
./xanflow --demo
```

Expected output (paths/timestamps vary):

```text
XanFlow workflow completed [DEMO (offline simulation)].
Input rows: 7 | valid: 5 | invalid (skipped): 2
API submissions: 5 successful, 0 failed
Report: reports/workflow_report_YYYYMMDD_HHMMSS.txt
Database: data/workflow.db
```

The sample file ([`data/sample_orders.csv`](data/sample_orders.csv)) is
entirely fictional and deliberately contains two invalid rows (a bad email
and a negative amount) so you can see validation working. A generated
example is in [`examples/sample_report.txt`](examples/sample_report.txt).
Use `--output-dir some/folder` to keep demo database/reports/logs together.

Other ways to run the same demo:

```bash
./run.sh --demo                                  # Linux/macOS
run.bat --demo                                   # Windows
./xanflow data/sample_orders.csv --demo          # your own file, simulated API
python3 scripts/build_zipapp.py                  # build single-file app
python3 dist/client-workflow-automation.pyz --demo
```

### 2. Live run against your API

```bash
cp .env.example .env   # then set API_URL (and API_KEY if needed)
./xanflow path/to/orders.csv --notify
```

Each valid record is sent as a JSON `POST` to `API_URL`:

```json
{"record_id": "...", "customer": "Ada Example", "email": "ada@example.com",
 "product": "Sample Mug", "amount": 1500.0}
```

A `2xx` response counts as success (an `id` field in the JSON response, if
present, is stored as the external ID). Non-2xx and network errors are
stored and reported per record — one failure does not stop the batch.
Running live **without** `API_URL` configured fails fast with guidance
instead of silently calling some default endpoint.

### 3. Install as a package (optional)

```bash
pip install .            # core, stdlib only; provides the `xanflow` command
pip install ".[xlsx]"    # adds XLSX input support via openpyxl
xanflow --demo
```

### Input format

CSV or XLSX with a header row containing at least:

```csv
customer,email,product,amount
Adaeze Example,adaeze@example.com,Sample Laptop Stand,45000
```

Header names are case-insensitive; extra columns are ignored; blank rows
are skipped.

### Scheduling

```bash
./xanflow orders.csv --schedule 3600            # repeat hourly (Ctrl+C to stop)
./xanflow orders.csv --demo --schedule 60 --max-runs 3
```

For production scheduling, prefer cron/systemd/Task Scheduler invoking a
single run; the built-in loop is for small jobs and demos.

## Configuration

All configuration is via environment variables or a local `.env` file
(see [`.env.example`](.env.example); real environment variables win):

| Variable | Required | Purpose |
|---|---|---|
| `API_URL` | Live runs only | Endpoint receiving each record as JSON POST |
| `API_KEY` | No | Sent as `Authorization: Bearer <API_KEY>` |
| `API_TIMEOUT` | No (10) | API request timeout, seconds |
| `TELEGRAM_BOT_TOKEN` | No | Enables Telegram summary with the chat ID |
| `TELEGRAM_CHAT_ID` | No | Chat that receives the summary |
| `NOTIFY_TELEGRAM` | No (`false`) | Notify by default (or pass `--notify`) |
| `DATABASE_PATH` | No (`data/workflow.db`) | SQLite file location |
| `REPORTS_DIR` | No (`reports`) | Report output directory |
| `LOGS_DIR` | No (`logs`) | Log output directory |

CLI flags (`--api-url`, `--db`, `--reports-dir`, `--output-dir`, `--notify`,
`--demo`) override these per run. Run `./xanflow --help` for all options.

## Architecture

```text
CSV / XLSX ──> input ──> validator ──> processor ──> api_client ──┐
              (reader)    (reasons)    (normalise)   (or DEMO)    │
                                                                  v
Telegram <── notifier <── reporter <── database (SQLite) <── save result
(optional)               (report)      (audit trail)
```

| Module | Responsibility |
|---|---|
| `client_workflow/input.py` | CSV reading (stdlib); XLSX via optional `openpyxl`, lazy-imported with a clear install message |
| `client_workflow/validator.py` | Required-field, email, and amount validation with per-field errors |
| `client_workflow/processor.py` | Trimming, email lower-casing, amount rounding, record IDs/timestamps |
| `client_workflow/api_client.py` | Stdlib HTTP client for the configured `API_URL`; offline `demo_result()` simulation |
| `client_workflow/database.py` | SQLite schema, upsert, and queries (configurable path) |
| `client_workflow/reporter.py` | Summary statistics and plain-text report rendering |
| `client_workflow/notifier.py` | Optional Telegram Bot API summary (stdlib HTTP); skips silently if unconfigured |
| `client_workflow/scheduler.py` | Interval re-runs with optional `max_runs` |
| `client_workflow/config.py` | Environment/`.env` configuration |
| `client_workflow/cli.py` / `workflow.py` | CLI parsing and end-to-end orchestration |

The workflow functions accept injected senders/paths, which is how the test
suite exercises live-mode behaviour entirely offline.

## Tests

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

46 tests cover validation, processing, CSV input (including the
missing-`openpyxl` error path), the API client (success/HTTP/network/no-URL),
SQLite persistence, reporting, demo and live workflow runs, notification
failure isolation, scheduling, CLI exit codes, and configuration loading.
No network, API key, or Telegram account is needed.

## Security

- Secrets come only from environment variables / `.env`; `.env` is
  git-ignored and `.env.example` contains placeholders only.
- No API endpoint, token, or chat ID is hardcoded anywhere in the code.
- The API key is sent only as an `Authorization` header to your configured
  `API_URL`; Telegram tokens are never written to logs or reports.
- Demo mode makes **no network calls at all** and labels its output/report
  as a simulation, so demo results can't be mistaken for real submissions.
- Runtime output (database, reports, logs) is git-ignored; the only sample
  data in the repo is fictional (`example.com` addresses).

## Limitations (honest list)

- One-way submission only: no retries with backoff, no deduplication against
  the receiving API, and no two-way sync. Re-running a file re-submits rows
  (new record IDs) unless your API deduplicates.
- XLSX reads the active sheet only; CSV/XLSX must use the documented columns
  (a mapping layer for arbitrary client formats is a typical customisation).
- Reports are plain text; there is no web dashboard.
- The scheduler is a simple in-process loop, not a job queue.
- This is a portfolio/demo project by XanForge, not a hosted product, and
  the sample data, report, and demo results are fictional/simulated. No
  client deployments or testimonials are claimed.

## Get this built for your workflow — XanForge

Need spreadsheet-to-API automation adapted to your columns, your API/CRM,
your validation rules, and your notification channel? That's exactly the
kind of build XanForge (Blxkhearted Xvn) does:

- **Pilot build: $150–$250** — one spreadsheet format wired to one API/report
  flow, demo-first so you can verify it offline before it touches live data.
- **Standard spreadsheet automation: $200–$500** — custom column mapping,
  validation rules, storage/reporting, and notifications, scoped to your
  workflow.

Exact scope and price are confirmed before work starts; the ranges above
are starting points, not a quote for every job.

- Business contact: https://xanforge.github.io/contact.html
- Contact: via https://alien-season.vercel.app/links

Send a sample spreadsheet (fictional or redacted data is fine) and describe
where the rows need to end up, and you'll get an honest assessment of fit,
scope, and price.

## License

MIT — see [`LICENSE`](LICENSE). Copyright (c) 2026 Blxkhearted Xvn.

Built by **XanForge**.
