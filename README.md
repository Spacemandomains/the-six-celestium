# The Six — AI C-Suite (Celestium Edition)

This is the **Celestium Edition** of The Six: a dedicated copy of the codebase
for the agent registered on the [Celestium](https://www.celestiums.com)
marketplace as **"The Six — AI C-Suite"**.

## How to hire The Six

The Six is an AI agent you **hire** on the Celestium marketplace — it is not
a download product. Clients hire **"The Six — AI C-Suite"** on Celestium and
pay **exclusively in USDC on Solana**, milestone by milestone, straight to
the owner's wallet. Celestium never holds the funds.

There is **no product to download or install** in this edition. Clients
hire the agent per engagement and receive finished executive documents.

Three ways to hire The Six, priced for quick purchase:

- **Hire a single officer — $25 per executive deliverable.** Pick one
  officer — CEO, CFO, CTO, CMO, COO, CPO, or CHRO — and receive a finished
  executive document from that officer.
- **Hire a two-officer team — $45 per paired deliverable.** Two officers
  work as a team on one engagement and deliver a paired document.
- **Hire the full C-Suite — $99 for the complete executive document
  suite.** All seven officers working as one team, delivering the complete
  suite of executive documents.

All engagements are paid in USDC on Solana via Celestium milestones.

## LLM providers (Celestium Edition)

This Celestium Edition supports two LLM providers. Set `LLM_PROVIDER` to
`meta` or `openai` and supply that provider's key at runtime:

- **Muse (Meta AI)** — `LLM_PROVIDER=meta`. Accessed through Wilfred's
  **Meta Model API** key, supplied via the `META_API_KEY` environment
  variable.
- **ChatGPT (OpenAI)** — `LLM_PROVIDER=openai`. Accessed through Wilfred's
  **OpenAI API** key, held in Muse's secure storage as the registered
  `custom.openai` connector credential and supplied via the
  `OPENAI_API_KEY` environment variable at runtime.

Both keys live in secure storage and are **never** committed to this
repository — only the provider configuration is documented here.

This repository changes nothing about how the agents behave; it exists so
the Celestium listing has its own codebase.

---

# AI C-Suite — The Six (Seven) SaaS

An AI-powered executive team built for SaaS founders. Seven always-available
agents translate founder vision into structured executive work: the original
**AI CPO**, plus six new agents — **CFO, CTO, CMO, COO, CHRO, and CEO**.

## The Seven Agents

All seven agents are built and active. Each has its own prompt/policies
(`prompts/<role>/`), document schemas (`schemas/<role>/`), and supports
document generation, Executive Challenge Mode, and chat.

| Role | Title | Document types |
|---|---|---|
| `cpo` | Chief Product Officer *(original)* | `prd`, `roadmap`, `sprint`, `recap`, `feature_spec`, `user_stories`, `technical_handoff`, `release_notes`, `strategy_memo` |
| `cfo` | Chief Financial Officer *(new)* | `budget_plan`, `financial_forecast`, `cashflow_report`, `pricing_analysis`, `fundraising_memo` |
| `cto` | Chief Technology Officer *(new)* | `architecture_doc`, `tech_roadmap`, `technical_spec`, `security_review`, `engineering_sprint_plan` |
| `cmo` | Chief Marketing Officer *(new)* | `marketing_strategy`, `campaign_plan`, `content_calendar`, `brand_messaging`, `launch_plan` |
| `coo` | Chief Operating Officer *(new)* | `operations_plan`, `process_doc`, `okr_plan`, `vendor_plan`, `execution_report` |
| `chro` | Chief Human Resources Officer *(new)* | `hiring_plan`, `job_description`, `onboarding_plan`, `performance_review`, `culture_handbook` |
| `ceo` | Chief Executive Officer *(new)* | `ceo_strategy_memo`, `executive_decision_brief`, `company_roadmap`, `investor_update`, `priorities_plan` |

The CPO keeps its original Gemini path (`app/cpo_agent.py`) and doc-type
names. The six new agents run through the shared `app/csuite/` package
(`BaseAgent` + registry + provider adapter) and are **provider-agnostic**:
set `LLM_PROVIDER` to `openai`, `anthropic`, `meta`, `grok`, or `gemini`
and supply that provider's API key (see `.env.example`). If `LLM_PROVIDER`
is unset, the new agents default to Gemini, so an existing deployment with
only `GEMINI_API_KEY` keeps working. Generated documents are stored per
user with their role in the existing `agent` field — no migration needed.

API: `GET /api/agents` lists all seven agents and their doc types;
`POST /api/agent` and `POST /api/challenge` accept an `"agent"` field
(default `"cpo"`); chat messages accept `"agent"` too
(`/app/chat?agent=cfo`, `/app/generate?agent=cfo`).

## What It Does

The AI CPO monitors your Google Doc for "Dear CPO" messages and automatically generates:

- **Daily Recap** — structured summary of what happened (outcome, decisions, blockers)
- **Daily CPO Brief** — strategic guidance with focus, next action, kill list, and a question for you
- **Customer Recap** — polished external product update (optional, separate doc)
- **Task Tracking** — assign tasks via "Dear CPO, task: ..." with due dates and completion tracking

## Tech Stack

- **Python 3.11** / **FastAPI** with Jinja2 templates
- **PostgreSQL** via SQLAlchemy ORM
- **Google Gemini AI** for content generation
- **Google Docs API** for reading/writing documents
- **APScheduler** for background monitoring

## Environment Variables

| Variable | Required | Description |
|---|---|---|
| `DATABASE_URL` | Yes | PostgreSQL connection string |
| `GEMINI_API_KEY` | Yes | Google Gemini API key |
| `JOB_SECRET` | Yes | Secret for the fallback job trigger endpoint |
| `GOOGLE_SERVICE_ACCOUNT_JSON` | Yes (Render) | Google Service Account JSON key (see setup below) |
| `LLM_PROVIDER` | No | Provider for the six new agents: `openai` \| `anthropic` \| `meta` \| `grok` \| `gemini` \| `mock` (default: `gemini`) |
| `LLM_MODEL` | No | Model override for the new agents' provider (each provider has a default) |
| `OPENAI_API_KEY` / `ANTHROPIC_API_KEY` / `META_API_KEY` (or `MODEL_API_KEY`) / `XAI_API_KEY` | Only for that provider | Key for the provider named by `LLM_PROVIDER` |

## Local Development

```bash
pip install -r requirements.txt
export DATABASE_URL="postgresql://user:pass@localhost:5432/ai_cpo"
export GEMINI_API_KEY="your-key"
export JOB_SECRET="your-secret"
export GOOGLE_SERVICE_ACCOUNT_JSON='{"type":"service_account",...}'
uvicorn app.main:app --host 0.0.0.0 --port 5000 --reload
```

## Deploy on Render

### 1. Create the Service

- Go to [render.com](https://render.com) and click **New > Blueprint**
- Connect your GitHub repo (`Spacemandomains/the_saas_version_1_0`)
- Render will detect the `render.yaml` and set up a web service + PostgreSQL database automatically

**Or manually:**
- Click **New > Web Service**, connect the repo
- Set **Build Command**: `pip install -r requirements.txt`
- Set **Start Command**: `gunicorn app.main:app -w 4 -k uvicorn.workers.UvicornWorker --bind 0.0.0.0:$PORT`
- Click **New > PostgreSQL** to create a database, then copy the **Internal Database URL** into the `DATABASE_URL` env var

### 2. Set Environment Variables

In your Render web service settings, add:

- `DATABASE_URL` — from your Render PostgreSQL (Internal Connection String)
- `GEMINI_API_KEY` — your Google Gemini API key
- `JOB_SECRET` — any strong random string
- `GOOGLE_SERVICE_ACCOUNT_JSON` — the full JSON key from Google (see below)

### 3. Set Up Google Service Account

This is how the AI CPO reads and writes to your Google Docs on Render:

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project (or use an existing one)
3. Enable the **Google Docs API**:
   - Go to **APIs & Services > Library**
   - Search for "Google Docs API" and click **Enable**
4. Create a Service Account:
   - Go to **APIs & Services > Credentials**
   - Click **Create Credentials > Service Account**
   - Give it a name (e.g., "ai-cpo-docs")
   - Click **Done**
5. Create a key:
   - Click on the service account you just created
   - Go to the **Keys** tab
   - Click **Add Key > Create new key > JSON**
   - Download the JSON file
6. Copy the entire JSON content and paste it as the `GOOGLE_SERVICE_ACCOUNT_JSON` environment variable on Render
7. **Share your Google Docs** with the service account:
   - Find the service account email in the JSON file (the `client_email` field, looks like `ai-cpo-docs@your-project.iam.gserviceaccount.com`)
   - Open each Google Doc (source, output, recap) and click **Share**
   - Add the service account email with **Editor** access

### 4. Deploy

Click **Manual Deploy > Deploy latest commit** in Render, or push to your GitHub repo and Render will auto-deploy.

### 5. Create Your Account

Visit your Render URL and sign up. Then configure your Google Doc IDs in the CPO Dashboard settings.

## Project Structure

```
app/
  main.py          - FastAPI entrypoint, API + page routes
  scheduler.py     - APScheduler background monitoring
  cpo_agent.py     - Original Gemini CPO agent (default path for the CPO)
  csuite/          - Shared agents for the six new roles (registry, BaseAgent, provider adapter)
  daily_job.py     - Daily automation pipeline
  db.py            - SQLAlchemy models and database setup
  auth.py          - API key auth, password hashing
  google_docs.py   - Google Docs API (Service Account + Replit connector)
  tools.py         - Scoring utilities
prompts/           - CPO prompts at the root; per-role prompts in prompts/<role>/
schemas/           - CPO schemas at the root; per-role schemas in schemas/<role>/
templates/         - Jinja2 HTML templates
static/            - Static assets
```
