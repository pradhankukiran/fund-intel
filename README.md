<div align="center">

<img src=".github/banner.svg" alt="Fund-Intel" width="440"/>

### Allocator-grade risk & performance intelligence.

Upload an MT5 or CSV statement → deterministic metrics, drift alerts, PDF tearsheets, natural-language queries.

<br>

[![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Next.js](https://img.shields.io/badge/Next.js-16-000000?logo=nextdotjs&logoColor=white)](https://nextjs.org/)
[![React](https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=black)](https://react.dev/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-4169E1?logo=postgresql&logoColor=white)](https://www.postgresql.org/)
[![Docker](https://img.shields.io/badge/Docker-ready-2496ED?logo=docker&logoColor=white)](https://www.docker.com/)
[![Anthropic](https://img.shields.io/badge/Anthropic-Claude-D97757?logo=anthropic&logoColor=white)](https://www.anthropic.com/)
[![Prometheus](https://img.shields.io/badge/Prometheus-metrics-E6522C?logo=prometheus&logoColor=white)](https://prometheus.io/)
[![Sentry](https://img.shields.io/badge/Sentry-integrated-362D59?logo=sentry&logoColor=white)](https://sentry.io/)
[![Tests](https://img.shields.io/badge/tests-26%20passing-success)](#-testing)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

</div>

---

## ✨ Features

- **📈 Deterministic metrics** — Sharpe, Sortino, Calmar, max drawdown, concentration (HHI), exposure, drift. No AI-generated numbers.
- **🔍 Natural-language queries** — Ask Claude questions in English; tool-use loop over your data with prompt caching and a daily budget cap.
- **📄 PDF tearsheets** — WeasyPrint-rendered allocator-grade reports, downloadable from the UI.
- **🚨 Style-drift alerts** — Concentration / asset-class / holding-period shifts vs a historical baseline.
- **🧩 Pluggable parsers** — MT5 HTML + generic CSV today; easy to add brokers.
- **🐳 One-command deploy** — Multi-stage Dockerfiles + prod `docker-compose` with Caddy auto-TLS.
- **📊 Full observability** — `/health`, `/ready`, Prometheus `/metrics`, Sentry error tracking, structured JSON logs, request-ID propagation.
- **🛡 Production-safe** — Transactional uploads, query caps, per-route rate limits, prompt caching, tool-result size limits.

## 🧭 Architecture

```
┌──────────┐     ┌──────────────────────────┐     ┌────────────┐
│  Browser │◄─HTTPS──┤ Caddy (auto-TLS)    │──►──┤ Next.js    │
└──────────┘     │                          │     │ (standalone)│
                 │  /api/* + /health →──────┼──►──┤ FastAPI    │──►──┤ Postgres │
                 │                          │     │            │     └────────────┘
                 └──────────────────────────┘     │            │
                                                  │ RoomServer │··►·· Anthropic Claude
                                                  │ MetricsEng │      (tool-use loop)
                                                  │ WeasyPrint │
                                                  └────────────┘
```

Upload → dedup (SHA-256) → parse → transactional insert → metrics / tearsheet / NL query over the persisted data.

## 🚀 Quick start

### Local development

```bash
git clone https://github.com/<you>/fund-intel.git
cd fund-intel

# Start dev Postgres
docker compose up -d db

# Backend
cd backend
uv sync
uv run alembic upgrade head
uv run uvicorn fund_intel.main:app --reload

# Frontend (separate terminal)
cd frontend
npm install
npm run dev
```

Open http://localhost:3000. Upload a synthetic statement via the UI, or:

```bash
uv run python scripts/generate_synthetic.py    # generates backend/test_statement.html
curl -F "file=@backend/test_statement.html" http://localhost:8000/api/upload
```

### Production (Docker + Caddy auto-TLS)

```bash
cp .env.example .env
# Fill in POSTGRES_PASSWORD, PHX_HOST, FUND_INTEL_ANTHROPIC_API_KEY

docker compose -f docker-compose.prod.yml up -d --build
```

The API container runs `alembic upgrade head` on boot. Caddy issues Let's Encrypt certificates automatically.

## 📡 REST API

Base URL: `/api`. All endpoints return JSON; errors use FastAPI's default `{"detail": "..."}` shape.

| Method | Path                              | Description                                   |
|--------|-----------------------------------|-----------------------------------------------|
| POST   | `/upload`                         | Ingest an MT5 HTML or CSV statement           |
| POST   | `/upload/tag-strategy`            | Attach a strategy tag to a set of trades      |
| GET    | `/sources`                        | List uploaded data sources (paginated)        |
| GET    | `/trades`                         | List trades with filters (source/symbol/etc.) |
| GET    | `/metrics/summary`                | Headline metrics (Sharpe, Sortino, drawdown…) |
| GET    | `/metrics/equity-curve`           | Per-day equity + drawdown points              |
| GET    | `/metrics/pnl-attribution`        | PnL grouped by symbol / strategy / period     |
| GET    | `/metrics/exposure`               | Top-N exposures by absolute PnL               |
| GET    | `/metrics/asset-class-breakdown`  | PnL by asset class                            |
| GET    | `/metrics/drift`                  | Style-drift alerts (recent vs baseline)       |
| POST   | `/query`                          | Natural-language question over a source       |
| GET    | `/tearsheet/preview`              | Tearsheet HTML fragment                       |
| GET    | `/tearsheet/download`             | Tearsheet PDF download                        |
| GET    | `/audit/{metric_id}`              | Audit trail (trade lineage) for a metric      |

Operational:

| Method | Path       | Purpose                                    |
|--------|------------|--------------------------------------------|
| GET    | `/health`  | Liveness                                   |
| GET    | `/ready`   | Readiness (DB, upload dir, Anthropic key)  |
| GET    | `/metrics` | Prometheus scrape (HTTP request histograms, BEAM process metrics) |

## 🧩 Project structure

```
backend/
├─ fund_intel/
│  ├─ main.py              FastAPI app: CORS, rate limit, Sentry, structlog, request-id
│  ├─ config.py            pydantic-settings (FUND_INTEL_ env_prefix)
│  ├─ db.py                asyncpg + psycopg engines
│  ├─ models.py            SQLAlchemy 2.0 declarative
│  ├─ health.py            /health + /ready
│  ├─ logging_config.py    structlog console/JSON formatter
│  ├─ ratelimit.py         slowapi limiter with X-Forwarded-For support
│  ├─ audit/tracer.py      trade-lineage recording
│  ├─ drift/detector.py    baseline-vs-recent alerting
│  ├─ metrics/             Sharpe, Sortino, drawdown, concentration, engine
│  ├─ nlquery/             Claude tool-use runner (caching, retries, budget)
│  ├─ parsers/             MT5 HTML, generic CSV, normalizer
│  ├─ routers/             upload, metrics, query, tearsheet, audit
│  ├─ synthetic/           synthetic MT5 statement generator
│  └─ tearsheet/           Jinja2 + Matplotlib + WeasyPrint PDF
├─ migrations/             Alembic async template, baseline + schema revs
├─ tests/                  pytest + httpx (unit + integration)
├─ pyproject.toml          uv-managed deps + ruff + pytest config
├─ Dockerfile              multi-stage (WeasyPrint runtime deps)
└─ entrypoint.sh           alembic upgrade head → uvicorn

frontend/
├─ src/app/                Next.js 16 App Router pages (dashboard, upload, query, tearsheet)
├─ src/components/         KPI strip, charts, panels, file upload, query interface
├─ src/lib/                API client, types, formatters
├─ next.config.ts          output: "standalone" for Docker
└─ Dockerfile              multi-stage Node standalone

scripts/
├─ generate_synthetic.py   synthetic MT5 HTML for demos
├─ seed.py                 generate + upload via API
└─ backup.sh               pg_dump → gzip → 14-day rotation

Caddyfile                  reverse proxy + TLS
docker-compose.yml         dev Postgres only
docker-compose.prod.yml    api + web + db + Caddy
```

## 🧪 Testing

```bash
make test            # pytest (backend) + vitest + tsc (frontend) — 26 + 15 tests
make lint            # ruff + eslint
make check           # lint + test
```

Covers:
- **Backend unit** — parser (MT5 happy path + malformed rejection), normalizer asset-class grid.
- **Backend integration** — `/health`, `/ready`, `/metrics` Prometheus format, upload dedup, upload-parse-failure leaves no rows or files.
- **Frontend component** — format helpers (null-safe `profit_factor`), KpiStrip, TagStrategyDialog (click, submit, error).
- **Frontend e2e** — Playwright chromium smoke over `/`, `/upload`, `/query`, `/tearsheet`. Run via `cd frontend && npm run test:e2e` with backend up.

## 🔐 Security

| Layer          | Hardening                                                                     |
|----------------|-------------------------------------------------------------------------------|
| Transport      | TLS via Caddy; `X-Forwarded-Proto` trusted; `force_ssl` not applicable (Caddy terminates) |
| Input          | Upload file-type + size caps; SHA-256 dedup; path-traversal-safe filename storage |
| Rate limits    | 10/min upload, 20/min query+preview, 10/min pdf, 30/min tag-strategy (per IP) |
| Claude budget  | Per-day query cap (process-local; set `FUND_INTEL_MAX_NL_QUERIES_PER_DAY`)    |
| Tool results   | `source_trade_ids` stripped from Claude-visible payload; per-group truncation |
| DB             | Transactional upload; composite unique `(source_id, ticket)` prevents dup trades |
| Secrets        | `.env` gitignored; fail-fast on missing required envs                         |
| Auth           | **Single-tenant** — not yet. Put it behind a firewall / VPN until auth lands. |

## 📊 Observability

| Endpoint       | Purpose                                                         |
|----------------|-----------------------------------------------------------------|
| `/health`      | Liveness (200 if process alive)                                 |
| `/ready`       | Readiness (DB `SELECT 1` + upload dir writable + key presence)  |
| `/metrics`     | Prometheus scrape (FastAPI request histograms + BEAM process)   |

- **Structured logs** — structlog JSON in prod (`FUND_INTEL_ENVIRONMENT=prod`), dev-friendly console in dev.
- **Request ID** — echoed back as `X-Request-ID`; propagated into every log line.
- **Sentry** — set `SENTRY_DSN` to activate; captures unhandled exceptions with request context.

## 🛣 Roadmap

- [x] Redis backend for rate limiting + NL budget (horizontal scale)
- [x] Frontend strategy-tagging UI
- [x] Frontend component tests (Vitest + RTL)
- [x] Playwright end-to-end smoke
- [x] GitHub Actions CI
- [ ] Auth (email / magic link / OAuth)
- [ ] Multi-tenant schema + per-user rate limits
- [ ] S3-compatible object storage for uploads

## 📄 License

[MIT](LICENSE) © Kiran Pradhan
