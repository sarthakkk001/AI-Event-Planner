# The Agent Trio — Enterprise AI Event Planner

An enterprise-grade, multi-tenant **AI Event Operations & Volunteer Marketplace Platform** powered by **three coordinated AI agents** (`Mastermind`, `Workhorse`, and `Devil's Advocate`), backed by **Python Flask**, **SQLAlchemy**, **Alembic / Flask-Migrate**, **PostgreSQL**, and **React + Vite + Tailwind CSS**.

---

## Core Architecture

### 1. The Three-Agent AI Pipeline
1. **Agent 1 — Mastermind (`backend/app/agents/mastermind.py`)**: *Strategic Planner*
   - Decomposes event goals and constraints into phased tasks, dependencies, milestones, resource requirements, and a non-overlapping day-of timeline.
2. **Agent 2 — Workhorse (`backend/app/agents/workhorse.py`)**: *Execution Specialist*
   - Converts Mastermind's roadmap into category-level budgets, itemized costing, cost-optimization recommendations, staffing headcounts, vendor procurement lists, and operational checklists.
3. **Agent 3 — Devil's Advocate (`backend/app/agents/devils_advocate.py`)**: *Critical Reviewer*
   - Independently audits both plans for schedule collisions, budget overruns, insufficient contingency reserves, staffing shortages, and safety/compliance gaps.
   - Issues `approved` or `revision_requested` verdicts, routing flagged issues back to the responsible agent via `TrioCoordinator` (`backend/app/orchestration/coordinator.py`) up to `AI_MAX_REVIEW_ITERATIONS` (default `3`).
   - Supports configurable LLM providers (`openai`, `gemini`, `anthropic`, `openai_compatible`) with timeout/retry handling and a deterministic analytical fallback engine when `AI_API_KEY` is unset or unreachable.

### 2. Paid Volunteer & Event Gig Marketplace
- **AI-to-Marketplace Shift Publishing**: Organizations can auto-publish paid volunteer shifts directly from Workhorse AI's `staffing_plan` (`POST /api/events/<id>/volunteers/from-ai`) or post custom shifts.
- **Cross-Organization Marketplace & Earnings Wallet**: Users can sign up as **Paid Volunteers** (`/register`), browse open shifts (`/marketplace`), apply with skills/experience, and track earned vs. pending stipends (`/my-shifts`).
- **Automated Budget Ledger Sync**: When an Event Manager or Org Admin clicks **Complete & Pay Stipend** (`POST /api/volunteers/applications/<id>/payout`), the system marks the shift completed, logs a matching `ActualExpense` in the event's budget category, updates utilization alerts, writes an `AuditLog`, and notifies the volunteer.

### 3. Role-Based Access Control (RBAC) & Tenant Isolation
Every query and mutation is scoped by `organization_id` and enforced via `@require_auth`:
- **Organization Admin (`org_admin`)**: Organization settings, team/role management, event approvals/revisions, full analytics, audit logs, and volunteer payouts.
- **Event Manager (`event_manager`)**: Create/edit/duplicate/delete events, run AI Trio planning, manage schedules/tasks/budgets/expenses, publish volunteer shifts, submit plans for approval.
- **Team Member (`team_member`)**: View org events, update assigned task statuses, post comments, and report operational issues.
- **Viewer / Stakeholder (`viewer`)**: Read-only access to approved/active event plans, dashboards, and PDF/CSV exports.
- **Event Volunteer (`volunteer`)**: Browse open cross-org volunteer shifts, apply, and track stipend payouts.

---

## Tech Stack

| Layer | Technologies |
|---|---|
| **Frontend** | React 18, Vite, Tailwind CSS, Framer Motion, Lucide React, Recharts, React Router, Axios |
| **Backend** | Python Flask, SQLAlchemy ORM, Flask-Migrate (Alembic), Flask-JWT-Extended, Flask-CORS, Flask-Limiter, Pydantic v2, ReportLab, Waitress (Windows WSGI) / Gunicorn (Linux/Render) |
| **Database** | PostgreSQL (22 normalized tables + indexes + foreign keys) |
| **Deployment** | Render (`render.yaml` Blueprint: Static Site + Web Service + Managed PostgreSQL) |

---

## Local Setup

### 1. Prerequisites
- Python 3.11+ (tested on Python 3.15)
- Node.js 18+ & npm
- PostgreSQL 14+ (create a database named `agent_trio_db`)

### 2. Environment Variables
Create `backend/.env` (never commit `.env` files; see [`.env.example`](.env.example)):
```env
FLASK_ENV=development
SECRET_KEY=replace-with-a-strong-random-64-char-secret-key
JWT_SECRET_KEY=replace-with-a-different-random-jwt-secret-key
DATABASE_URL=postgresql://postgres:YOUR_PASSWORD@127.0.0.1:5432/agent_trio_db
FRONTEND_URL=http://localhost:5173,http://127.0.0.1:5173
AI_PROVIDER=openai
AI_API_KEY=
AI_MODEL=gpt-4o-mini
AI_MAX_REVIEW_ITERATIONS=3
ENABLE_DEMO_SEED=true
```

### 3. Backend Setup & Migrations
```powershell
cd backend
python -m venv .venv
.venv\Scripts\activate      # Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt

# Apply PostgreSQL migrations (creates all 22 tables)
flask --app run:app db upgrade

# Optional: Seed demo organization, 5 RBAC users, 3 AI-planned events & paid volunteer shifts
flask --app run:app seed-demo

# Start production-grade WSGI server (Waitress on Windows)
python run.py
```

### 4. Frontend Setup
```powershell
cd frontend
npm install
npm run dev
```
Open `http://127.0.0.1:5173/` in your browser.

### 5. Demo Accounts (when `seed-demo` is executed)
Password for all demo accounts: `DemoPass123!`
- **Organization Admin**: `admin@nexusevents.io`
- **Event Manager**: `manager@nexusevents.io`
- **Team Members**: `alex@nexusevents.io`, `priya@nexusevents.io`
- **Viewer / Stakeholder**: `stakeholder@nexusevents.io`

---

## Testing
Run the full backend integration test suite against PostgreSQL:
```powershell
cd backend
$env:TEST_DATABASE_URL = "postgresql://postgres:YOUR_PASSWORD@127.0.0.1:5432/agent_trio_test"
.venv\Scripts\python.exe -m pytest -v
```

Build the frontend production bundle:
```powershell
cd frontend
npm run build
```

---

## Deploying to Render
This repository includes [`render.yaml`](render.yaml) for one-click Infrastructure-as-Code deployment on Render:
1. **PostgreSQL (`agent-trio-postgres`)**: Managed Render PostgreSQL database (`agent_trio_db`).
2. **Backend Web Service (`agent-trio-api`)**:
   - Root Directory: `backend`
   - Build Command: `pip install -r requirements.txt && flask --app run:app db upgrade`
   - Start Command: `gunicorn run:app --bind 0.0.0.0:$PORT --workers 2 --timeout 120`
   - Health Check: `/api/health`
3. **Frontend Static Site (`agent-trio-web`)**:
   - Root Directory: `frontend`
   - Build Command: `npm install && npm run build`
   - Publish Directory: `dist`
   - Environment Variable: `VITE_API_BASE_URL=https://<your-api-service>.onrender.com/api`
   - SPA Fallback Rewrite: `/*` → `/index.html`

---

## Project Structure
```text
├── backend/
│   ├── app/
│   │   ├── agents/          # mastermind.py, workhorse.py, devils_advocate.py
│   │   ├── orchestration/   # coordinator.py (3-agent loop & DB persistence)
│   │   ├── models/          # 22 normalized PostgreSQL SQLAlchemy models
│   │   ├── routes/          # auth, organizations, events, ai, tasks, budget, volunteers, dashboard, health
│   │   ├── schemas/         # Pydantic v2 validation schemas
│   │   ├── services/        # llm_client, audit, notifications, reports (PDF/CSV), seed
│   │   └── utils/           # RBAC decorators, error handlers, pagination
│   ├── migrations/          # Alembic PostgreSQL migration history
│   ├── tests/               # Pytest integration test suite
│   ├── config.py
│   ├── requirements.txt
│   └── run.py               # Waitress (local) / Gunicorn (Render) entry point
├── frontend/
│   ├── src/
│   │   ├── components/      # Reusable UI primitives, skeletons, dialogs, badges
│   │   ├── context/         # AuthContext, ToastContext
│   │   ├── features/events/ # 6-tab Event Workspace panels
│   │   ├── layouts/         # DashboardLayout (obsidian sidebar + top bar)
│   │   ├── pages/           # Dashboard, Events, Wizard, Marketplace, MyShifts, Settings, Auth
│   │   ├── services/        # Axios API client
│   │   └── utils/           # Formatting & role/status config
│   ├── index.html
│   └── package.json
├── .env.example
├── .gitignore
├── render.yaml
└── README.md
```
