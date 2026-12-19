# HR Copilot

Enterprise AI-powered HR automation platform built with **Python 3.12**, **FastAPI**, **FastMCP**, **SQLAlchemy 2.0 (async)**, **PostgreSQL**, **Redis**, **OpenAI / Anthropic tool calling**, and **React 18 + TypeScript**.

## Architecture

```mermaid
flowchart LR
    UI["React 18 + TS UI"] -->|REST / JWT| API["FastAPI Backend"]
    API -->|Token Rotation & Rate Limits| REDIS["Redis 7"]
    API -->|Chat + Tools| AGENT["HRAgent Loop"]
    AGENT <-->|Tool Schemas + Calls| LLM["OpenAI / Anthropic Adapter"]
    AGENT <-->|Dispatch by Name| MCP["InProcessMCPClient (15 Tools)"]
    STDIO["Standalone mcp-server (stdio)"] -->|Shares Service Layer| SVC["Service Layer"]
    MCP --> SVC
    SVC -->|Async SQLAlchemy 2.0| DB["PostgreSQL 16 / SQLite"]
```

## Key Features

- **15 MCP Tools (`mcp-server/`)**: Exposed both over `stdio` via FastMCP and in-process via `InProcessMCPClient`.
- **Dual LLM Provider Abstraction (`backend/app/providers/`)**: Normalized `LLMProvider` interface supporting `OpenAIProvider` and `AnthropicProvider`, switched at runtime via `LLM_PROVIDER`.
- **Human-in-the-Loop Confirmation Gate (`HRAgent`)**: Sensitive operations (`create_employee`, `update_employee`, `approve_leave`, `reject_leave`) pause with `needs_confirmation=True` and execute only after explicit confirmation (`confirmed=True`).
- **Policy RAG (`backend/app/services/policy_service.py`)**: PDF (`pypdf`) and text ingestion, fixed-size overlapping chunking, embeddings, and cosine similarity retrieval with explicit "not in knowledge base" handling when unindexed.
- **Enterprise Security**: JWT access tokens + single-use Redis-rotated refresh tokens, hierarchical RBAC (`EMPLOYEE < HR_EXECUTIVE < HR_MANAGER < ADMIN`), Redis rate limiting on `/api/auth/*` and `/api/ai/*`, immutable `audit_logs` and `leave_transactions`, and production secret checks (`DEBUG=false`).
- **10-Page React Frontend (`frontend/`)**: Login, Dashboard (Recharts), Employees, Leaves & PTO, Analytics, Policy Library, Onboarding, AI Chat (confirmation modal), Profile, and Admin Settings.

## Tech Stack

| Layer | Technology |
| :--- | :--- |
| Backend API | Python 3.11+, FastAPI, Uvicorn, Pydantic v2, Pydantic-Settings |
| Database & Migrations | SQLAlchemy 2.0 async (`asyncpg` / `aiosqlite`), Alembic, PostgreSQL 16 (`pgvector` in prod, portable `Uuid` + `Jsonb` fallback) |
| Cache & Security | Redis 7, PyJWT, Passlib (`bcrypt`), RBAC, Rate Limiting |
| AI & MCP | `mcp` (FastMCP `stdio`), `openai`, `anthropic`, `pypdf` |
| Frontend | React 18, TypeScript (strict), Vite, Tailwind CSS, Axios, React Router, Recharts, Vitest |
| DevOps | Docker, Docker Compose, Nginx, GitHub Actions (`ruff`, `mypy`, `pytest`, `vitest`, `vite build`) |

## Environment Variables (`backend/.env.example`)

| Variable | Default | Description |
| :--- | :--- | :--- |
| `APP_NAME` | `HR Copilot` | Service title |
| `APP_ENV` | `development` | Environment label |
| `DEBUG` | `true` | Enables dev mode; `false` enforces strong `JWT_SECRET_KEY` |
| `API_PREFIX` | `/api` | Global REST API prefix |
| `CORS_ORIGINS` | `["http://localhost:5173","http://localhost:3000","http://localhost"]` | Allowed CORS origins |
| `DATABASE_URL` | `postgresql+asyncpg://hrcopilot:hrcopilot@localhost:5432/hr_copilot` | Async SQLAlchemy connection string |
| `REDIS_URL` | `redis://localhost:6379/0` | Redis connection URL |
| `CACHE_TTL_SECONDS` | `300` | Cache TTL |
| `JWT_SECRET_KEY` | `dev-only-insecure-secret-replace-before-production` | HS256 signing secret (24+ chars required when `DEBUG=false`) |
| `JWT_ALGORITHM` | `HS256` | JWT signing algorithm |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `30` | Access token lifetime |
| `REFRESH_TOKEN_EXPIRE_DAYS` | `7` | Refresh token lifetime |
| `RATE_LIMIT_AUTH_PER_MINUTE` | `20` | Max auth calls/min per IP |
| `RATE_LIMIT_AI_PER_MINUTE` | `30` | Max AI calls/min per IP |
| `LLM_PROVIDER` | `openai` | `openai` or `anthropic` |
| `OPENAI_API_KEY` | `""` | OpenAI API key |
| `OPENAI_MODEL` | `gpt-4o-mini` | OpenAI chat model |
| `OPENAI_EMBEDDING_MODEL` | `text-embedding-3-small` | OpenAI embedding model |
| `ANTHROPIC_API_KEY` | `""` | Anthropic API key |
| `ANTHROPIC_MODEL` | `claude-3-5-sonnet-20241022` | Anthropic chat model |
| `RAG_CHUNK_SIZE` | `500` | Chunk size in characters |
| `RAG_CHUNK_OVERLAP` | `100` | Chunk overlap in characters |
| `LOG_LEVEL` | `INFO` | Logging verbosity (writes to `stderr`) |

## Local Installation & Setup

### Windows PowerShell

```powershell
# 1. Backend virtual environment
cd e:\hr_copilot\backend
python -m venv .venv
.\.venv\Scripts\pip.exe install -r requirements.txt
copy .env.example .env

# 2. Run Alembic migrations & seed demo data (set DATABASE_URL in .env or env)
cd e:\hr_copilot\database
..\backend\.venv\Scripts\alembic.exe upgrade head
..\backend\.venv\Scripts\python.exe seed.py

# 3. Start Backend API
cd e:\hr_copilot\backend
.\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8000

# 4. Start Standalone MCP Server (stdio)
cd e:\hr_copilot\mcp-server
..\backend\.venv\Scripts\python.exe server.py

# 5. Start Frontend
cd e:\hr_copilot\frontend
npm install
npm run dev
```

### Bash (macOS / Linux)

```bash
cd backend && python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt && cp .env.example .env
(cd ../database && alembic upgrade head && python seed.py)
uvicorn app.main:app --reload --port 8000
```

## Docker Compose

```powershell
docker compose up --build
```

- **Frontend (Nginx + SPA proxy)**: `http://localhost`
- **Backend Swagger UI**: `http://localhost:8000/docs`
- **Health Check**: `http://localhost/api/health`

## Seeded Demo Accounts (`database/seed.py`)

| Role | Email | Password | Emp ID |
| :--- | :--- | :--- | :--- |
| `ADMIN` | `admin@hrcopilot.dev` | `Admin@123` | `EMP001` |
| `HR_MANAGER` | `hr.manager@hrcopilot.dev` | `HrManager@123` | `EMP002` |
| `HR_EXECUTIVE` | `hr.exec@hrcopilot.dev` | `HrExec@123` | `EMP003` |
| `EMPLOYEE` | `alex.rivera@hrcopilot.dev` | `Employee@123` | `EMP004` |

## REST API Reference (`/api`)

- **Health**: `GET /api/health`
- **Auth**: `POST /api/auth/register`, `POST /api/auth/login`, `POST /api/auth/refresh?refresh_token=...`, `POST /api/auth/logout?refresh_token=...`, `GET /api/auth/me`, `GET /api/auth/users`, `PATCH /api/auth/users/{user_id}/role`
- **Employees**: `GET/POST /api/employees`, `GET /api/employees/count?department=`, `GET/POST /api/employees/departments`, `GET/PUT/DELETE /api/employees/{emp_id}`
- **Leaves**: `POST /api/leaves`, `GET /api/leaves?status=&employee_id=`, `GET /api/leaves/balance/{employee_id}`, `POST /api/leaves/{id}/approve`, `POST /api/leaves/{id}/reject`, `POST /api/leaves/{id}/cancel`
- **Analytics**: `GET /api/analytics/overview`, `GET /api/analytics/departments`, `GET /api/analytics/leaves?period=YYYY-MM`, `GET /api/analytics/joining-trends`
- **Onboarding**: `GET /api/onboarding/{employee_id}`, `POST /api/onboarding/{employee_id}/tasks`, `POST /api/onboarding/tasks/{task_id}/complete`
- **Policies**: `POST /api/policies/upload`, `GET /api/policies`
- **AI**: `POST /api/ai/chat`, `POST /api/ai/ask-policy`, `GET /api/ai/sessions`, `GET /api/ai/sessions/{session_id}`

## Example MCP Tool JSON Calls

```json
{"tool": "get_employee", "arguments": {"emp_id": "EMP001"}}
```
```json
{"tool": "apply_leave", "arguments": {"employee_id": "EMP004", "leave_type": "CASUAL", "start_date": "2026-12-22", "end_date": "2026-12-24", "reason": "Winter break"}}
```
```json
{"tool": "approve_leave", "arguments": {"leave_id": "<leave-uuid>", "approver_id": "EMP002"}}
```
```json
{"tool": "generate_hr_report", "arguments": {"period": "2026-12"}}
```

## End-to-End Demo Flow

1. **Register / Login** as HR Manager (`hr.manager@hrcopilot.dev` / `HrManager@123`) via `POST /api/auth/login` or `/login` UI.
2. **Create Employee** on the Employees page (`EMP042`, automatically provisions `LeaveBalance`).
3. **Apply Leave** on the Leaves page (`EMP042`, `CASUAL`, 3 days).
4. **AI Copilot Approval**: In AI Chat, ask `"Approve leave <id> as EMP002"` -> the agent pauses with `needs_confirmation: true` and opens the **Confirm Sensitive HR Action** modal -> click **Confirm & Execute** -> `POST /api/ai/chat` re-runs with `confirmed: true`, approves the leave, updates the balance, and writes immutable `leave_transactions` and `audit_logs` rows.

## Testing

```powershell
# Backend, Agent, Security & MCP Tests (zero paid LLM API calls)
cd e:\hr_copilot\backend
.\.venv\Scripts\pytest.exe
.\.venv\Scripts\ruff.exe check app ..\mcp-server ..\database ..\tests
.\.venv\Scripts\mypy.exe app --ignore-missing-imports

# Frontend Typecheck, Vitest Smoke Tests & Build
cd e:\hr_copilot\frontend
npm run lint
npm run test
npm run build
```

## Cloud Deployment

See [docs/deployment.md](docs/deployment.md) for the Azure AKS deployment guide *(instructions only, not executed)*.
