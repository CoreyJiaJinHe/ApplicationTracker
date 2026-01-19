# Application Tracker

A simple desktop app to track job applications. Built with PySide6 and sqlite3.

## Features
- Applications table with sorting by company, job title, or date applied.
- Add new application records via a form.
- Update application status directly from the table.
- Auto-set status to Ghosted for records older than 30 days (on startup).
- Analytics: count in last 30 days, by status, and by company.

## Setup

Create/activate a virtual environment and install dependencies:

```bash
python -m venv .venv
.venv\\Scripts\\activate
pip install -r requirements.txt
```

## Run

```bash
python app.py
```

The database file `apptracker.db` will be created in the project folder.
