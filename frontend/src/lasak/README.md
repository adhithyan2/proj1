# LASAK EDU frontend (Increment 2: live API wiring)

- **Tailwind v3 build-time** (`tailwindcss@3.4.17`, PostCSS + Autoprefixer), never the CDN.
- **Prefix `tw-`** on every utility (`tw-flex`, `lg:tw-grid`): Bootstrap 5 still serves
  legacy routes and defines colliding classes (`.container`, `.text-*`, spacing), so the
  prefix makes collisions impossible during coexistence. Preflight is disabled for the
  same reason; LASAK resets are scoped to `.lasak-root` in `lasak.css`.
- **Fonts:** Red Hat Text / Instrument Sans / Source Code Pro via Google Fonts link in
  `index.html`, with system-ui fallbacks in `tailwind.config.js` (works offline, degraded).
- **Data:** pages call `services/lasakApi.js` only; no component imports fixtures.
  With an auth token (`localStorage`/`sessionStorage` key `token`) the service calls the
  real backend (`VITE_API_URL` or `http://127.0.0.1:5000/api`, 6s timeout, Bearer JWT):
  `GET /lasak/student/dashboard`, `GET /lasak/course/map`, `GET /lasak/modules/:id`
  (profile is derived from dashboard + map), and
  `POST /lasak/topics/:id/steps/:step/complete` for step completion.
  On no-token / 401 / network / timeout / non-2xx / empty phases it falls back to
  `data/demoData.js` fixtures with `simulated: true` and a `fallbackReason` string;
  pages show the "Simulated demo data" badge only then, otherwise a "Live progress" chip.
  Step completion never falls back — XP is never awarded locally.
- **Module ids:** API ids are numeric, demo ids are `module-06` strings; `getModule`
  tries the API with the given id and falls back to a demo lookup that accepts both.
- **Boss modules:** state `boss` means unlocked/current (selectable); a locked boss
  module is state `locked` with `isBoss: true`.
- **Topic shell:** with live data each topic shows learn/watch/explore/practice/
  challenge/results step buttons in order; only the next incomplete step is clickable,
  completed steps are checked/disabled, locked topics explain why. With demo data it
  previews structure only (no fake completion).
- **Legacy nav:** hidden by default. `VITE_LEGACY_NAV=true` (in `frontend/.env.local`)
  restores legacy Navbar/Sidebar links. Legacy routes themselves still work directly.
- **Routes:** `/dashboard`, `/map`, `/profile`, `/learn/:moduleId`. All ProtectedRoute-guarded.
