# Sank

## Enterprise AI Knowledge & Automation Platform

Sank is a multi-tenant, AI-powered platform that gives employees secure access to organizational knowledge and authorized business automation through a web dashboard and familiar communication tools.

Sank provides one centralized backend for identity, permissions, knowledge retrieval, AI orchestration, integrations, and external tool execution. This keeps access control and business logic consistent across every interface.

## What Sank enables

- Ask questions about authorized organizational knowledge from Google Chat, Discord, or Slack.
- Retrieve permission-filtered answers with relevant sources and citations.
- Synchronize enterprise content into a searchable knowledge base.
- Execute approved business actions through Model Context Protocol (MCP) tools.
- Manage users, roles, integrations, automations, analytics, and audit logs from a SuperAdmin dashboard.
- Schedule recurring summaries, notifications, and synchronization workflows.

## Architecture

```mermaid
flowchart LR
    classDef client fill:#eef2ff,stroke:#4f46e5,color:#111827
    classDef core fill:#ecfdf5,stroke:#059669,color:#111827
    classDef data fill:#fff7ed,stroke:#ea580c,color:#111827
    classDef external fill:#f5f3ff,stroke:#7c3aed,color:#111827

    subgraph Clients[User interfaces]
        Admin[Web Admin Dashboard]
        GoogleChat[Google Chat]
        Discord[Discord]
        Slack[Slack]
    end

    subgraph Sank[Central Sank backend]
        API[FastAPI API Gateway]
        Identity[Authentication and RBAC]
        RAG[Permission-aware RAG]
        AI[AI Orchestration]
        MCP[MCP Client Host]
        Audit[Analytics and Audit]
    end

    subgraph Platform[Data and processing]
        Postgres[(PostgreSQL)]
        Vector[(pgvector)]
        Redis[(Redis)]
        Celery[Celery Workers]
    end

    subgraph Services[External services]
        Workspace[Google Workspace]
        ToolServers[Registered MCP Servers]
        LLM[LLM Provider]
    end

    Admin --> API
    GoogleChat --> API
    Discord --> API
    Slack --> API
    API --> Identity
    Identity --> RAG
    RAG --> Vector
    RAG --> AI
    AI --> LLM
    API --> MCP
    MCP --> ToolServers
    API --> Audit
    Audit --> Postgres
    API --> Postgres
    Celery --> Redis
    Celery --> Workspace
    Celery --> Vector

    class Admin,GoogleChat,Discord,Slack client
    class API,Identity,RAG,AI,MCP,Audit core
    class Postgres,Vector,Redis,Celery data
    class Workspace,ToolServers,LLM external

    click Admin "https://nextjs.org/" _blank
    click API "https://fastapi.tiangolo.com/" _blank
    click Postgres "https://www.postgresql.org/" _blank
    click Vector "https://github.com/pgvector/pgvector" _blank
    click Redis "https://redis.io/" _blank
    click Celery "https://docs.celeryq.dev/" _blank
    click ToolServers "https://modelcontextprotocol.io/" _blank
    click Workspace "https://developers.google.com/workspace" _blank
    click LLM "https://platform.openai.com/docs" _blank
```

The diagram is rendered by Mermaid-compatible Markdown viewers. Its technology nodes link to official documentation where supported.

The backend is the single source of truth for:

- Authentication and identity mapping
- Organization, user, and role management
- Resource-level authorization
- Permission-aware document retrieval
- AI responses and citations
- MCP tool discovery and execution
- Synchronization state and auditability

## Technology stack

| Area | Technology |
| --- | --- |
| Web application | Next.js / React |
| Backend API | Python / FastAPI |
| Primary database | PostgreSQL |
| Semantic search | pgvector |
| Background jobs | Celery |
| Message broker | Redis |
| Scheduling | Celery Beat / APScheduler |
| AI layer | LLM and agent framework |
| External tools | MCP client integrations |
| Deployment | Docker / AWS EC2 |

## Repository structure

```text
sank/
├── backend/       # FastAPI API, business logic, workers, and tests
├── frontend/      # Next.js web application
├── docs/           # Product and architecture documentation
├── .github/        # CI workflows
└── README.md
```

The backend currently includes a modular FastAPI foundation:

```text
backend/
├── app/
│   ├── api/           # Versioned HTTP routes
│   ├── core/          # Settings and application-wide concerns
│   ├── db/            # Database session, models, and migrations support
│   ├── schemas/       # Pydantic request and response models
│   ├── services/      # Business logic
│   ├── repositories/  # Data access
│   ├── integrations/  # External service connectors
│   ├── middleware/
│   └── tasks/         # Background jobs
├── tests/
├── migrations/
└── docs/Sank.pdf      # Product and architecture plan
```

## Core workflows

```mermaid
sequenceDiagram
    autonumber
    actor Employee
    participant Chat as Chat platform
    participant API as Sank FastAPI
    participant Auth as Auth/RBAC
    participant RAG as Permission-aware RAG
    participant AI as AI orchestration
    participant MCP as MCP client host
    participant Audit as Audit log

    Employee->>Chat: Ask question or request an action
    Chat->>API: Webhook / slash command
    API->>Auth: Resolve identity and permissions
    Auth-->>API: Authorized context
    alt Knowledge request
        API->>RAG: Search authorized chunks
        RAG->>AI: Context with citations
        AI-->>API: Answer with sources
    else External action
        API->>MCP: Validate and execute permitted tool
        MCP-->>API: Tool result
        API->>AI: Summarize authorized result
        AI-->>API: Response
    end
    API->>Audit: Record access, decision, and result
    API-->>Chat: Response or approval request
    Chat-->>Employee: Sank response
```

### Knowledge retrieval

1. An employee asks a question in a supported chat platform.
2. Sank maps the platform identity to a Sank account.
3. Authentication and role/resource permissions are evaluated.
4. The retrieval layer searches only authorized documents and chunks.
5. The AI orchestration layer generates an answer with citations.
6. The response is returned to the original conversation and recorded for analytics.

### Authorized tool execution

When a request requires an external action, Sank checks the employee, organization, role, resource, and connected-account permissions. It requests approval when required, executes the allowed MCP tool, and records the invocation and result in the audit trail.

## Security principles

- Enforce authorization before retrieval and tool execution, never only in the AI prompt.
- Isolate organizations at the database and vector-search layers.
- Encrypt OAuth credentials and API secrets at rest.
- Keep organization-level integrations separate from employee-authorized integrations.
- Apply tool allowlists, scoped credentials, timeouts, retries, and approval policies.
- Maintain tamper-evident audit logs for administrative actions, access decisions, and tool executions.
- Use request validation, rate limiting, webhook signature verification, health checks, and centralized observability.

## Running the backend

Backend uses its own `.venv` and `.env`:

```bash
cd backend
deactivate 2>/dev/null || true
uv venv .venv
uv sync --extra dev
uv run uvicorn app.main:app --reload
```

The API will be available at `http://127.0.0.1:8000`.

Useful endpoints:

- `GET /` — service status
- `GET /api/v1/health` — health check
- `GET /docs` — interactive OpenAPI documentation

Backend and frontend configuration are kept separate:

- Edit `backend/.env` for API, database, Redis, OAuth, and AI settings.
- Edit `frontend/.env` for browser-facing settings.

There is no central project-level `.env` file.

## Running the frontend

Frontend uses its own `node_modules` and `.env`:

```bash
cd frontend
npm install
npm run dev
```

The frontend will be available at `http://localhost:3000`.

## CI checks

Every push to `main` and every pull request runs two checks in [`.github/workflows/ci.yml`](.github/workflows/ci.yml):

- Frontend: `npm run build`
- Backend: `uv run pytest`

## Project plan

The complete product and architecture plan is available at [`docs`](docs/Sank.pdf).

