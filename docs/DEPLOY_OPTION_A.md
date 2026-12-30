# LASAK EDU — Deploy Option A: Render (backend + Postgres) + Vercel (frontend)

**Status: prepared locally 2026-12-30. Nothing pushed, deployed, or
shared. Push/deploy are NOT yet authorised.**
Decision: user chose Option A from the landing decision sheet
(~$13–16/mo pilot scale without Redis, ~$23–26/mo with; confirm
current plan names/prices on render.com/vercel.com before paying —
usage and plan pricing move).

Architecture in Option A:

- **Vercel** serves only the Vite frontend (`frontend/`, output
  `frontend/build`). It calls the backend directly via
  `VITE_API_URL=https://<render-service>.onrender.com/api`.
  There is deliberately **no `/api` rewrite** in `vercel.json`:
  the old serverless Flask path (`api/index.py`) is not used in
  Option A and must not shadow Render. (That file stays in the repo
  unused; deleting it is a separate, explicit decision.)
- **Render** runs the Flask backend (`render.yaml`, gunicorn,
  1 worker × 4 threads on the 512 MB starter plan) and managed
  Postgres 16 (`lasak-edu-db`, basic-256mb). Singapore region is
  the blueprint default (closest to India); change before first
  sync if the cohort is elsewhere — region cannot move later
  without recreating services.
- **Redis/Key Value is optional** for a single-instance pilot
  (in-memory rate limiting). Uncomment the `keyvalue` block in
  `render.yaml`, set `REDIS_URL`, and add `redis>=5,<6` to
  `backend/requirements.txt` before scaling beyond one instance.
- **Uploads:** Render local disk is ephemeral. Before real
  assignment submissions, choose: Render persistent disk, or
  S3-compatible storage (`STORAGE_BACKEND=s3`, see env table).
  Tutor generated images still write locally and will not survive
  restarts (known limitation, `backend/SECURITY.md`).
- Deploys are **manual** (`autoDeploy: false`, GitHub deploy
  workflow is manual-dispatch only) until the pilot is stable.
  A push must never deploy by accident.

---

## Landing sequence (in order)

Owner + date each step when done. Steps 1–2 need the user; nothing
here has been started.

1. **Repo access.** Decide: push `lasak-edu/full-platform` to
   `Akilesh1708/padimate` (needs write access + a named reviewer),
   or a new repo the user/LASAK owns. If merging to `main`, update
   `branch:` in `render.yaml` and the Vercel production branch.
   Confirm who reviews/merges. *Push is a separate authorisation.*
2. **Accounts + ownership.** Render and Vercel accounts under the
   right owner (user personally vs LASAK EDU — decide now; moving
   later is painful), payment method, billing alerts. Confirm
   current prices on the vendor pages before paying.
3. **Render blueprint.** New → Blueprint → connect repo/branch.
   Confirm plan names (`starter`, `basic-256mb`), region, and
   `preDeployCommand` availability on the plan. The blueprint
   creates Postgres and wires `DATABASE_URL` automatically
   (`fromDatabase`); `SECRET_KEY`/`JWT_SECRET_KEY` are generated.
   Do not paste secret values into git, chat, or tickets.
4. **Render env vars.** Fill every `sync: false` var in the table
   below that applies. `CORS_ORIGINS`, `FRONTEND_BASE_URL`, and
   `LASAK_PUBLIC_BASE_URL` need the Vercel URL from step 5 — set
   placeholders first if Render insists, then correct them before
   opening traffic. No trailing slashes on origins.
5. **Vercel project.** Import the repo, Root Directory `frontend`
   (so `frontend/vercel.json` is authoritative; the root
   `vercel.json` is the synced equivalent if root is the repo).
   Set `VITE_API_URL=https://<render-service>.onrender.com/api`
   for Production (and Preview only if previews should hit the
   same backend — then add each preview origin to `CORS_ORIGINS`
   deliberately; wildcard CORS is never acceptable with JWTs).
   Custom domain placeholders: add the real domain in Vercel
   (e.g. `learn.<lasak-domain>`), then update `CORS_ORIGINS`,
   `FRONTEND_BASE_URL`, `LASAK_PUBLIC_BASE_URL` to that origin
   and redeploy both sides.
6. **AI budget before students.** Create the Groq key, set a hard
   spend cap + alert in the Groq console, set `GROQ_API_KEY` on
   Render, confirm `LASAK_TUTOR_DAILY_LIMIT` (default 20/student/
   day, admin-overridable) and `AI_RATE_LIMIT_PER_MINUTE`.
   The app runs without a Groq key (tutor shows its honest
   demo/unavailable state) — launching without AI is a valid
   pilot choice; launching with an uncapped key is not.
7. **First deploy + release step.** Manual deploy on Render.
   `preDeployCommand` runs Alembic `upgrade head` (head `0010`)
   then idempotent `seed_lasak.py` (18 modules/63 topics/
   144 activities/704 questions, draft content). If pre-deploy
   is unavailable on the plan, run the same two commands from
   the Render shell before opening traffic. Never seed `--demo`
   or the demo cohort in production (both refuse/guarded, but
   don't test that). Verify `GET /api/health` and `/api/ready`
   (DB ok, migration ok; Redis/storage degraded is acceptable
   only if consciously accepted).
8. **Admin + trainer bootstrap.** From the Render shell, with
   credentials passed inline (never committed, never left in
   env vars afterwards):
   `ADMIN_EMAIL=… ADMIN_PASSWORD='…' python seed_admin.py`
   (≥12 chars; idempotent upsert). Log in as admin, create staff
   and trainer accounts in the admin UI, set `is_trainer` only
   for real trainers, assign staff→students and trainer→modules.
   Rotate/remove the bootstrap password from shell history.
9. **Staging smoke.** Run `backend/scripts/staging_smoke.py`
   against the Render URL (see below), then manual checks:
   register → login → dashboard/map → one lesson/practice →
   Google Ads simulation → assignment submit → staff review →
   logout (token must stop working) → password reset email.
10. **Trainer verification gate.** Content is still draft.
    Pilot modules must be 100% trainer-verified in `/trainer`
    (or explicitly risk-accepted in writing) before a real
    cohort. Decide pilot scope (which modules, cohort size,
    dates, named trainer) and whether topics launch with
    "No video yet". This gate, not hosting, is the critical path.
11. **Pilot cohort.** Follow `docs/PILOT_CHECKLIST.md`:
    consent/privacy, backups + tested restore, monitoring/alerts
    on `/api/health` + `/api/ready`, support channel, success
    metrics agreed before launch. Confirm demo accounts are
    absent (`demo-%` emails = 0 rows).
12. **Rollback.** Previous Render deploy retained; redeploy it to
    roll back code. DB: backup immediately before every migration;
    migrations are forward-only unless a downgrade is tested on a
    copy. Vercel: promote the previous deployment. Communicate
    via the support channel. Named rollback decision owner: ____.

---

## Environment variables — complete inventory

Every variable the code reads (enforced by
`backend/tests/test_deploy_config.py`: a new env var in code fails
the test until it appears here and in `.env.example`).
Secret = never commit, never paste into chat/tickets; set only in
the Render/Vercel dashboard or a secret manager.

### Required in production

| Variable | Where | Secret | Value / how to set |
|---|---|---|---|
| `FLASK_ENV` | Render | no | `production` (blueprint). `APP_ENV=production` is an accepted alternative flag; set one, not both. |
| `SECRET_KEY` | Render | **yes** | Blueprint `generateValue`. Manual: `python -c "import secrets; print(secrets.token_urlsafe(48))"` |
| `JWT_SECRET_KEY` | Render | **yes** | Blueprint `generateValue`, different from `SECRET_KEY`. Rotating logs everyone out. |
| `DATABASE_URL` | Render | **yes** | Wired by blueprint `fromDatabase`. Never paste by hand; `postgres://` is normalised in code. |
| `CORS_ORIGINS` | Render | no | Exact Vercel origin(s), comma-separated, no trailing slash. Unset in prod = no cross-origin access (frontend will fail). |
| `FRONTEND_BASE_URL` | Render | no | Public frontend origin, for password-reset links. |
| `LASAK_PUBLIC_BASE_URL` | Render | no | Public base for certificate verification URLs (frontend origin). |
| `DB_AUTO_CREATE` | Render | no | `false` (blueprint). Migrations are the release step. |
| `CODE_EXECUTION_ENABLED` | Render | no | `false` (blueprint). Only enable with a sandboxed executor. |
| `VITE_API_URL` | Vercel | no | `https://<render-service>.onrender.com/api` — build-time; changing it requires a Vercel redeploy. |

### Conditionally required (feature off / unsafe without)

| Variable | Where | Secret | Needed when |
|---|---|---|---|
| `GROQ_API_KEY` | Render | **yes** | AI tutor / StudyVerse / coach / Whisper. Hard spend cap first (step 6). |
| `ADMIN_EMAIL`, `ADMIN_PASSWORD` | Render shell, inline only | **yes** | Admin bootstrap (`seed_admin.py`, password ≥12 chars). Do not leave set as service env vars. |
| `SMTP_HOST`, `SMTP_USERNAME`, `SMTP_PASSWORD`, `SMTP_FROM` | Render | password **yes** | Password-reset email. Without SMTP the reset link is only logged — not viable for a cohort. |
| `S3_BUCKET` (+ `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`) | Render | keys **yes** | `STORAGE_BACKEND=s3` uploads. Also needs `boto3` added to requirements. |
| `REDIS_URL` | Render | **yes** (contains password) | Shared rate limiting / >1 instance. Also needs `redis` package in requirements. |
| `YOUTUBE_API_KEY` | Render | **yes** | Legacy YouTube study-video proxy only. |

### Optional tuning (safe defaults in code)

| Variable | Default | Notes |
|---|---|---|
| `APP_ENV` | unset | Alternative to `FLASK_ENV`. |
| `JWT_ACCESS_TOKEN_EXPIRES` | `86400` (1 day) | Seconds; remember-me login is 30 days regardless. |
| `AUTH_RATE_LIMIT_ENABLED` / `AUTH_RATE_LIMIT_PER_MINUTE` | `true` / `10` | Per IP. Behind Render's proxy, verify real client IPs in logs during smoke. |
| `AI_RATE_LIMIT_ENABLED` / `AI_RATE_LIMIT_PER_MINUTE` | `true` / `60` | Per user-or-IP. |
| `ANALYTICS_RATE_LIMIT_PER_MINUTE` | `60` | Pilot analytics ingestion. |
| `LASAK_TUTOR_DAILY_LIMIT` | `20` | Per student/day; admin setting overrides. Blueprint sets 20. |
| `LASAK_TUTOR_MODEL`, `CHAT_TUTOR_MODEL`, `TUTOR_VISION_MODEL` | built-in model names | Tutor model overrides. |
| `STUDYVERSE_TEXT_MODEL`, `STUDYVERSE_VISION_MODEL`, `STUDYVERSE_FALLBACK_MODEL`, `STUDYVERSE_FALLBACK_MODEL_2` | built-in | Legacy StudyVerse/quiz/coach models. |
| `GROQ_WHISPER_MODEL` | `whisper-large-v3-turbo` | Transcription model. |
| `TUTOR_IMAGE_URL_TEMPLATE` | built-in | Tutor image URL template. |
| `SMTP_PORT` | `587` | With SMTP vars above. |
| `LOG_LEVEL` | `INFO` | Structured JSON logs to stdout. |
| `MAX_CONTENT_LENGTH` | `33554432` (32 MB) | Max request body. |
| `STORAGE_BACKEND` | `local` | `local` or `s3`. Local on Render is ephemeral — see uploads note. |
| `LOCAL_STORAGE_DIR` | backend uploads dir | Only with persistent disk. |
| `S3_ENDPOINT_URL`, `S3_REGION`, `AWS_REGION` | unset | S3-compatible endpoint/region (`AWS_REGION` is fallback). |
| `SENTRY_DSN`, `SENTRY_ENVIRONMENT`, `SENTRY_RELEASE`, `SENTRY_TRACES_SAMPLE_RATE`, `GIT_SHA` | off / `pilot` in blueprint | Sentry only if DSN set **and** `sentry_sdk` installed (not a hard dependency). `GIT_SHA` is release fallback. |
| `CODEARENA_EXECUTOR_URL`, `PISTON_EXECUTOR_URL` | public Judge0/Piston | Only if code execution is ever enabled with a sandbox. |
| `VITE_LEGACY_NAV` | `false` (hidden) | Vercel build-time. Never enable for the pilot. |

### Dev / bootstrap only — never set in production

| Variable | Notes |
|---|---|
| `HOST`, `FLASK_DEBUG` | Local dev server only. Debug must never run in prod. |
| `LOCAL_EXECUTOR` | Local subprocess code runner; ignored in production, never set there. |
| `LASAK_DEMO_STUDENT_EMAIL` | `seed_lasak.py --demo` simulated progress, dev only. |
| `LASAK_DEMO_SEED`, `LASAK_DEMO_PASSWORD` | Demo cohort seed; script refuses production envs. |
| `ADMIN_USERNAME` | Optional admin bootstrap username (defaults to email local-part). |
| `BASE_URL`, `SMOKE_EMAIL`, `SMOKE_PASSWORD`, `SMOKE_CONFIRM_NON_PRODUCTION` | Staging smoke script only; confirmation flag is for staging/preview, never production. |

### Platform-supplied (do not set by hand)

| Variable | Notes |
|---|---|
| `PORT` | Render injects it; gunicorn binds `$PORT`. Local default 5000. |
| `PYTHON_VERSION` | Blueprint pins `3.12.0` for Render's Python runtime. |

**Count:** 10 required (9 Render + 1 Vercel), 11 conditionally
required, 31 optional, 12 dev/bootstrap-only, 2 platform-supplied.
(66 names total in this inventory, including alternatives.)

---

## Staging smoke script

`backend/scripts/staging_smoke.py` (stdlib only, no credentials in
code, passwords never printed):

```bash
# Local dry-run against a local backend (safe default):
BASE_URL=http://127.0.0.1:5000 python backend/scripts/staging_smoke.py

# Deployed staging (explicit non-production confirmation required
# for any non-localhost host):
BASE_URL=https://lasak-edu-backend.onrender.com \
SMOKE_CONFIRM_NON_PRODUCTION=1 \
SMOKE_EMAIL=smoke.staging@example.com SMOKE_PASSWORD='…' \
python backend/scripts/staging_smoke.py
```

Checks: `/api/health`, `/api/ready`, public colleges, register
(409 = already registered is OK) or login with the supplied
credentials, authenticated LASAK course map (4 phases/18 modules),
unauthenticated map is 401. It creates one smoke student account —
use a clearly-labelled smoke email and delete/disable it after.
Never run it against production with real cohort data.

## Costs (decision sheet, confirm before paying)

Render starter web ~$7/mo + Postgres basic-256mb ~$6/mo +
storage ~$0.30/GB-mo ≈ **$13–16/mo**; + Key Value ~$10/mo if
Redis is enabled. Vercel frontend within its plan limits for a
pilot (confirm). Groq is usage-based — the cap in step 6 is the
control, not an estimate. Free tiers (sleeping web, expiring
Postgres) are demo-only, not pilot-suitable.

## Still-open decisions this does not settle

Repo write access/reviewer, account ownership, AI budget cap
amount, pilot scope/cohort/trainer, videos, custom domain,
uploads storage choice, boss-pass/locks confirmation, and when
to share progress with the wider team. Trainer verification of
draft content remains the launch gate.
