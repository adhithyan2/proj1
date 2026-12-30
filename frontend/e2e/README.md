# LASAK E2E + visual QA (Playwright)

Critical-flow and screenshot specs. They run against a **local, seeded**
backend + the built frontend (`vite preview`). Never point them at a real
deployment — they register accounts.

## One-time setup

```bash
cd frontend
npm install
npx playwright install chromium   # normal machines
# Muse runtime cell: the Chromium download is policy-blocked; the config
# automatically uses /opt/hatch/bin/hatch-chromium-sandbox when present
# (override with PLAYWRIGHT_CHROMIUM_PATH).
```

## Seed + run backend (temp SQLite DB)

```bash
cd backend
python3 -m venv ~/.cache/lasak-venv   # or any venv outside /tmp (small tmpfs)
~/.cache/lasak-venv/bin/pip install -r requirements.txt

export DATABASE_URL=sqlite:///$HOME/.cache/lasak-e2e.db
export SECRET_KEY=local-dev-secret JWT_SECRET_KEY=local-dev-jwt-secret
rm -f ~/.cache/lasak-e2e.db
~/.cache/lasak-venv/bin/python seed_lasak.py        # DB_AUTO_CREATE on in dev
ADMIN_EMAIL=e2e.admin@example.com ADMIN_PASSWORD='E2eAdminPass12345' \
  ~/.cache/lasak-venv/bin/python seed_admin.py
~/.cache/lasak-venv/bin/python app.py               # http://127.0.0.1:5000
```

The student account (`e2e.student@example.com` / `E2eStudentPass123`) is
registered through the API/UI — the register spec creates its own account;
for the login specs, register that student once via the UI or API
(`POST /api/auth/register` with a seeded `college_id` + `department`).

## Run

```bash
cd frontend
npm run test:e2e          # builds + vite preview on :4173, desktop + mobile
npm run test:e2e:visual   # screenshots only -> ~/workspace/lasak-edu/visual-qa/
```

Env overrides: `E2E_BASE_URL` (skip the preview server), `E2E_API_URL`,
`E2E_STUDENT_EMAIL/PASSWORD`, `E2E_ADMIN_EMAIL/PASSWORD`, `VISUAL_QA_DIR`.
