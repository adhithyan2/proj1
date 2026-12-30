# LASAK EDU / PadiMate — Operations Runbook

Local/staging operations for the Flask backend + React frontend.
Production go-live additionally requires every item in
`docs/PRODUCTION_CHECKLIST.md`. Security posture: `backend/SECURITY.md`.

## Stack at a glance

- Backend: Flask (`backend/app.py`, gunicorn in production), JWT auth
  (HS256, `jti` + logout denylist since Increment 6).
- Database: Postgres in production (`DATABASE_URL`); SQLite only for
  local dev/tests. Schema via Alembic (`backend/migrations`).
- Redis (optional but recommended): shared rate limiting when
  `REDIS_URL` is set; in-memory fallback otherwise.
- Storage: local disk by default; S3-compatible when
  `STORAGE_BACKEND=s3` + `S3_BUCKET` (see `backend/storage.py`).
- Code execution (CodeArena): **disabled by default in production**
  (`CODE_EXECUTION_ENABLED`); enable only with a sandboxed executor.
- Logs: structured JSON to stdout (request id, method, path, status,
  duration; no bodies/headers/secrets). `LOG_LEVEL` controls level.

## Local development

Backend (from repo root):

```bash
python -m venv .venv && . .venv/bin/activate   # or existing venv
pip install -r backend/requirements-dev.txt
cp .env.example backend/.env   # then edit: set real dev secrets
cd backend
alembic upgrade head           # or rely on DB_AUTO_CREATE in dev
python app.py                  # 127.0.0.1:5000, debug opt-in FLASK_DEBUG=1
```

Frontend: `cd frontend && npm ci && npm run dev` (Vite, port 5173).

Tests: `cd backend && python -m pytest tests/ -q`

## Docker Compose (Postgres + Redis + backend)

```bash
docker compose up --build      # backend on 127.0.0.1:5000
docker compose ps              # healthchecks: postgres/redis/backend
docker compose logs -f backend
docker compose down            # add -v to drop local data volumes
```

The compose backend uses the stock `python:3.12-slim` image with the
repo bind-mounted and installs dependencies on start — suitable for
local/staging verification, **not** a production image. Migrations
run automatically on backend start in compose (`alembic upgrade head`
before gunicorn). Override the placeholder secrets via environment /
`.env` anywhere beyond a laptop.

> Environment note (2026-12-29): the development VM used for
> Increment 6 had no Docker, `psql`, or Playwright available, so the
> compose stack and Postgres migration path are validated by YAML
> parsing, SQLite migration runs, and the CI workflow definition —
> not by a live compose boot. First operator with Docker should run
> the commands above and record the result.

## Migrations

```bash
cd backend
# IMPORTANT: import authz first so the revoked_tokens model (defined
# in backend/authz.py) is in the metadata migrations/env.py reads.
python -c "import authz; from alembic.config import main; main(argv=['upgrade','head'])"
python -c "import authz; from alembic.config import main; main(argv=['check'])"
python -c "import authz; from alembic.config import main; main(argv=['current'])"
```

- Current head: `0010_unique_constraints` (Increment 8). Option A
  landing sequence: `docs/DEPLOY_OPTION_A.md`.
- Existing pre-Alembic databases: back up, then
  `alembic stamp 0001_baseline` before upgrading (see SECURITY.md).
- Never enable `DB_AUTO_CREATE` in production; schema changes are an
  explicit migration step in the deploy.
- Rollback: `alembic downgrade -1` (test on a copy first; downgrades
  drop tables/columns and lose their data).

## Health & readiness

- `GET /api/health` — liveness only (process up). Use for container /
  load-balancer health checks; it intentionally ignores dependencies.
- `GET /api/ready` — DB ping, migration head, storage and Redis
  status. `200 {"status":"ready"|"degraded", ...}` when the DB is
  reachable; `503` when it is not. `degraded` means an optional
  dependency (Redis/storage) or the migration head needs attention.
- Every response carries `X-Request-ID`; send one from the client /
  proxy to correlate logs. Access logs are JSON lines on stdout.

## Common incidents

### App refuses to start in production
`SECRET_KEY`/`JWT_SECRET_KEY` unset with `FLASK_ENV=production` —
by design (fail-fast). Set both in the platform secret store; never
commit them.

### Users suddenly logged out / 401s everywhere
- `JWT_SECRET_KEY` rotated → all tokens invalid (expected; users log
  in again). This is also the emergency lever to kill pre-Increment-6
  tokens that have no `jti` and cannot be individually revoked.
- Denylist table missing (migration 0006 not applied): token checks
  fail closed, so authenticated routes 401. Run migrations.
- Clock skew between issuer/verifier hosts breaks `exp` checks.

### 429 responses
Rate limits: auth 10/min/IP, AI 60/min/user-or-IP (configurable:
`AUTH_RATE_LIMIT_PER_MINUTE`, `AI_RATE_LIMIT_PER_MINUTE`). Behind a
proxy all users may share one IP — set `REDIS_URL` for shared limits
and only trust forwarded headers from your own proxy (the app does
not trust `X-Forwarded-For` by default). Check `Retry-After`.

### CodeArena run/submit returns 403 "Code execution is disabled"
Expected in production until `CODE_EXECUTION_ENABLED=true` **and** a
sandboxed executor (`CODEARENA_EXECUTOR_URL` / Piston) is configured.
Never set `LOCAL_EXECUTOR=1` in production (ignored there anyway).

### AI endpoints 401/403 or 502
401 = no/invalid JWT (StudyVerse, coach, tutor AI, YouTube proxy all
require auth since Increment 6); 403 = non-student role on
per-student data, or admin without explicit `student_id`. 502 =
upstream AI provider failure — check `GROQ_API_KEY` and provider
status; the app does not fabricate AI results.

### Tutor images 401/404
Images are owner-only and require the `Authorization` header (plain
`<img src>` no longer works — use authenticated blob fetches).
404 also covers other students' images (existence is not leaked).

### Redis down
App keeps serving with in-memory rate limits; `/api/ready` reports
redis `degraded`. Restore Redis; no restart needed (client retries
on later requests after a failure is cached per URL — restart the
backend if it stays degraded after Redis recovers).

### Storage errors / uploads missing
Check `STORAGE_BACKEND`, `S3_BUCKET`, `S3_ENDPOINT_URL`, credentials
chain, and local disk space/permissions for `LOCAL_STORAGE_DIR`.
Generated/edited tutor images are still written to the local
`instance/generated_images` dir even when uploads use S3 — on
ephemeral hosts they will not survive restarts (see SECURITY.md).

## Backups & restore (minimum)

- Postgres: scheduled `pg_dump` (or provider PITR) + tested restore
  into a scratch database at least monthly. Record restore time.
- Uploads/storage bucket: versioning or periodic sync; local-disk
  deployments must back up `backend/uploads` and
  `backend/instance/generated_images`.
- Secrets: stored in the platform secret manager, with a documented
  rotation procedure (rotating `JWT_SECRET_KEY` logs everyone out).

## Deploy outline (once checklist is green)

1. CI green (`.github/workflows/ci.yml`: pytest, Postgres Alembic
   upgrade+check, frontend build).
2. Back up DB; run migrations as a release step; verify `/api/ready`.
3. Deploy backend (gunicorn) + frontend build; smoke test login,
   one LASAK module, logout (token must stop working), `/api/health`.
4. Watch JSON logs for 5xx/429 spikes; roll back by redeploying the
   previous build (migrations only roll back with a tested downgrade).
