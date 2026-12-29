const assert = require("assert");
const fs = require("fs");
const { createServer } = require("../server/server");
const { DB_FILE } = require("../server/db");

async function run() {
  if (fs.existsSync(DB_FILE)) fs.unlinkSync(DB_FILE);

  const server = createServer();
  await new Promise(resolve => server.listen(0, resolve));
  const port = server.address().port;
  const base = `http://localhost:${port}`;

  const req = async (path, { method = "GET", body, cookie } = {}) => {
    const res = await fetch(base + path, {
      method,
      headers: {
        "Content-Type": "application/json",
        ...(cookie ? { Cookie: cookie } : {})
      },
      body: body ? JSON.stringify(body) : undefined
    });
    const json = await res.json().catch(() => ({}));
    const setCookie = res.headers.get("set-cookie");
    return { status: res.status, json, cookie: setCookie ? setCookie.split(";")[0] : cookie };
  };

  try {
    // 1. Unauthenticated blocked
    const unauth = await req("/api/dashboard");
    assert.strictEqual(unauth.status, 401, "Unauthenticated /api/dashboard must be 401");

    // 2. Student login
    const stuLogin = await req("/api/auth/login", {
      method: "POST",
      body: { email: "student@lasakedu.in", password: "Student@123" }
    });
    assert.strictEqual(stuLogin.status, 200);
    assert.strictEqual(stuLogin.json.user.role, "STUDENT");
    const stuCookie = stuLogin.cookie;

    // 3. RBAC enforcement
    const stuAdmin = await req("/api/admin/overview", { cookie: stuCookie });
    assert.strictEqual(stuAdmin.status, 403, "Student must not access admin");
    const stuStaff = await req("/api/staff/queue", { cookie: stuCookie });
    assert.strictEqual(stuStaff.status, 403, "Student must not access staff");

    // 4. Locked module rejected
    const locked = await req("/api/modules/m02/complete", {
      method: "POST", body: { score: 90 }, cookie: stuCookie
    });
    assert.strictEqual(locked.status, 403, "Locked module must be 403");

    // 5. Complete m01 -> idempotent XP + unlocks m02
    const c1 = await req("/api/modules/m01/complete", {
      method: "POST", body: { score: 85 }, cookie: stuCookie
    });
    assert.strictEqual(c1.status, 200);
    assert.strictEqual(c1.json.passed, true);
    assert.strictEqual(c1.json.xpAwarded, 200);

    const c1Dup = await req("/api/modules/m01/complete", {
      method: "POST", body: { score: 95 }, cookie: stuCookie
    });
    assert.strictEqual(c1Dup.json.xpAwarded, 0, "Duplicate completion must not double-award XP");

    // m02 now unlocked
    const mods = await req("/api/modules", { cookie: stuCookie });
    const m02 = mods.json.modules.find(m => m.id === "m02");
    assert.strictEqual(m02.status, "AVAILABLE", "m02 must unlock after m01");

    // 6. SEO simulation (4 distinct categories; title + keywords = 1 category; 50 XP once)
    const seo = await req("/api/simulations/seo", {
      method: "POST", body: { selected: ["title", "keywords", "meta", "h1", "alt"] }, cookie: stuCookie
    });
    assert.strictEqual(seo.status, 200);
    assert.strictEqual(seo.json.dataSource, "SIMULATED EDUCATIONAL DATA");
    assert.strictEqual(seo.json.categoriesCorrect, 4);
    assert.strictEqual(seo.json.passed, true);
    assert.strictEqual(seo.json.xpAwarded, 50);

    const seoDup = await req("/api/simulations/seo", {
      method: "POST", body: { selected: ["title", "keywords", "meta", "h1", "alt"] }, cookie: stuCookie
    });
    assert.strictEqual(seoDup.json.xpAwarded, 0, "Repeated SEO completion must not double-award XP");

    // 7. Staff login & review
    const staffLogin = await req("/api/auth/login", {
      method: "POST", body: { email: "mentor@lasakedu.in", password: "Mentor@123" }
    });
    assert.strictEqual(staffLogin.status, 200);
    const rev = await req("/api/staff/review/sub_1", {
      method: "POST",
      body: { status: "APPROVED", marks: 88, feedback: "Great funnel breakdown!" },
      cookie: staffLogin.cookie
    });
    assert.strictEqual(rev.status, 200);
    assert.strictEqual(rev.json.submission.status, "APPROVED");

    // 8. Admin login & overview
    const adminLogin = await req("/api/auth/login", {
      method: "POST", body: { email: "admin@lasakedu.in", password: "Admin@123" }
    });
    assert.strictEqual(adminLogin.status, 200);
    const overview = await req("/api/admin/overview", { cookie: adminLogin.cookie });
    assert.strictEqual(overview.status, 200);
    assert.strictEqual(overview.json.modulesCount, 18);

    console.log("ALL INTEGRATION TESTS PASSED (Auth, RBAC, Progression, Idempotent XP, SEO Sim, Staff Review, Admin).");
  } finally {
    server.close();
    if (fs.existsSync(DB_FILE)) fs.unlinkSync(DB_FILE);
  }
}

run().catch(err => { console.error(err); process.exit(1); });
