# Lead Hub

Lead intake and qualification app built with FastAPI and Postgres.

Live demo: https://lead-hub-vert.vercel.app (use test data only; there is no login)

## Features
- Lead form with duplicate merge by email or phone
- Spam and job-seeker filter, and scoring with written reasons (keyword rules)
- Reply drafts that a person approves, with a follow-up date 3 days later
- Pipeline board and a run log for each lead

## Install (Windows)
You need Python 3.10 or newer and a Postgres database, such as a free one from Neon.

Download and unzip the code, open CMD in that folder and run:

```
pip install -r requirements.txt uvicorn
set "DATABASE_URL=your-connection-string"
uvicorn app:app
```

Open http://127.0.0.1:8000. Tables are created automatically.

## Configure
- `DATABASE_URL`: required.
- `SMTP_HOST`, `SMTP_PORT`: optional local mail catcher. Without them, approved replies are only shown on the Sent page.

## Use
Submit a lead, open Drafts, edit and approve the reply, then check Sent and Board.

## Troubleshoot
- "DATABASE_URL is not set": run the `set` command again in the same window.
- No draft: duplicates, spam and job seekers do not get drafts.

## Uninstall
Delete the folder and the database.

## Not built yet
CSV import, webhook, LLM scoring, AI key screen, routing rules, settings, login, reminder emails, automated tests, Docker Compose, sample data and scoring review.

The local install steps have not been tested on a clean computer.
