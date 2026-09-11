# XanFlow — Client Workflow Automation System

XanFlow is a Python-based workflow automation system designed to process structured client data, validate records, integrate with external APIs, persist results, generate reports, and send Telegram notifications.

## Workflow

CSV / XLSX
    ↓
Input Reader
    ↓
Validation
    ↓
Data Processing
    ↓
External API
    ↓
SQLite Database
    ↓
Report Generation
    ↓
Telegram Notification

## Features

- CSV and XLSX input support
- Required-field validation
- Email and amount validation
- Data normalization and processing
- External REST API integration
- SQLite persistence
- Automated workflow reports
- Telegram notifications
- CLI workflow execution
- Structured application logging
- Environment-based secret configuration

## Project Structure

client-workflow-automation/
├── data/
│   └── input/
│       └── orders.csv
├── reports/
├── logs/
├── src/
│   └── client_workflow/
│       ├── api_client.py
│       ├── database.py
│       ├── input.py
│       ├── logging_config.py
│       ├── notifier.py
│       ├── processor.py
│       ├── reporter.py
│       ├── validator.py
│       └── workflow.py
├── .env
├── .gitignore
└── README.md

## Requirements

- Python 3.10+
- httpx
- openpyxl
- python-dotenv
- python-telegram-bot

## Configuration

Create a `.env` file in the project root:

TELEGRAM_BOT_TOKEN=your_bot_token
TELEGRAM_CHAT_ID=your_chat_id

Never commit `.env` or expose your bot token publicly.

## Installation

Create and activate a virtual environment:

python -m venv .venv
source .venv/bin/activate

Install dependencies:

pip install httpx openpyxl python-dotenv python-telegram-bot

## Run

Execute a workflow against a CSV or XLSX file:

python -m src.client_workflow.workflow data/input/orders.csv

Example output:

XanFlow workflow completed.
Report: reports/workflow_report_YYYYMMDD_HHMMSS.txt

## Automation Pipeline

For each valid record, XanFlow:

1. Reads the input record.
2. Validates required fields and values.
3. Normalizes and processes the data.
4. Sends the processed record to an external API.
5. Stores the result in SQLite.
6. Generates a workflow report.
7. Sends a completion summary through Telegram.

## Security

Secrets are loaded from environment variables and excluded from version control.

Generated databases, reports, logs, virtual environments, and cache files are also excluded through `.gitignore`.

## Use Cases

XanFlow demonstrates patterns applicable to:

- Business workflow automation
- Data processing pipelines
- API integrations
- Client reporting systems
- Telegram notification systems
- Scheduled automation
- Internal operations tooling

## Status

Portfolio-ready automation project.

Built by **Xanforge**.
