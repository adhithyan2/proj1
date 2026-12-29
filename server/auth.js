/**
 * LASAK EDU – Real Backend Session Authentication & RBAC Middleware
 * Uses HMAC-SHA256 signed cookies with HttpOnly + SameSite=Lax flags.
 */
const crypto = require("crypto");

const SESSION_SECRET = process.env.SESSION_SECRET || "lasak-edu-dev-secret-change-in-production";
const COOKIE_NAME = "lasak_session";

function signToken(payload) {
  const data = Buffer.from(JSON.stringify(payload)).toString("base64url");
  const sig = crypto.createHmac("sha256", SESSION_SECRET).update(data).digest("base64url");
  return `${data}.${sig}`;
}

function verifyToken(token) {
  if (!token || !token.includes(".")) return null;
  const [data, sig] = token.split(".");
  const expected = crypto.createHmac("sha256", SESSION_SECRET).update(data).digest("base64url");
  const sigBuf = Buffer.from(sig);
  const expBuf = Buffer.from(expected);
  if (sigBuf.length !== expBuf.length || !crypto.timingSafeEqual(sigBuf, expBuf)) return null;
  try {
    const payload = JSON.parse(Buffer.from(data, "base64url").toString("utf8"));
    if (payload.exp && Date.now() > payload.exp) return null;
    return payload;
  } catch {
    return null;
  }
}

function parseCookies(cookieHeader = "") {
  const out = {};
  for (const part of cookieHeader.split(";")) {
    const idx = part.indexOf("=");
    if (idx === -1) continue;
    const k = part.slice(0, idx).trim();
    const v = part.slice(idx + 1).trim();
    out[k] = decodeURIComponent(v);
  }
  return out;
}

function getSessionUser(req, db) {
  const cookies = parseCookies(req.headers.cookie || "");
  const payload = verifyToken(cookies[COOKIE_NAME]);
  if (!payload) return null;
  const user = db.users.find(u => u.id === payload.userId && u.isActive);
  if (!user) return null;
  return {
    id: user.id,
    email: user.email,
    fullName: user.fullName,
    role: user.role
  };
}

function setSessionCookie(res, user) {
  const token = signToken({
    userId: user.id,
    role: user.role,
    exp: Date.now() + 1000 * 60 * 60 * 24 // 24h
  });
  res.setHeader(
    "Set-Cookie",
    `${COOKIE_NAME}=${encodeURIComponent(token)}; HttpOnly; Path=/; SameSite=Lax; Max-Age=86400`
  );
}

function clearSessionCookie(res) {
  res.setHeader("Set-Cookie", `${COOKIE_NAME}=; HttpOnly; Path=/; SameSite=Lax; Max-Age=0`);
}

module.exports = {
  COOKIE_NAME,
  signToken,
  verifyToken,
  getSessionUser,
  setSessionCookie,
  clearSessionCookie
};
