# LASAK EDU (built on the PadiMate codebase)

Gamified learning platform being developed locally from the existing
PadiMate repo (Flask + SQLAlchemy backend, React/Vite frontend).
LASAK EDU – Digital Marketing with AI Agents is the target product:
18 modules, student/staff/admin roles, marketing simulations, AI
tutor / workflow builder, and a capstone. Most LASAK domain features
are not built yet; this README covers running what exists today.

> **Status: local development only.** Nothing here is deployed or
> shared. Do not put real student data in a local/dev instance, and
> read `backend/SECURITY.md` before any deployment — several
> authorization gaps are still tracked there.

## Provisional LASAK defaults (unconfirmed, subject to change)

- Reuse the existing Flask/React stack rather than rewriting.
- Existing aptitude/coding content stays available while LASAK
  marketing modules are authored/seeded.
- Roles: `student` (registration can never self-assign another role),
  LASAK `staff`, platform `admin`/`superadmin`, plus college-scoped
  `college_admin`/`faculty`. Staff/admin accounts live in the admin
  table and are created by admins/seed scripts only.
- Local dev defaults: SQLite database, Vite on port 5173, API on
  port 5000, CORS limited to localhost origins.

## Prerequisites

- Python 3.12 (backend is developed/tested on 3.12)
- Node.js + npm (frontend; see `frontend/package.json`)

## Backend setup

```bash
cd backend
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt   # runtime deps + pytest
```

Create `backend/.env` from the backend section of the root
`.env.example` and set at least `SECRET_KEY` and `JWT_SECRET_KEY`.
`GROQ_API_KEY` is only needed when AI features are actually used
(the chat tutor client is created lazily); without it the rest of
the API still runs.

Secrets come from the environment only — there are no hardcoded
fallback secrets. With `FLASK_ENV=production` (or
`APP_ENV=production`) the app refuses to start if `SECRET_KEY` /
`JWT_SECRET_KEY` are missing. In development an ephemeral random
secret is generated per process if unset (with a warning), so
tokens/sessions won't survive restarts until you set real values.

Run the API (dev server, localhost by default):

```bash
cd backend
python app.py            # http://127.0.0.1:5000, health: /api/health
# FLASK_DEBUG=1 python app.py   # opt-in debugger, dev only
```

The database defaults to SQLite at
`backend/instance/cognitive_analyzer.db`; set `DATABASE_URL` for
Postgres (required for any real deployment).

### Database migrations + LASAK seed (Increments 2–3)

Schema is managed by Alembic (`backend/migrations/`). Fresh database:

```bash
cd backend
alembic upgrade head      # 0001 legacy baseline + 0002 LASAK curriculum
                          # + 0003 activities/assignments/simulation
python seed_lasak.py      # idempotent: 4 phases, 18 modules, 63 topics,
                          # 378 lessons, 56 activities, 255 questions,
                          # 18 assignments, skills, badges, LASAK college
```

Existing pre-Alembic database (created by the old `create_all()` +
startup ALTERs): do **not** run the baseline; stamp it, then upgrade:

```bash
cd backend
alembic stamp 0001_baseline
alembic upgrade head
python seed_lasak.py
```

Back up the database before stamping/upgrading any database you care
about. In development/testing the app still auto-creates tables at
startup (`DB_AUTO_CREATE`, on outside production) so tests and quick
dev runs work without migrations; in production auto-create is off
and `alembic upgrade head` is an explicit deploy step, never run at
import. Optional simulated demo progress for an existing student
(dev only): `LASAK_DEMO_STUDENT_EMAIL=... python seed_lasak.py --demo`.

LASAK APIs (JWT identity only): `GET /api/lasak/course/map`,
`GET /api/lasak/student/dashboard`, `GET /api/lasak/student/progress`,
`GET /api/lasak/modules/<id>`, `GET /api/lasak/topics/<id>`,
`POST /api/lasak/topics/<id>/steps/<step>/complete`,
`GET /api/lasak/leaderboard` (opt-in via
`PATCH /api/lasak/student/settings`), admin curriculum CRUD under
`/api/lasak/admin/modules|topics`. Seeded lesson content is draft
pending trainer verification.

Increment 3 adds (same JWT rules): structured lessons + notes +
video progress (`PUT /topics/<id>/notes`,
`POST /topics/<id>/video-progress`), server-scored practice/challenge
activities (`GET /topics/<id>/activities`,
`POST /activities/<id>/attempts` — answers are never sent to the
client before submit), assignments + staff review
(`GET /assignments`, `POST /assignments/<id>/submissions`,
`GET /staff/dashboard|review-queue`,
`POST /submissions/<id>/review`, staff see only assigned students),
notifications, boss info (`GET /modules/<id>/boss`, passing score
configurable per module, default 70), and the Module 06 Google Ads
simulation (`GET /simulations/google-ads/scenario`,
`POST /simulations/google-ads/submit` — deterministic engine in
`backend/google_ads_sim.py`, clearly labelled simulated data;
₹20,000/30 days, purchase conversion, AOV ₹1,499 provisional).
Assignment uploads: pdf/png/jpg/jpeg/docx/txt/md, max 10 MB, stored
under `backend/uploads/` (git-ignored, never executed).

### Create an admin account

There is **no default admin**. Create/update one explicitly —
credentials come from the environment, are never printed, and the
command is idempotent (re-running updates the password):

```bash
cd backend
ADMIN_EMAIL=you@example.com ADMIN_PASSWORD='a-long-passphrase-12+' \
    python seed_admin.py
# or from the repo root:  python -m backend.seed_admin
```

It refuses to run if `ADMIN_EMAIL`/`ADMIN_PASSWORD` are unset or the
password is under 12 characters. Optional: `ADMIN_USERNAME`
(defaults to the email local-part).

> If an old database contains the legacy default admin account from
> before this change, rotate it immediately with the command above
> (same email) or delete it — see `backend/SECURITY.md`.

## Frontend setup

```bash
cd frontend
npm install
npm run dev              # Vite dev server, http://localhost:5173
```

Optionally set `VITE_API_URL` in `frontend/.env` (default
`http://127.0.0.1:5000/api`). See the frontend section of
`.env.example`.

## Tests

Backend security baseline (pytest; uses a temp SQLite DB and
test-only secrets, never the dev database):

```bash
cd backend
python -m pytest tests/ -q
```

## Security notes (summary — see backend/SECURITY.md)

- All `/api/admin/*` endpoints require a platform-admin JWT
  (401 unauthenticated, 403 non-admin; college-scoped
  `faculty`/`college_admin` tokens do not count).
- `GET /api/report/<student_id>` requires the owning student's JWT
  or an admin JWT. **Clients must send the `Authorization: Bearer`
  header** — a plain download link no longer works; fetch the PDF
  as a blob with the token instead.
- Student routes with `<student_id>` in the path require a JWT whose
  subject matches that id (admins exempt).
- CORS is an allowlist (`CORS_ORIGINS`); localhost defaults in dev
  only, no cross-origin access in production unless configured.
- Login/register/admin-login are rate-limited in memory
  (default 10/min/IP, `AUTH_RATE_LIMIT_PER_MINUTE`). Per-process
  only — multi-instance deployments need a shared store.
- Remaining known gaps (body/query identity fallbacks in quiz /
  studyverse / codearena / communication-coach, chat/session
  ownership, tutor-image serving, …)
  are listed in `backend/SECURITY.md`. Fix them before real
  student data or any public deployment.

## Deployment (Option A, prepared — not deployed)

Render (Flask backend + Postgres, `render.yaml`) + Vercel
(frontend only, `VITE_API_URL` pointing at Render). Landing
sequence, complete env-var inventory, staging smoke script and
rollback: [`docs/DEPLOY_OPTION_A.md`](docs/DEPLOY_OPTION_A.md).
Deploys are manual until the pilot is stable; a push never
deploys by accident.
