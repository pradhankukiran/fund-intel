# Deploying Fund-Intel

## Prerequisites

- A host with Docker + Docker Compose installed
- A domain pointing at that host (Caddy needs it for Let's Encrypt)
- (Optional) A Sentry project, an Anthropic API key

## Environment

Copy `.env.example` to `.env` and fill in:

| Var                                    | Required | Notes |
|----------------------------------------|----------|-------|
| `POSTGRES_PASSWORD`                    | yes      | Postgres superuser password (also used by the app user) |
| `PHX_HOST`                             | yes      | FQDN Caddy will serve + embed in the web bundle         |
| `FUND_INTEL_ANTHROPIC_API_KEY`         | for NL query | `sk-ant-api03-…`; leave empty to disable `/api/query` |
| `FUND_INTEL_MAX_NL_QUERIES_PER_DAY`    | no       | Default 500; guards Claude spend                        |
| `FUND_INTEL_REDIS_URL`                 | no       | Auto-set to `redis://redis:6379/0` in compose. Shared rate-limit + NL-budget state across api replicas. Unset = in-process counters (single replica only). |
| `SENTRY_DSN`                           | no       | Enables error tracking when set                         |

## First boot

```bash
docker compose -f docker-compose.prod.yml up -d --build
```

On first start the `api` container runs `alembic upgrade head`, creating the schema. Caddy obtains a certificate from Let's Encrypt (~30s on first boot).

Check liveness and readiness:

```bash
curl -I https://$PHX_HOST/health   # → 200
curl -sS https://$PHX_HOST/ready   # → {"status":"ok","checks":{...}}
```

## Upgrading

```bash
git pull
docker compose -f docker-compose.prod.yml up -d --build
```

Migrations run automatically on container start. Roll forward only — no automatic downgrade.

## Backups

`scripts/backup.sh` dumps the database, gzips, rotates 14 days. Wire it into host cron:

```
0 2 * * *   cd /opt/fund-intel && ./scripts/backup.sh
```

Restore:

```bash
gunzip -c backups/fund_intel_20260419T020000Z.sql.gz \
  | docker compose -f docker-compose.prod.yml exec -T db psql -U fund_intel fund_intel
```

## Rotating the Anthropic key

1. Issue a new key in the Anthropic console.
2. Update `.env`: `FUND_INTEL_ANTHROPIC_API_KEY=sk-ant-api03-new…`.
3. `docker compose -f docker-compose.prod.yml up -d api` (recreates only the API container).
4. Revoke the old key in the Anthropic console.

## Troubleshooting

- **Caddy 502** — `docker compose logs api`; verify `/health` works from inside the api container.
- **Ready returns 503** — check the `checks` field; DB unreachable means Postgres isn't healthy yet.
- **NL query 429 "Daily NL query budget reached"** — raise `FUND_INTEL_MAX_NL_QUERIES_PER_DAY` and restart api.
- **WeasyPrint missing fonts** — install `fontconfig` + `ttf-dejavu` in the runner stage (already included).
- **Prometheus scrape** — `/metrics` is served behind Caddy and blocked there (`respond @metrics "not found" 404`). Scrape from within the Docker network instead.
