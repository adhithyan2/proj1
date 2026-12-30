# Backend security status & TODOs

Backend Increment 1 (local only, not deployed). This file tracks what
was fixed, what remains, and decisions a reviewer should know about.
Fix the remaining items before real student data or any public
deployment.

## Fixed in Increment 1

- **Hardcoded fallback secrets removed** (`config.py`). Secrets come
  from env only. `FLASK_ENV=production` / `APP_ENV=production` fails
  fast if `SECRET_KEY`/`JWT_SECRET_KEY` are unset; dev generates an
  ephemeral per-process random secret with a warning.
- **Default admin removed** (`app.py` startup and `seed_quizzes.py`
  no longer create an admin or print credentials; `seed_quizzes.py`
  now requires an existing admin). Use `backend/seed_admin.py` with
  `ADMIN_EMAIL`/`ADMIN_PASSWORD` env vars (idempotent, refuses when
  unset, min 12-char password, never prints the password).
  ⚠️ Existing databases may still contain the old default admin
  account — rotate it via `seed_admin.py` (same email) or delete it.
  Also rotate `SECRET_KEY`/`JWT_SECRET_KEY` anywhere the old
  fallbacks might have been in effect, which invalidates old JWTs.
- **Admin blueprint authenticated** (`routes/admin.py` +
  `authz.admin_guard` via `before_request`, so future admin routes
  are covered by default): 401 without a valid JWT, 403 for
  non-admin roles. Only `admin`/`superadmin` token roles count;
  college-scoped `college_admin`/`faculty` are deliberately excluded
  (they have college-scoped routes in `routes/college.py`).
- **Report PDF authenticated + ownership-checked**
  (`routes/report.py`): owning student or platform admin only.
  Breaking client change: the `Authorization: Bearer` header is
  required, so plain `<a href>` download links must become
  authenticated blob fetches.
- **Student path-id routes ownership-checked** (`routes/student.py`):
  every route with `<int:student_id>` in the path (dashboard,
  progress, analyze, level, cognitive-profile, prediction, explain,
  learning-path(+generate), gamification, notifications list /
  mark-all-read, chats/all) requires a JWT whose `user_id` matches,
  or a platform-admin JWT.
- **CORS allowlist** (`app.py`, `config.CORS_ORIGINS`): from
  `CORS_ORIGINS` env; localhost:5173/3000 defaults in dev only;
  production default is no cross-origin access.
- **Auth rate limiting** (`ratelimit.py`): in-memory sliding window
  on student login, register, and admin login; default
  10/min/IP (`AUTH_RATE_LIMIT_PER_MINUTE`), 429 + `Retry-After`.
  Per-process only — see limitations below.
- **Dev server hardened**: `python app.py` binds 127.0.0.1 by
  default (`HOST` to override); debugger only with `FLASK_DEBUG=1`
  and never in production.
- **Test baseline**: `backend/tests/` (pytest) covering the above.
- `backend/requirements.txt` synced with the root list (it was
  missing `groq`, `requests`, `Pillow`, `psycopg2-binary`; unused
  `WeasyPrint` dropped). Dev deps in `backend/requirements-dev.txt`.

## SECURITY_TODO — remaining known gaps

Identity is still *asserted* rather than authenticated in places.
Each helper below verifies a JWT if present but falls back to a
client-supplied `student_id` (body/query) when the token is missing
or invalid. Remove the fallbacks (401 instead) once clients are
confirmed to always send tokens, and add ownership tests per route:

- `routes/quiz.py` `_student_id()` — body/query fallback.
- `routes/studyverse.py` `student_id_from_request()` — same.
- `routes/codearena.py` `student_id_from_request()` — same.
- `routes/communication_coach.py` `student_id_from_request()` — same.
- `routes/student.py` `_get_student_id()` (video-history etc.) —
  body fallback.

Student routes without a `student_id` path arg are not yet
ownership-checked, notably:

- Chat sessions/messages by `session_id`, tutor projects/library by
  id, tutor images (`GET /student/tutor-images/<filename>` is
  served by filename — check path traversal and whether `<img>`
  usage needs signed URLs), notification mark-read by
  `notification_id`, YouTube search/defaults, tutor
  generate-image/transcribe/extract (AI cost abuse surface).

Other items:

- **Rate limiting** covers only login/register/admin-login.
  Forgot/reset-password and all AI endpoints (Groq cost) are
  unlimited. The in-memory limiter is per-process: multiple
  gunicorn workers/serverless instances multiply the effective
  limit and reset on restart. Move to Redis/edge limiting for any
  real deployment; only trust `X-Forwarded-For` behind a known
  proxy (currently `remote_addr` is used as-is).
- **JWT lifecycle**: HS256, 1-day default / 30-day remember-me, no
  refresh or revocation, stored in web storage (XSS-exposed).
  Sanitise AI/Markdown rendering on the frontend; consider
  httpOnly cookies + CSRF protection as a later step.
- **College routes** (`routes/college.py`) already decode the actor
  and scope by college — the pattern to generalise — but they were
  not re-audited line-by-line in this increment.
- **File uploads** (StudyVerse PDF/image): extension allowlist
  exists; size limits exist in places; content-type sniffing and
  storage location not verified.
- **Pickle ML models** (`ml_model.py` loads committed `.pkl` files
  at import): only safe while those files are trusted; never accept
  uploaded pickles. Consider replacing with a safer format.
- **Import-time side effects**: importing the app still loads ML
  pickles (`ml_model.py`). The chat tutor client is now lazy
  (created on first AI use), so `GROQ_API_KEY` is no longer needed
  just to import/run non-AI endpoints; check other AI clients for
  the same pattern as they are touched.
- **Deployment config** (outside this increment's file scope):
  `render.yaml` does not set `SECRET_KEY` or `FLASK_ENV=production`
  — with production fail-fast, set both (plus `CORS_ORIGINS`)
  before deploying, or the app will (correctly) refuse to start /
  run with ephemeral dev secrets. Vercel env likewise unverified.
  Two deployment paths (Vercel serverless + Render) still coexist.

## Migrations (Alembic) — done in Increment 2

Alembic is wired (`backend/alembic.ini`, `backend/migrations/env.py`,
URL from `DATABASE_URL`, metadata from `models` + `lasak_models`):

- `0001_baseline`: legacy PadiMate schema as of Increment 1.
  Existing pre-Alembic databases must `alembic stamp 0001_baseline`
  (after backup), not run it.
- `0002_lasak_curriculum`: role/avatar/status/leaderboard columns on
  `students`, `name`/`is_active` on `admin`, and 13 `lasak_*` tables.
- Startup `ALTER TABLE` blocks and the `__main__` column additions are
  removed. `db.create_all()` + legacy additive ALTERs in
  `create_app()` run only when `DB_AUTO_CREATE` is on (dev/test
  default, off in production). Production schema changes are an
  explicit `alembic upgrade head` deploy step, never at import.
- Verified: fresh SQLite `upgrade head`, `alembic check` clean
  (metadata matches migrated schema), downgrade to baseline.
  Postgres compatibility is by construction (standard types only);
  not yet run against a real Postgres instance.

LASAK APIs derive identity from the JWT only; student endpoints reject
staff/admin tokens, admin curriculum endpoints require platform admin,
registration always creates `role='student'`, inactive admin accounts
cannot log in, and XP awards are ledger rows with unique idempotency
keys (double submit awards once).

## Increment 6 hardening (2026-12-29, local only)

- **Identity fallbacks removed**: `quiz._student_id`,
  `studyverse.student_id_from_request`,
  `codearena.student_id_from_request`,
  `communication_coach.student_id_from_request` and
  `student._get_student_id` now resolve via
  `authz.require_student_id()` — verified JWT only. Anonymous/invalid
  → 401, non-student roles → 403, platform admins must explicitly
  name `student_id` (body/query) to act for a student; a student
  token's own id always wins over any supplied id. Public catalogs
  (quiz list, CodeArena problems) stay public but only annotate
  per-student state from a JWT (`authz.optional_student_id`).
- **Student ownership**: chat sessions/messages, tutor
  projects/library/images, and notification mark-read are
  owner-checked (404 for other students, admin exempt). Tutor image
  serving requires the `Authorization` header, an extension/filename
  allowlist, owner check (GeneratedImage row or `up_<id>_…` upload
  name), safe storage join, `nosniff`, private cache headers.
  **Breaking**: plain `<img src>` tutor images and any client relying
  on `student_id` body/query identity must send the JWT.
- **AI auth + rate limits**: StudyVerse and Communication Coach
  blueprints require a valid JWT; AI-cost routes (chat send,
  generate-image, transcribe, extract, YouTube search/defaults,
  StudyVerse/coach POSTs, CodeArena run/submit) are rate-limited
  (`AI_RATE_LIMIT_PER_MINUTE`, default 60/user-or-IP). Forgot/reset
  password joined the auth limiter.
- **Code execution gate**: `CODE_EXECUTION_ENABLED` — default
  **disabled in production**, enabled in dev; run/submit return 403
  when disabled (web static-check submissions unaffected).
  `LOCAL_EXECUTOR=1` is ignored in production.
- **JWT revocation**: new tokens carry `jti`/`iat`;
  `POST /api/auth/logout` denylists the jti (`revoked_tokens`,
  migration `0006_hardening`, model in `authz.py`);
  `authz.decode_token` rejects denylisted jtis and fails closed if
  the table is missing. **Compat**: pre-Increment-6 tokens have no
  jti, cannot be revoked individually, and remain valid until `exp`
  (≤30 days remember-me) — rotate `JWT_SECRET_KEY` to kill them now.
  Blueprints that decode JWTs themselves (college/LASAK routes, not
  in this increment's file scope) must be checked for revocation or
  migrated to `authz` helpers.
- **Rate limiter backends**: Redis sorted-set limiter when
  `REDIS_URL` is set (`redis` optional/lazy, fake-client tested),
  in-memory fallback on absence/failure (degraded, logged).
- **Storage**: `backend/storage.py` — local default, S3-compatible
  via `STORAGE_BACKEND=s3`/`S3_BUCKET` (`boto3` optional/lazy, mock
  tested), strict key validation + safe join. Wired into tutor image
  upload/serve/delete. Generated/edited tutor images still write to
  the local `instance/generated_images` dir (serve falls back to it),
  so on ephemeral hosts they do not survive restarts.
- **Headers/logging/health**: security headers on every response
  (nosniff, frame deny, referrer/permissions policy, CSP, COOP; HSTS
  in production/behind https), `X-Request-ID` echo/generation,
  structured JSON access logs (no query/headers/body/secrets),
  `GET /api/health` (liveness) and `GET /api/ready` (DB ping,
  migration head, storage/redis degraded status; 503 only if DB
  down). Request bodies capped (`MAX_CONTENT_LENGTH`, 32 MB).
- **Infra**: `docker-compose.yml` (Postgres+Redis+backend,
  healthchecks; stock python image + bind mount — local/staging
  only, no production Dockerfile yet), `.github/workflows/ci.yml`
  (pytest + Postgres Alembic upgrade/check + frontend build;
  `deploy.yml` untouched). Alembic commands must `import authz`
  first so `revoked_tokens` is in the metadata `migrations/env.py`
  reads (env.py was outside this increment's file ownership).
  No Docker/psql/Playwright on the dev VM: compose/Postgres path is
  YAML-validated + CI-defined + SQLite-migration-verified, not
  live-booted. See `docs/RUNBOOK.md` / `docs/PRODUCTION_CHECKLIST.md`.
- **Dependency audit (attempted, blocked)**: `pip-audit` is not
  installed in the backend venv and was not installed (no fetching
  new code for an audit); `npm audit` was denied by the registry
  policy (403). No dependency versions were changed. Before release:
  run both audits in CI, and consider pinning the loose floors
  (`requests>=`, `Pillow>=`, `pypdf>=`, `groq>=`, `psycopg2-binary>=`)
  to tested versions. Optional `redis`/`boto3` are commented in
  requirements, not installed by default.

### Remaining gaps after Increment 6

- College/LASAK blueprint JWT decoding + revocation check (above).
- JWT in web storage, no refresh rotation; httpOnly cookies + CSRF
  still a future step. Frontend Markdown/AI rendering sanitisation
  is the frontend worker's scope — verify before release.
- Generated/edited tutor images local-only (above); LASAK assignment
  uploads have their own local path (not storage.py) — unify.
- Upload content-type sniffing beyond extension allowlists.
- Pickle ML models, import-time side effects (unchanged).
- CSP allows inline styles + https img/font/connect for the current
  frontend; tighten after a browser-verified asset inventory.
