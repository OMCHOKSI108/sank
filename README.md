<p align="center">
  <img src="./client/public/logo.png" width="84" alt="Sank logo" />
</p>

<h1 align="center">Sank</h1>

<p align="center">
  Permission-aware enterprise AI knowledge &amp; automation platform connecting Slack, Discord, Google Workspace, and ClickUp through RAG and MCP.
</p>

<p align="center">
  <img alt="Python" src="https://img.shields.io/badge/Python-3.11%2B-3776AB?style=flat&logo=python&logoColor=white" />
  <img alt="FastAPI" src="https://img.shields.io/badge/FastAPI-0.115-009688?style=flat&logo=fastapi&logoColor=white" />
  <img alt="Next.js" src="https://img.shields.io/badge/Next.js-16-000000?style=flat&logo=nextdotjs&logoColor=white" />
  <img alt="React" src="https://img.shields.io/badge/React-19-61DAFB?style=flat&logo=react&logoColor=white" />
  <img alt="PostgreSQL" src="https://img.shields.io/badge/PostgreSQL-4169E1?style=flat&logo=postgresql&logoColor=white" />
  <img alt="pgvector" src="https://img.shields.io/badge/pgvector-planned-lightgrey?style=flat" />
  <img alt="Redis" src="https://img.shields.io/badge/Redis-planned-lightgrey?style=flat&logo=redis&logoColor=white" />
  <img alt="Celery" src="https://img.shields.io/badge/Celery-planned-lightgrey?style=flat" />
  <img alt="Docker" src="https://img.shields.io/badge/Docker-planned-lightgrey?style=flat&logo=docker&logoColor=white" />
</p>

<p align="center">
  <a href="#overview">Overview</a> ·
  <a href="#system-architecture">Architecture</a> ·
  <a href="#integrations">Integrations</a> ·
  <a href="#security">Security</a> ·
  <a href="#quick-start">Quick Start</a> ·
  <a href="#roadmap">Roadmap</a>
</p>

---

## Overview

Sank gives employees permission-scoped access to organizational knowledge and authorized business automation, from a single web dashboard instead of scattered logins. The backend is the single source of truth for identity, role assignment, and connected-account credentials; every chat platform and tool integration is meant to sit on top of it rather than duplicate its own auth.

Badges marked **planned** above describe the target architecture, not already-shipped code — see [Integrations](#integrations) and [Roadmap](#roadmap) for what is actually implemented today.

<p align="center">
  <img src="./docs/assets/preview.jpg" width="820" alt="Sank homepage preview" />
  <br />
  <sub>Live local build — homepage hero. Drop a newer screenshot at <code>docs/assets/preview.jpg</code> to update this.</sub>
</p>

## Key Engineering Highlights

| Area | What's implemented |
| --- | --- |
| **Account model** | Role-assigned user accounts (`roles` table, unique name/slug), the foundation an authorization layer builds on |
| **OAuth credential storage** | Discord and ClickUp OAuth tokens are encrypted at rest with Fernet (`cryptography`) before being written to `user_integrations` |
| **Hardened auth flow** | Signup OTP verification, magic login, password reset, SHA-256-hashed refresh tokens, and rotate-on-refresh JWT issuance |
| **Rate limiting** | Per-IP *and* per-account sliding-window limits enforced in `app/core/rate_limit.py`, applied to auth-sensitive endpoints |
| **Modular backend** | FastAPI routes → `services/` (business logic) → `repositories/` (data access), split by domain (`auth`, `otp`, `role`, `integrations`, `email`) |
| **Modular frontend** | Next.js 16 App Router, each page/feature composed from small single-purpose components under `client/components/` |

## System Architecture

```mermaid
flowchart LR
    classDef done fill:#ecfdf5,stroke:#059669,color:#111827
    classDef planned fill:#f3f4f6,stroke:#9ca3af,color:#6b7280,stroke-dasharray: 4 3

    subgraph Apps["Chat & Workspace Apps"]
        Discord[Discord]
        ClickUp[ClickUp]
        Slack[Slack]:::planned
        Workspace[Google Workspace]:::planned
    end

    OAuth[OAuth connect/callback<br/>Fernet-encrypted token storage]
    Sync[Celery background sync]:::planned
    DB[(PostgreSQL<br/>+ pgvector, RBAC-tagged)]
    API[FastAPI<br/>RAG & MCP layer]:::planned
    Client[Next.js 16 client]

    Discord --> OAuth
    ClickUp --> OAuth
    Slack --> OAuth
    Workspace --> OAuth
    OAuth --> Sync
    Sync --> DB
    DB --> API
    API --> Client
    OAuth -.->|user_integrations table, today| DB

    class Discord,ClickUp,OAuth,DB,Client done
```

Solid nodes/edges exist in the codebase today; dashed, greyed-out nodes (Slack, Google Workspace, Celery sync, the RAG/MCP layer) are target architecture, tracked in [Roadmap](#roadmap). What's real right now: Discord and ClickUp OAuth connect/callback/disconnect endpoints write encrypted credentials straight into `user_integrations`, read by the Next.js client over the FastAPI auth/integrations API.

## Integrations

<!-- status badges -->
[implemented]: https://img.shields.io/badge/status-implemented-2ea44f?style=flat
[planned]: https://img.shields.io/badge/status-planned-lightgrey?style=flat

| Integration | Status | Notes |
| --- | --- | --- |
| Discord | ![implemented][implemented] | OAuth connect/callback/disconnect, bot token support, encrypted tokens |
| ClickUp | ![implemented][implemented] | OAuth connect/callback/disconnect, encrypted tokens |
| Slack | ![planned][planned] | No client/service code yet |
| Google Workspace | ![planned][planned] | No client/service code yet |
| MCP Tools | ![planned][planned] | No MCP server/client code yet |

## Security

- **Pre-retrieval authorization is the goal, not yet the reality** — a role-assignment model exists, but there is no document/knowledge store yet for it to scope, so "RBAC" today means role-tagged accounts, not permission-filtered retrieval.
- OAuth tokens for connected accounts (Discord, ClickUp) are **Fernet-encrypted** before storage and decrypted only server-side.
- Refresh tokens are stored as **SHA-256 hashes**, never in plaintext; each refresh call **rotates** the token and revokes the old one.
- Auth endpoints enforce **per-IP and per-account rate limits** independently, so one compromised account can't be used to hammer a single IP's budget and vice versa.
- OTP codes are hashed (bcrypt) in the database, never stored or logged in plaintext.

## Tech Stack

| Area | Technology |
| --- | --- |
| Backend | FastAPI, SQLAlchemy 2.0, Alembic, Pydantic Settings, `uv` |
| Frontend | Next.js 16 (App Router), React 19, TypeScript |
| Data & Vector | PostgreSQL via `psycopg` 3 — pgvector *(planned)* |
| Auth & Security | `python-jose` (JWT), `passlib`/bcrypt, `cryptography` (Fernet) |
| Async & Email | SMTP email delivery (stdlib `smtplib`) — Celery + Redis *(planned)* |
| Infra | GitHub Actions CI, `uv`, npm — Docker *(planned)* |

## Quick Start

### Backend (`backend/`)

```bash
cd backend
uv venv .venv
uv sync --extra dev
cp .env.example .env   # fill in DATABASE_URL, JWT_SECRET, INTEGRATION_ENCRYPTION_KEY, SMTP_*, OAuth client IDs/secrets
uv run uvicorn app.main:app --reload
```

- API: `http://127.0.0.1:8000`
- Interactive docs: `http://127.0.0.1:8000/docs`
- Tests: `uv run pytest`

### Client (`client/`)

```bash
cd client
npm install
cp .env.example .env.local   # NEXT_PUBLIC_API_URL=http://127.0.0.1:8000
npm run dev
```

- App: `http://localhost:3000`
- Production build check: `npm run build`

## Project Structure

<details>
<summary>View Project Structure</summary>

```text
sank/
├── backend/
│   ├── app/
│   │   ├── api/            # /api/v1/* routes (health, integrations) + /auth/* router
│   │   ├── core/            # config, security (Fernet), rate limiting, logging
│   │   ├── db/               # SQLAlchemy models, session, migrations helper, seeds
│   │   ├── dependencies/
│   │   ├── integrations/    # Discord & ClickUp OAuth clients
│   │   ├── middleware/
│   │   ├── repositories/    # data-access layer
│   │   ├── schemas/          # Pydantic request/response models
│   │   ├── services/
│   │   │   ├── auth/        # signup, login, OTP, tokens, password reset
│   │   │   ├── email/
│   │   │   ├── integrations/
│   │   │   ├── otp/
│   │   │   ├── role/
│   │   │   └── username/
│   │   ├── tasks/            # background jobs (placeholder today)
│   │   └── templates/
│   ├── migrations/
│   ├── tests/
│   └── docs/Sank.pdf          # original product/architecture plan
│
├── client/
│   ├── app/                  # Next.js App Router routes (/, /auth, /dashboard, /get-a-demo, /integrations, ...)
│   ├── components/
│   │   ├── auth/              # sign up / sign in / OTP / password reset forms
│   │   ├── dashboard/        # post-login Super Agents workspace
│   │   ├── navbar/
│   │   └── icons/
│   ├── data/
│   ├── hooks/
│   ├── lib/                  # authApi.ts, dropdownPosition.ts
│   └── public/
│
├── docs/
│   ├── DATABASE.md            # schema change log (CI-enforced)
│   ├── assets/                 # README images/diagrams
│   └── Sank.pdf
│
├── .github/workflows/ci.yml    # frontend build, backend tests, DB-doc check, file-length check
└── RULES.md                    # file-length limits and fixture conventions
```

</details>

## Roadmap

- [x] OTP-verified signup, magic login, SHA-256-hashed + rotating refresh tokens
- [x] Role-assigned account model
- [x] Discord OAuth integration (Fernet-encrypted tokens)
- [x] ClickUp OAuth integration (Fernet-encrypted tokens)
- [x] Per-IP / per-account rate limiting
- [x] Post-login Super Agents dashboard with a mock chat interface
- [ ] Slack integration
- [ ] Google Workspace integration
- [ ] PostgreSQL + pgvector sync pipeline (Celery background workers)
- [ ] Pre-retrieval RBAC enforcement over the knowledge store
- [ ] MCP tool runner
- [ ] Wire the Super Agents dashboard to a real agent backend
