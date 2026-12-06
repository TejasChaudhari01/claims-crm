# Claims Desk — ERISA Recovery Mini Claims CRM

A small analyst CRM for denied hospital claims: sign-in, CSV import, prioritized work queue, claim history, status changes, recovery dashboard, and OpenAI-compatible AI summaries.

**Stack:** React (Vite + TypeScript + Tailwind) · FastAPI · SQLite

## Quick start

From an empty database:

```bash
# 1) Backend
cd backend
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp ../.env.example ../.env
export PYTHONPATH=.
export DATABASE_URL=sqlite:///../claims_crm.db
uvicorn app.main:app --host 127.0.0.1 --port 48216

# 2) Frontend (second terminal)
cd frontend
npm install
npm run dev
```

Open **[http://127.0.0.1:48217](http://127.0.0.1:48217)**.

On first API startup the sample files in `data/` are imported automatically.

Or use the helper script (both servers):

```bash
chmod +x scripts/dev.sh
./scripts/dev.sh
```

### Sign in

| Username | Password | Name |
|---|---|---|
| `knguyen` | `analyst123` | K. Nguyen |
| `mchen` | `analyst123` | M. Chen |
| `jalvarez` | `analyst123` | J. Alvarez |
| `rpatel` | `analyst123` | R. Patel |
| `tbrooks` | `analyst123` | T. Brooks |
| `admin` | `admin123` | Admin User |

## What you can do

- **Work queue** — open claims sorted by appeal deadline (180 days from denial receipt), then balance owed
- **Claim page** — payments, activities, status history, superseded file versions; log Call/Email/Chat/Note; correct a note; change status (reopening a final denial requires a reason)
- **Import** — upload weekly `accounts.csv`, `claims.csv`, `payments.csv`, `activities.csv`
- **Recoveries** — this month / all time, by hospital and payer, monthly trend
- **AI** — claim history summary and dashboard narrative via any OpenAI Chat Completions–compatible server

## AI configuration

Set in `.env` (see `.env.example`):

```
LLM_BASE_URL=http://localhost:11434/v1
LLM_MODEL=llama3.1
LLM_API_KEY=not-needed-for-local
```

Works with [Ollama](https://ollama.com), [LM Studio](https://lmstudio.ai), or another compatible server. If the model is unreachable, the API returns a deterministic fallback summary so the app still works.

## Tests

```bash
cd backend
source .venv/bin/activate
export PYTHONPATH=.
pytest -q
```

## Project layout

```
data/           Sample hospital CSVs
backend/        FastAPI app, SQLAlchemy models, import/AI services, tests
frontend/       React analyst UI
DECISIONS.md    Data problems found and product/engineering choices
```

## Reset the database

```bash
rm -f claims_crm.db backend/claims_crm.db
# restart the API — sample data loads again on startup
```

## API docs

While the backend is running: [http://127.0.0.1:48216/docs](http://127.0.0.1:48216/docs)
