# Production Checklist — LASAK EDU / PadiMate

Do not put real student data on a public deployment until every
**Blocker** is checked. Status as of Option A landing prep (2026-12-30, local
only — nothing below has been deployed or verified live).

## Blockers

- [ ] **Secrets**: `SECRET_KEY` + `JWT_SECRET_KEY` set from a secret
  manager (app fails fast in production without them); old fallback
  secrets and the old default admin rotated/removed in any existing
  DB (see `backend/SECURITY.md`).
- [ ] **Environment**: `FLASK_ENV=production`, `DB_AUTO_CREATE` unset/
  false, `CORS_ORIGINS` = exact production origins only.
- [ ] **Database**: managed Postgres; `alembic upgrade head` run as a
  release step (head `0010_unique_constraints`, Render
  `preDeployCommand` in Option A); `/api/ready` shows migration
  `ok`. Postgres live-verified locally via embedded PG 16.2
  (Increment 8); full pytest still runs SQLite — see
  `docs/POSTGRES_READINESS.md`.
- [ ] **Backups**: automated DB backups + a tested restore; uploads/
  storage backup or bucket versioning.
- [ ] **TLS + proxy**: HTTPS everywhere, HSTS at the edge, request-id
  propagation; only trust forwarded headers from your own proxy.
- [ ] **Code execution**: stays disabled (`CODE_EXECUTION_ENABLED`
  unset/false) unless a sandboxed Judge0/Piston executor is deployed
  and load/abuse-tested. `LOCAL_EXECUTOR` never set in production.
- [ ] **Frontend auth changes shipped**: tutor images and report PDF
  fetched with `Authorization` header (blob URLs), logout calls
  `POST /api/auth/logout` and discards the token, clients always send
  JWT (no `student_id` body/query identity anywhere).
- [ ] **Admin account**: created via `seed_admin.py` with a strong
  password; no default/shared admin credentials.
- [ ] **Dependency audit**: `pip-audit` + `npm audit` run in CI or
  pre-release; criticals fixed or risk-accepted in writing
  (Increment 8: pip-audit 30/31 fixed, Pillow CVE-2026-137940
  has no fix yet; npm audit blocked locally, report-only in CI).
- [ ] **Legal/privacy**: student-data handling, consent, retention,
  and AI-provider data-sharing reviewed for the deployment context.

## Strongly recommended

- [ ] **Redis**: `REDIS_URL` set so rate limits are shared across
  instances; `/api/ready` redis `ok`.
- [ ] **Object storage**: `STORAGE_BACKEND=s3` + bucket for uploads
  (ephemeral disks lose local files). Note generated/edited tutor
  images still write locally — move or accept loss on restart.
- [ ] **Dockerfile**: pinned, non-root production image (compose file
  is a local/staging convenience, not a production image).
- [ ] **Process model**: gunicorn workers sized for the host; AI
  endpoints have long timeouts — consider separate worker pool/queue
  so AI latency cannot starve CRUD traffic.
- [ ] **Monitoring/alerts**: uptime on `/api/health`, readiness on
  `/api/ready`, 5xx/429 log alerts, disk/DB/Redis saturation.
- [ ] **Email**: SMTP configured for password reset; reset flow
  tested end-to-end (dev token echo is debug-only).
- [ ] **AI budget guardrails**: provider spend caps/alerts; AI rate
  limits (`AI_RATE_LIMIT_PER_MINUTE`) tuned; abuse test chat/image/
  transcribe endpoints.
- [ ] **CSP review**: shipped CSP allows inline styles + https
  images/fonts/connect for current frontend/AI assets; tighten once
  the frontend asset inventory is final, and test in a real browser.
- [ ] **Load test**: quiz attempt start/submit and LASAK module flows
  at expected cohort size on staging Postgres.

## Known limitations to accept or fix

- JWTs live in web storage (XSS-exposed); no refresh-token rotation.
  Logout revokes via denylist (`jti`); pre-Increment-6 tokens without
  `jti` remain valid until expiry unless the secret is rotated.
- Some non-owned blueprints (college, LASAK) decode JWTs themselves;
  confirm each checks revocation or migrate them to `authz` helpers.
- ML pickle models load at import — only trusted, committed files;
  never accept uploaded pickles.
- Option A chosen 2026-12-30: Render backend + Postgres, Vercel
  frontend only (`docs/DEPLOY_OPTION_A.md`). The old Vercel
  serverless Flask path (`api/index.py`) is unused in Option A;
  deleting it is a separate explicit decision.
- `render.yaml` contains no secret values; `sync: false` vars must
  be set in the Render dashboard. `DATABASE_URL` is wired from
  the blueprint database.
