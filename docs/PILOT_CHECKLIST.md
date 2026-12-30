# LASAK EDU — Student Pilot Checklist (Increment 8)

Gate for putting a first real student cohort on the platform. Nothing
here is deployed yet; every box needs an owner + date when checked.
See also `docs/PRODUCTION_CHECKLIST.md` (platform blockers) and
`docs/RUNBOOK.md`.

## 1. Cohort & accounts
- [ ] Cohort defined: size (start small, e.g. 10–30), college/batch,
      start/end dates, pilot owner + trainer named.
- [ ] Consent/privacy notice for students (data collected, AI tutor
      provider data-sharing, retention, who to contact).
- [ ] Account creation path decided (self-register vs staff-created),
      password-reset email flow tested end-to-end.
- [ ] Staff + trainer accounts created with real (non-demo) credentials;
      roles verified (`staff` reviews assignments, `trainer` owns
      content/video, platform `admin` only for operators).
- [ ] Demo cohort rehearsed in dev/staging (never production):
      ```bash
      cd backend && python seed_lasak.py
      LASAK_DEMO_SEED=1 python scripts/seed_demo_cohort.py --students 12
      # passwords are generated and printed ONCE (or set
      # LASAK_DEMO_PASSWORD); script refuses production envs and is
      # idempotent by demo-*@demo.lasak.local email prefix.
      ```
- [ ] Demo accounts confirmed absent from the pilot database
      (`email LIKE 'demo-%'` returns 0 rows).

## 2. Content readiness
- [ ] Content verification % recorded per module (admin content
      completeness report); pilot modules 100% trainer-verified or
      explicitly risk-accepted in writing. Draft content must not be
      presented as verified.
- [ ] Pilot scope frozen: which of the 18 modules are in the pilot;
      later modules locked/hidden rather than half-finished.
- [ ] Assignments for pilot modules have rubrics + a named reviewer
      and a review SLA (e.g. 72h).
- [ ] Simulations in pilot scope smoke-tested by trainer end-to-end.

## 3. Videos
- [ ] Trainer videos uploaded/linked for pilot topics, or "no video
      yet" state accepted per topic (count recorded: __/__ topics).
- [ ] Video playback + completion (`video_completed` analytics event)
      tested on a low-end Android phone on mobile data.
- [ ] Captions/transcripts or notes available for accessibility.

## 4. Hosting, database, migrations
- [ ] Managed Postgres provisioned; `DATABASE_URL` set; **SQLite is
      dev/demo only — no real student data on SQLite.**
- [ ] `alembic upgrade head` run as a release step (head
      `0010_unique_constraints`; Render `preDeployCommand` in
      Option A, see `docs/DEPLOY_OPTION_A.md`); `/api/ready` green.
- [ ] `FLASK_ENV=production`, `SECRET_KEY`/`JWT_SECRET_KEY` from a
      secret manager, `CORS_ORIGINS` = exact pilot origin(s),
      `DB_AUTO_CREATE` off, HTTPS + HSTS at the edge.
- [ ] Uploads on object storage (S3-compatible) or persistent disk
      with backup; ephemeral-disk loss accepted nowhere.
- [ ] Load sanity: pilot cohort size × concurrent logins/quiz submits
      tested on staging.

## 5. AI budget & quotas
- [ ] AI provider budget cap + spend alert set (hard cap, not just
      notification); per-student tutor quota configured and tested
      (quota-exhausted message is friendly, not an error page).
- [ ] `AI_RATE_LIMIT_PER_MINUTE` tuned; abuse test on chat/image/
      transcribe endpoints done.
- [ ] Fallback behaviour when AI provider is down/quota-exhausted
      verified (lessons/activities still fully usable).
- [ ] Estimated AI cost per student per module recorded: ____

## 6. Backups & restore (tested, not assumed)
- [ ] Automated daily DB backup + retention (≥7 daily, ≥4 weekly),
      stored off-host.
- [ ] Restore rehearsed into a scratch environment within the last
      30 days; row counts + a student login verified after restore.
- [ ] Commands (see `backend/scripts/backup_restore.py`):
      ```bash
      # SQLite (dev/demo):
      cd backend
      python scripts/backup_restore.py backup \
        --db instance/cognitive_analyzer.db --uploads uploads \
        --out-dir backups
      python scripts/backup_restore.py verify --archive backups/<file>
      python scripts/backup_restore.py restore --archive backups/<file> \
        --db /tmp/scratch.db --uploads /tmp/scratch-uploads \
        --i-understand-restore   # add --force only to overwrite
      # Postgres (pilot/prod; --dry-run prints the exact command):
      DATABASE_URL=postgresql://... python scripts/backup_restore.py \
        backup --postgres --out-dir backups
      DATABASE_URL=postgresql://... python scripts/backup_restore.py \
        restore --postgres --archive backups/<file>.dump \
        --i-understand-restore
      ```
- [ ] Uploads backup: bucket versioning/lifecycle (S3) or included
      in the tarball (local uploads, manifest sha256-verified).

## 7. Monitoring & error tracking
- [ ] Uptime check on `/api/health`, readiness on `/api/ready`,
      alert route tested (someone actually receives it).
- [ ] Sentry (optional): `sentry-sdk` installed in the image,
      `SENTRY_DSN` + `SENTRY_ENVIRONMENT=pilot` (+ `SENTRY_RELEASE`)
      set; a test error arrives scrubbed of PII. Off by default —
      no DSN, no tracking. See `lasak_analytics.init_error_tracking`.
- [ ] Log review routine: 5xx/429 spikes, auth failures; JSON logs
      shipped somewhere queryable.
- [ ] Analytics funnel checked weekly:
      `GET /api/lasak/admin/analytics/funnel?from=&to=` (admin only) —
      event counts, per-module funnel, active students 7/28d,
      lesson→activity→module conversion.

## 8. Support & operations
- [ ] Student support channel + hours published in-app/onboarding;
      escalation path to trainer and to platform operator.
- [ ] Known-issues list + workaround sheet for staff.
- [ ] Onboarding session/runbook for students (login, first module,
      where to get help) rehearsed with the demo cohort.
- [ ] Data export path for pilot results (who, what format, consent).

## 9. Success metrics (agree BEFORE launch)
- [ ] Activation: % of cohort completing first lesson within 7 days.
      Target: ____
- [ ] Engagement: weekly active students (funnel `activeStudents7d`).
      Target: ____
- [ ] Progression: lesson→activity and activity→module conversion;
      modules completed per student. Target: ____
- [ ] Assignment turnaround vs SLA; capstone submission rate (if in
      scope).
- [ ] Quality: support tickets per student, error rate, AI cost per
      active student. Ceilings: ____
- [ ] Review cadence + go/no-go decision date for widening the pilot.

## 10. Rollback
- [ ] Rollback trigger + decision owner named (e.g. data loss, auth
      broken >2h, AI spend runaway).
- [ ] Previous release artifact/image retained; DB backup taken
      immediately before pilot launch and before every migration.
- [ ] Rollback steps rehearsed on staging: redeploy previous version,
      restore DB only if schema/data incompatible (migrations are
      forward-only unless a downgrade is tested), communicate to
      cohort via support channel.
- [ ] Student data preserved through rollback (progress/XP exports
      taken before any restore that could drop rows).
