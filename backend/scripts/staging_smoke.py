"""Staging smoke checks for a deployed LASAK EDU backend (Option A).

Stdlib only. No credentials in code; passwords are never printed.

Usage:
    # Local backend (safe default):
    BASE_URL=http://127.0.0.1:5000 python backend/scripts/staging_smoke.py

    # Deployed staging — explicit confirmation required for any
    # non-localhost host, so this can never be pointed at production
    # by accident:
    BASE_URL=https://lasak-edu-backend.onrender.com \
    SMOKE_CONFIRM_NON_PRODUCTION=1 \
    SMOKE_EMAIL=smoke.staging@example.com SMOKE_PASSWORD='...' \
    python backend/scripts/staging_smoke.py

Checks: /api/health, /api/ready, public colleges, register (409 =
already registered is fine) + login, authenticated LASAK course map
(4 phases / 18 modules), unauthenticated map rejected with 401.

Creates one smoke student account on the target. Use a clearly
labelled smoke email and delete/disable it afterwards. Never run
against production with real cohort data.
"""
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

LOCAL_HOSTS = {"127.0.0.1", "localhost", "::1"}


def _request(base, method, path, body=None, token=None, timeout=30):
    url = base.rstrip("/") + path
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            payload = resp.read().decode("utf-8", "replace")
            return resp.status, json.loads(payload) if payload else {}
    except urllib.error.HTTPError as exc:
        payload = exc.read().decode("utf-8", "replace")
        try:
            return exc.code, json.loads(payload) if payload else {}
        except json.JSONDecodeError:
            return exc.code, {"raw": payload[:200]}


def main(environ=None):
    env = os.environ if environ is None else environ
    base = (env.get("BASE_URL") or "http://127.0.0.1:5000").strip()
    host = urllib.parse.urlparse(base).hostname or ""
    if host not in LOCAL_HOSTS and env.get(
            "SMOKE_CONFIRM_NON_PRODUCTION") != "1":
        print(
            f"Refusing to smoke non-local host {host!r}: set "
            "SMOKE_CONFIRM_NON_PRODUCTION=1 only for staging/preview, "
            "never for production.", file=sys.stderr)
        return 2

    email = (env.get("SMOKE_EMAIL") or "smoke.local@example.com").strip()
    password = env.get("SMOKE_PASSWORD") or "smoke-password-change-me"
    failures = []

    def check(name, ok, detail=""):
        print(f"{'PASS' if ok else 'FAIL'}  {name}"
              + (f"  ({detail})" if detail else ""))
        if not ok:
            failures.append(name)

    status, body = _request(base, "GET", "/api/health")
    check("health", status == 200, f"status={status}")

    status, body = _request(base, "GET", "/api/ready")
    check("ready", status == 200 and body.get("status") in
          ("ready", "degraded"), f"status={status} body={body.get('status')}")

    status, body = _request(base, "GET", "/api/college/public-colleges")
    colleges = body.get("colleges") or []
    check("public colleges (seeded)", status == 200 and len(colleges) > 0,
          f"status={status} count={len(colleges)}")
    if not colleges:
        print("No colleges: seed has not run. Aborting auth checks.")
        return 1
    college = colleges[0]
    departments = college.get("departments") or ["CSE"]

    status, _ = _request(base, "POST", "/api/auth/register", {
        "first_name": "Smoke", "last_name": "Test", "email": email,
        "password": password, "college_id": college["id"],
        "department": departments[0],
    })
    check("register (201 new / 409 existing)", status in (201, 409),
          f"status={status}")

    status, body = _request(base, "POST", "/api/auth/login", {
        "email": email, "password": password})
    token = body.get("token")
    check("login returns token", status == 200 and bool(token),
          f"status={status}")

    if token:
        status, body = _request(base, "GET", "/api/lasak/course/map",
                                token=token)
        phases = body.get("phases") or body.get("course", {}).get(
            "phases") or []
        modules = sum(len(p.get("modules") or []) for p in phases)
        check("course map 4 phases / 18 modules",
              status == 200 and len(phases) == 4 and modules == 18,
              f"status={status} phases={len(phases)} modules={modules}")

    status, _ = _request(base, "GET", "/api/lasak/course/map")
    check("unauthenticated map rejected", status == 401,
          f"status={status}")

    print("SMOKE PASS" if not failures else
          f"SMOKE FAIL: {', '.join(failures)}")
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
