// LASAK API service (Increment 2).
//
// Tries the real backend first when an auth token is present, and falls back
// to the local demo fixtures (simulated: true + fallbackReason) on
// no-token / 401 / network error / timeout / non-2xx / empty payloads, so
// the UI always renders and always labels which source it is showing.
// Step completion is the exception: it never falls back, because faking a
// completion (or XP) locally would be dishonest — errors propagate to the UI.
import { demoData } from '../data/demoData';
import {
  demoActivity, demoActivityAnswers, demoAssignments, demoScenario,
  demoStaff, demoStaffStudent,
} from '../data/increment3Demo';
import {
  demoAdmin, demoPrompts, demoTutor, demoWorkflowExamples, demoWorkflows,
} from '../data/increment4Demo';
import {
  SIMULATION_SLUGS, demoAdminContent, demoCapstone, demoCapstoneQueue,
  demoCertificates, demoLeaderboard, demoScenarios, demoSimulations,
} from '../data/increment5Demo';
import { demoContentCompleteness, demoReviewQueue } from '../data/increment6Demo';
import {
  demoTrainerAssignments, demoTrainerProgress, demoTrainerQueue,
} from '../data/increment8Demo';

const API_BASE = (import.meta.env?.VITE_API_URL || 'http://127.0.0.1:5000/api').replace(/\/+$/, '');
const TIMEOUT_MS = 6000;

export const STEP_KEYS = ['learn', 'watch', 'explore', 'practice', 'challenge', 'results'];

const clone = (v) => JSON.parse(JSON.stringify(v));
const asArray = (v) => (Array.isArray(v) ? v : []);
const asNumber = (v, fallback = 0) => (Number.isFinite(Number(v)) ? Number(v) : fallback);

function getToken() {
  try {
    return localStorage.getItem('token') || sessionStorage.getItem('token');
  } catch {
    return null;
  }
}

class LasakApiError extends Error {
  constructor(message, { status = null, reason = 'api-error' } = {}) {
    super(message);
    this.name = 'LasakApiError';
    this.status = status;
    this.reason = reason;
  }
}

async function fetchJson(path, { method = 'GET', body } = {}) {
  const token = getToken();
  if (!token) {
    throw new LasakApiError('No auth token available.', { reason: 'no-auth-token' });
  }
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), TIMEOUT_MS);
  let response;
  try {
    response = await fetch(`${API_BASE}${path}`, {
      method,
      signal: controller.signal,
      headers: {
        Authorization: `Bearer ${token}`,
        Accept: 'application/json',
        ...(body !== undefined ? { 'Content-Type': 'application/json' } : {}),
      },
      ...(body !== undefined ? { body: JSON.stringify(body) } : {}),
    });
  } catch (error) {
    if (error?.name === 'AbortError') {
      throw new LasakApiError('The LASAK API took too long to respond.', { reason: 'timeout' });
    }
    throw new LasakApiError('Could not reach the LASAK API.', { reason: 'network-error' });
  } finally {
    clearTimeout(timer);
  }

  const text = await response.text().catch(() => '');
  let payload = null;
  if (text) {
    try { payload = JSON.parse(text); } catch { payload = null; }
  }
  if (!response.ok) {
    const detail = Array.isArray(payload?.errors) && payload.errors.length
      ? `: ${payload.errors.slice(0, 5).join('; ')}` : '';
    const message = `${payload?.message || payload?.error || `LASAK API request failed (${response.status}).`}${detail}`;
    throw new LasakApiError(message, {
      status: response.status,
      reason: response.status === 401 || response.status === 403 ? 'unauthorized' : `http-${response.status}`,
    });
  }
  if (!payload || typeof payload !== 'object') {
    throw new LasakApiError('The LASAK API returned an empty response.', { reason: 'empty-response' });
  }
  return payload;
}

const fallbackReasonOf = (error) => error?.reason || 'api-error';

// --- Normalizers: keep page-facing shapes stable even if the API omits
// optional fields, so pages never crash on partial real data. -------------

function normalizeStudent(student) {
  if (!student || typeof student !== 'object') return null;
  return {
    ...student,
    id: student.id ?? null,
    name: student.name || 'Student',
    email: student.email ?? null,
    avatarUrl: student.avatarUrl ?? null,
    level: asNumber(student.level, 1),
    xp: asNumber(student.xp),
    xpToNextLevel: asNumber(student.xpToNextLevel),
    streakDays: asNumber(student.streakDays),
    role: student.role ?? 'student',
  };
}

function normalizeCourseProgress(progress) {
  const p = progress && typeof progress === 'object' ? progress : {};
  return {
    percent: Math.max(0, Math.min(100, asNumber(p.percent))),
    completedModules: asNumber(p.completedModules),
    totalModules: asNumber(p.totalModules),
    currentModuleId: p.currentModuleId ?? null,
  };
}

function normalizeSkills(skills) {
  return asArray(skills).map((s) => ({
    ...s,
    key: s.key ?? s.label,
    label: s.label ?? s.key ?? 'Skill',
    score: Math.max(0, Math.min(100, asNumber(s.score))),
    evidenceCount: s.evidenceCount == null && s.evidence_count == null
      ? null : asNumber(s.evidenceCount ?? s.evidence_count),
    weak: Boolean(s.weak ?? s.isWeak ?? s.is_weak),
    components: asArray(s.components).map((c, i) => (typeof c === 'string'
      ? { key: `component-${i}`, label: c, score: null, weight: null, evidenceCount: null }
      : {
        ...c,
        key: c.key ?? c.label ?? `component-${i}`,
        label: c.label ?? c.key ?? 'Component',
        score: c.score == null ? null : Math.max(0, Math.min(100, asNumber(c.score))),
        weight: c.weight == null ? null : asNumber(c.weight),
        evidenceCount: c.evidenceCount == null && c.evidence_count == null
          ? null : asNumber(c.evidenceCount ?? c.evidence_count),
      })),
    formula: typeof s.formula === 'string' ? s.formula : null,
    source: s.source ?? null,
  }));
}
const skillFormulaOf = (payload) => (typeof payload?.skillFormula === 'string' ? payload.skillFormula
  : typeof payload?.skill_formula === 'string' ? payload.skill_formula
    : typeof payload?.skillsFormula === 'string' ? payload.skillsFormula : null);

function formatWhen(when) {
  if (!when) return '';
  const date = new Date(when);
  // Only reformat values that look like real timestamps; pass labels such as
  // "Yesterday" through untouched.
  if (!Number.isNaN(date.getTime()) && /\d{4}-\d{2}-\d{2}/.test(String(when))) {
    return date.toLocaleDateString(undefined, { day: 'numeric', month: 'short', year: 'numeric' });
  }
  return String(when);
}

// Only same-app paths from the API are ever used as router links; anything
// else (absolute URLs, protocol-relative, javascript:) is dropped so a
// malformed payload cannot turn a card into an external/unsafe link.
export function safeInternalPath(path) {
  const value = typeof path === 'string' ? path.trim() : '';
  if (!value.startsWith('/') || value.startsWith('//') || value.includes('\\')) return null;
  return value;
}

function normalizeContinueLearning(raw) {
  if (!raw || typeof raw !== 'object') return null;
  const step = STEP_KEYS.includes(raw.step) ? raw.step
    : STEP_KEYS.includes(raw.currentStep) ? raw.currentStep : null;
  const moduleId = raw.moduleId ?? raw.module_id ?? raw.moduleNumber ?? raw.module_number ?? null;
  const topicId = raw.topicId ?? raw.topic_id ?? null;
  const fallbackPath = moduleId != null
    ? `/learn/${encodeURIComponent(moduleId)}${topicId != null || step
      ? `?${new URLSearchParams({
        ...(topicId != null ? { topicId: String(topicId) } : {}),
        ...(step ? { step } : {}),
      }).toString()}`
      : ''}`
    : null;
  return {
    moduleId,
    moduleCode: raw.moduleCode ?? (raw.moduleNumber != null ? String(raw.moduleNumber).padStart(2, '0') : null),
    moduleNumber: raw.moduleNumber ?? null,
    topicId,
    topicTitle: raw.topicTitle ?? null,
    title: raw.title || raw.topicTitle || raw.moduleTitle || 'Continue learning',
    subtitle: raw.subtitle || raw.moduleTitle || '',
    state: raw.state ?? null,
    step,
    path: safeInternalPath(raw.path) || fallbackPath,
  };
}

function normalizeWeakSkillRecommendations(list) {
  return asArray(list).map((r, i) => {
    const raw = r && typeof r === 'object' ? r : {};
    const activityId = raw.activityId ?? raw.activity_id ?? null;
    return {
      id: raw.id ?? raw.skillCode ?? raw.skill_code ?? `recommendation-${i}`,
      skillCode: raw.skillCode ?? raw.skill_code ?? raw.key ?? null,
      label: raw.label || raw.skillLabel || raw.skillCode || 'Skill',
      activityId,
      activityTitle: raw.activityTitle || raw.title || 'Recommended practice',
      moduleNumber: raw.moduleNumber ?? raw.module_number ?? null,
      moduleTitle: raw.moduleTitle ?? null,
      reason: raw.reason || raw.tip || '',
      path: safeInternalPath(raw.path)
        || (activityId != null ? `/practice/${encodeURIComponent(activityId)}` : '/map'),
    };
  });
}

function normalizeStreakCalendar(list) {
  return asArray(list)
    .filter((d) => d && typeof d === 'object' && d.date)
    .map((d) => ({
      date: String(d.date),
      active: Boolean(d.active ?? d.xp > 0),
      xp: asNumber(d.xp),
    }))
    .sort((a, b) => a.date.localeCompare(b.date))
    .slice(-35);
}

function normalizeAchievementHistory(list) {
  return asArray(list).map((a, i) => {
    const raw = a && typeof a === 'object' ? a : {};
    return {
      id: raw.id ?? `achievement-${i}`,
      type: raw.type || 'achievement',
      title: raw.title || raw.label || 'Achievement',
      detail: raw.detail || raw.description || '',
      at: raw.at ?? raw.createdAt ?? raw.date ?? null,
      when: formatWhen(raw.at ?? raw.createdAt ?? raw.date),
      xp: asNumber(raw.xp),
    };
  });
}

// Demo-only extras for the Increment 7 dashboard widgets. Only ever returned
// with simulated: true, so the existing demo badge labels them.
function demoDashboardExtras() {
  const today = new Date();
  const streakCalendar = Array.from({ length: 28 }, (_, i) => {
    const date = new Date(today);
    date.setDate(today.getDate() - (27 - i));
    const active = ![3, 10, 17].includes(i);
    return {
      date: date.toISOString().slice(0, 10),
      active,
      xp: active ? 40 + ((i * 37) % 160) : 0,
    };
  });
  return {
    weakSkillRecommendations: [
      {
        id: 'demo-rec-analytics', skillCode: 'analytics', label: 'Analytics',
        activityId: null, activityTitle: 'Measurement foundations practice',
        moduleNumber: 9, moduleTitle: 'Web Analytics and GA4',
        reason: 'Demo recommendation: analytics is your weakest scored skill.',
        path: '/map',
      },
      {
        id: 'demo-rec-ads', skillCode: 'google_ads', label: 'Google Ads',
        activityId: null, activityTitle: 'Keywords and match types practice',
        moduleNumber: 6, moduleTitle: 'Google Ads & Paid Search',
        reason: 'Demo recommendation: keep building search intent skills.',
        path: '/learn/module-06?topicId=m06-t2&step=practice',
      },
    ],
    streakCalendar,
    achievementHistory: [
      { id: 'demo-ach-1', type: 'streak', title: '6-day learning streak', detail: 'Demo achievement history.', at: null, when: 'Today', xp: 50 },
      { id: 'demo-ach-2', type: 'badge', title: 'Content Creator badge earned', detail: 'Demo achievement history.', at: null, when: '2 days ago', xp: 100 },
      { id: 'demo-ach-3', type: 'module', title: 'Social Media Marketing completed', detail: 'Demo achievement history.', at: null, when: 'Yesterday', xp: 180 },
    ],
  };
}

function normalizeDashboard(payload) {
  const student = normalizeStudent(payload.student);
  if (!student) {
    throw new LasakApiError('The LASAK API returned no student.', { reason: 'empty-response' });
  }
  return {
    simulated: false,
    source: payload.source || 'api',
    student,
    courseProgress: normalizeCourseProgress(payload.courseProgress),
    skills: normalizeSkills(payload.skills),
    skillFormula: skillFormulaOf(payload),
    continueLearning: normalizeContinueLearning(payload.continueLearning),
    // Increment 7 fields are optional in the payload: absent means empty
    // (honest empty states), never locally invented live data.
    weakSkillRecommendations: normalizeWeakSkillRecommendations(
      payload.weakSkillRecommendations ?? payload.weak_skill_recommendations,
    ),
    streakCalendar: normalizeStreakCalendar(payload.streakCalendar ?? payload.streak_calendar),
    achievementHistory: normalizeAchievementHistory(
      payload.achievementHistory ?? payload.achievement_history,
    ),
    recentActivity: asArray(payload.recentActivity).map((a, i) => ({
      id: a.id ?? `activity-${i}`,
      label: a.label || a.title || 'Activity',
      xp: asNumber(a.xp),
      when: formatWhen(a.when ?? a.createdAt ?? a.date),
    })),
    deadlines: asArray(payload.deadlines).map((d, i) => ({
      id: d.id ?? `deadline-${i}`,
      label: d.label || d.title || 'Deadline',
      dueLabel: d.dueLabel || formatWhen(d.dueDate ?? d.due_at ?? d.due) || '',
    })),
    weakSkills: normalizeSkills(payload.weakSkills).map((s, i) => ({
      ...s,
      tip: asArray(payload.weakSkills)[i]?.tip || '',
    })),
    badges: asArray(payload.badges).map((b, i) => ({
      id: b.id ?? `badge-${i}`,
      label: b.label || b.title || 'Badge',
      icon: b.icon || 'bi-award',
      earned: Boolean(b.earned),
    })),
    weeklyXp: asArray(payload.weeklyXp).map((d) => ({
      day: d.day ?? '',
      xp: asNumber(d.xp),
    })),
  };
}

// Derive completed steps from whichever shape the API uses for a topic:
// stepsCompleted / completedSteps arrays, step or lesson objects carrying a
// state, a progress object, a currentStep pointer, or a completed state.
function deriveStepsCompleted(topic) {
  const done = new Set();
  const add = (key) => { if (STEP_KEYS.includes(key)) done.add(key); };
  const fromList = (list) => asArray(list).forEach((entry) => {
    if (typeof entry === 'string') add(entry);
    else if (entry && typeof entry === 'object') {
      const key = entry.key || entry.step || entry.type || entry.slug || entry.name?.toLowerCase();
      const state = entry.state || entry.status;
      if (entry.completed === true || entry.isCompleted === true || state === 'completed' || state === 'done') add(key);
    }
  });
  fromList(topic.stepsCompleted);
  fromList(topic.completedSteps);
  fromList(topic.steps);
  fromList(topic.lessons);
  fromList(topic.progress?.stepsCompleted);
  fromList(topic.progress?.completedSteps);
  const currentStep = topic.currentStep || topic.progress?.currentStep;
  if (currentStep && STEP_KEYS.includes(currentStep) && topic.state !== 'locked') {
    STEP_KEYS.slice(0, STEP_KEYS.indexOf(currentStep)).forEach(add);
  }
  if (topic.state === 'completed') STEP_KEYS.forEach(add);
  return STEP_KEYS.filter((k) => done.has(k));
}

function normalizeTopic(topic) {
  const t = topic && typeof topic === 'object' ? topic : {};
  return {
    ...t,
    id: t.id,
    title: t.title || 'Topic',
    state: t.state || 'locked',
    estMinutes: asNumber(t.estMinutes),
    xpReward: asNumber(t.xpReward),
    objectives: asArray(t.objectives).filter((o) => typeof o === 'string'),
    lessons: asArray(t.lessons),
    stepsCompleted: deriveStepsCompleted(t),
  };
}

function normalizeModule(module) {
  const m = module && typeof module === 'object' ? module : {};
  return {
    ...m,
    id: m.id,
    code: m.code ?? '',
    title: m.title || 'Module',
    subtitle: m.subtitle || '',
    state: m.state || 'locked',
    stars: asNumber(m.stars),
    xpReward: asNumber(m.xpReward),
    isBoss: Boolean(m.isBoss) || m.state === 'boss',
    description: m.description || '',
    topics: asArray(m.topics).map(normalizeTopic),
  };
}

function normalizePhases(phases) {
  return asArray(phases).map((phase, i) => ({
    ...phase,
    id: phase.id ?? `phase-${i + 1}`,
    order: asNumber(phase.order, i + 1),
    title: phase.title || `Phase ${i + 1}`,
    modules: asArray(phase.modules).map(normalizeModule),
  }));
}

function requirePhases(phases) {
  const normalized = normalizePhases(phases);
  const moduleCount = normalized.reduce((sum, p) => sum + p.modules.length, 0);
  if (normalized.length === 0 || moduleCount === 0) {
    throw new LasakApiError('The LASAK API returned no course phases.', { reason: 'empty-phases' });
  }
  return normalized;
}

// --- Demo fallbacks (same shapes, simulated: true) -------------------------

function demoDashboard(fallbackReason) {
  const { student, courseProgress, skills, continueLearning, recentActivity, deadlines, weakSkills, badges, weeklyXp } = demoData;
  return clone({
    simulated: true, source: 'demo', fallbackReason,
    student, courseProgress, skills, skillFormula: null,
    continueLearning: normalizeContinueLearning({
      ...continueLearning, step: 'learn',
      path: '/learn/module-06?topicId=m06-t1&step=learn',
    }),
    recentActivity, deadlines, weakSkills, badges, weeklyXp,
    ...demoDashboardExtras(),
  });
}

function demoMap(fallbackReason) {
  return clone({
    simulated: true, source: 'demo', fallbackReason,
    student: demoData.student, course: null, phases: demoData.phases,
  });
}

function demoProfile(fallbackReason) {
  const completedModules = demoData.phases.flatMap((p) => p.modules).filter((m) => m.state === 'completed');
  return clone({
    simulated: true, source: 'demo', fallbackReason,
    student: demoData.student, skills: demoData.skills, skillFormula: null,
    badges: demoData.badges, weeklyXp: demoData.weeklyXp,
    courseProgress: demoData.courseProgress, completedModules,
    ...demoDashboardExtras(),
  });
}

// Demo ids are 'module-06' strings; API ids are numeric. Accept both (and a
// bare code like '06' / 6) when looking a module up in the fixtures.
function findDemoModule(moduleId) {
  const raw = String(moduleId ?? '').trim();
  const codeMatch = raw.match(/^(?:module-)?(\d{1,2})$/i);
  const wantedCode = codeMatch ? codeMatch[1].padStart(2, '0') : null;
  for (const phase of demoData.phases) {
    const found = phase.modules.find(
      (m) => String(m.id) === raw || (wantedCode && m.code === wantedCode),
    );
    if (found) return { phase, module: found };
  }
  return null;
}

function demoModule(moduleId, fallbackReason) {
  const found = findDemoModule(moduleId);
  if (!found) throw new Error(`Module not found: ${moduleId}`);
  const { phase, module } = found;
  return clone({
    simulated: true, source: 'demo', fallbackReason,
    student: demoData.student,
    phase: { id: phase.id, title: phase.title },
    module: normalizeModule(module),
  });
}

// --- Public API --------------------------------------------------------------

// Increment 7 insights may ride on the dashboard payload or live at
// GET /lasak/student/insights. Merge whichever is present; if neither is,
// the widgets show honest empty states (never invented live data).
async function withInsights(dashboard, rawPayload) {
  const hasInsights = ['weakSkillRecommendations', 'streakCalendar', 'achievementHistory']
    .some((key) => Array.isArray(rawPayload?.[key]));
  const continueHasStep = Boolean(rawPayload?.continueLearning?.step || rawPayload?.continueLearning?.path);
  if (hasInsights && continueHasStep) return dashboard;
  try {
    const insights = await fetchJson('/lasak/student/insights');
    return {
      ...dashboard,
      continueLearning: normalizeContinueLearning(insights.continueLearning)
        || dashboard.continueLearning,
      weakSkillRecommendations: hasInsights
        ? dashboard.weakSkillRecommendations
        : normalizeWeakSkillRecommendations(insights.weakSkillRecommendations),
      streakCalendar: Array.isArray(rawPayload?.streakCalendar)
        ? dashboard.streakCalendar
        : normalizeStreakCalendar(insights.streakCalendar),
      achievementHistory: Array.isArray(rawPayload?.achievementHistory)
        ? dashboard.achievementHistory
        : normalizeAchievementHistory(insights.achievementHistory),
    };
  } catch {
    return dashboard;
  }
}

export async function getDashboard() {
  try {
    const payload = await fetchJson('/lasak/student/dashboard');
    return await withInsights(normalizeDashboard(payload), payload);
  } catch (error) {
    return demoDashboard(fallbackReasonOf(error));
  }
}

export async function getMap() {
  try {
    const payload = await fetchJson('/lasak/course/map');
    const student = normalizeStudent(payload.student);
    if (!student) throw new LasakApiError('The LASAK API returned no student.', { reason: 'empty-response' });
    return {
      simulated: false,
      source: payload.source || 'api',
      student,
      course: payload.course ?? null,
      phases: requirePhases(payload.phases),
    };
  } catch (error) {
    return demoMap(fallbackReasonOf(error));
  }
}

export async function getProfile() {
  try {
    // Dashboard + map together, so a profile is never a mix of real and
    // demo data: if either call fails, the whole profile falls back.
    const [dashboardPayload, mapPayload] = await Promise.all([
      fetchJson('/lasak/student/dashboard'),
      fetchJson('/lasak/course/map'),
    ]);
    const dashboard = await withInsights(normalizeDashboard(dashboardPayload), dashboardPayload);
    const phases = requirePhases(mapPayload.phases);
    return {
      simulated: false,
      source: dashboard.source,
      student: dashboard.student,
      skills: dashboard.skills,
      skillFormula: dashboard.skillFormula ?? null,
      badges: dashboard.badges,
      weeklyXp: dashboard.weeklyXp,
      courseProgress: dashboard.courseProgress,
      weakSkillRecommendations: dashboard.weakSkillRecommendations,
      streakCalendar: dashboard.streakCalendar,
      achievementHistory: dashboard.achievementHistory,
      completedModules: phases.flatMap((p) => p.modules).filter((m) => m.state === 'completed'),
    };
  } catch (error) {
    return demoProfile(fallbackReasonOf(error));
  }
}

export async function getModule(moduleId) {
  try {
    const payload = await fetchJson(`/lasak/modules/${encodeURIComponent(moduleId)}`);
    if (!payload.module || typeof payload.module !== 'object') {
      throw new LasakApiError('The LASAK API returned no module.', { reason: 'empty-response' });
    }
    const student = normalizeStudent(payload.student);
    if (!student) throw new LasakApiError('The LASAK API returned no student.', { reason: 'empty-response' });
    return {
      simulated: false,
      source: payload.source || 'api',
      student,
      phase: {
        id: payload.phase?.id ?? null,
        title: payload.phase?.title || '',
      },
      module: normalizeModule(payload.module),
    };
  } catch (error) {
    return demoModule(moduleId, fallbackReasonOf(error));
  }
}

// Completes one learning step for a topic. Real API only — no demo fallback,
// so XP is never awarded locally. Errors (including no-token) propagate.
export async function completeTopicStep(topicId, step) {
  if (!STEP_KEYS.includes(step)) {
    throw new Error(`Unknown learning step: ${step}`);
  }
  const payload = await fetchJson(
    `/lasak/topics/${encodeURIComponent(topicId)}/steps/${encodeURIComponent(step)}/complete`,
    { method: 'POST', body: {} },
  );
  return {
    ...payload,
    topicId: payload.topicId ?? topicId,
    step: payload.step ?? step,
    stepsCompleted: asArray(payload.stepsCompleted).filter((k) => STEP_KEYS.includes(k)),
    topicState: payload.topicState ?? null,
    xpAwarded: asNumber(payload.xpAwarded),
    xpTotal: payload.xpTotal == null ? null : asNumber(payload.xpTotal),
    moduleState: payload.moduleState ?? null,
    unlockedTopicId: payload.unlockedTopicId ?? null,
    unlockedModuleId: payload.unlockedModuleId ?? null,
    alreadyCompleted: Boolean(payload.alreadyCompleted),
  };
}

// --- Increment 3 -------------------------------------------------------------
// Same honesty rules as Increment 2: reads may fall back to labelled demo
// fixtures; writes (notes, video progress, attempts, submissions, reviews,
// simulator draft/submit) are real-API only and errors propagate — success,
// XP and scores are never faked. The one exception is the labelled demo
// activity, scored locally with XP 0 and "not saved" messaging.

export const STAFF_ROLES = ['staff', 'faculty', 'college_admin', 'admin'];
export const isStaffRole = (role) => STAFF_ROLES.includes(String(role || '').toLowerCase());

export function getStoredUser() {
  try {
    const raw = localStorage.getItem('user') || sessionStorage.getItem('user');
    return raw ? JSON.parse(raw) : null;
  } catch {
    return null;
  }
}
export const getStoredRole = () => getStoredUser()?.role ?? null;

async function fetchForm(path, formData) {
  const token = getToken();
  if (!token) throw new LasakApiError('Sign in to submit — no auth token available.', { reason: 'no-auth-token' });
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 30000);
  let response;
  try {
    response = await fetch(`${API_BASE}${path}`, {
      method: 'POST',
      signal: controller.signal,
      headers: { Authorization: `Bearer ${token}`, Accept: 'application/json' },
      body: formData,
    });
  } catch (error) {
    if (error?.name === 'AbortError') throw new LasakApiError('The upload took too long.', { reason: 'timeout' });
    throw new LasakApiError('Could not reach the LASAK API.', { reason: 'network-error' });
  } finally {
    clearTimeout(timer);
  }
  const text = await response.text().catch(() => '');
  let payload = null;
  if (text) { try { payload = JSON.parse(text); } catch { payload = null; } }
  if (!response.ok) {
    throw new LasakApiError(payload?.message || payload?.error || `LASAK API request failed (${response.status}).`, {
      status: response.status,
      reason: response.status === 401 || response.status === 403 ? 'unauthorized' : `http-${response.status}`,
    });
  }
  return payload && typeof payload === 'object' ? payload : {};
}

const pickArray = (payload, keys) => {
  if (Array.isArray(payload)) return payload;
  for (const key of keys) if (Array.isArray(payload?.[key])) return payload[key];
  return [];
};
const str = (v) => (typeof v === 'string' ? v : v == null ? '' : String(v));

// Topic detail (lessons + notes). allowDemoFallback=false when the caller
// already knows it is showing real data, so real and demo never mix.
function demoTopicDetail(topic, fallbackReason) {
  const title = topic?.title || 'Demo topic';
  return clone({
    simulated: true, source: 'demo', fallbackReason,
    topic: {
      id: topic?.id ?? 'demo-topic', title, notes: '',
      lessons: [
        {
          id: 'demo-lesson-learn', kind: 'learn', title: `Core ideas: ${title}`,
          concept: `Simulated demo lesson for "${title}". Sign in with live data to see the real lesson content.`,
          keyPoints: ['Demo key point one', 'Demo key point two', 'Demo key point three'],
          example: 'Demo worked example (simulated).',
          bodyMd: '', resources: [], videoUrl: null, videoProgress: null,
        },
        {
          id: 'demo-lesson-watch', kind: 'watch', title: `Watch: ${title}`,
          concept: '', keyPoints: [], example: '', bodyMd: '',
          resources: [], videoUrl: null, videoProgress: null,
        },
        {
          id: 'demo-lesson-explore', kind: 'explore', title: `Explore: ${title}`,
          concept: '', keyPoints: [],
          example: 'Demo exploration prompt (simulated): apply this topic to a business you know.',
          bodyMd: '', resources: [], videoUrl: null, videoProgress: null,
        },
      ],
    },
  });
}

export async function getTopicDetail(topic, { allowDemoFallback = true } = {}) {
  const topicId = typeof topic === 'object' ? topic?.id : topic;
  try {
    const payload = await fetchJson(`/lasak/topics/${encodeURIComponent(topicId)}`);
    const t = payload.topic && typeof payload.topic === 'object' ? payload.topic : payload;
    if (!t || typeof t !== 'object' || t.id == null) {
      throw new LasakApiError('The LASAK API returned no topic.', { reason: 'empty-response' });
    }
    return {
      simulated: false, source: payload.source || 'api',
      topic: {
        ...t,
        lessons: asArray(t.lessons).map((l) => ({
          ...l,
          keyPoints: asArray(l.keyPoints),
          resources: asArray(l.resources),
        })),
        notes: str(t.notes),
      },
    };
  } catch (error) {
    if (!allowDemoFallback) throw error;
    return demoTopicDetail(typeof topic === 'object' ? topic : { id: topicId }, fallbackReasonOf(error));
  }
}

// Writes: real API only, errors propagate.
export async function saveTopicNotes(topicId, body) {
  const payload = await fetchJson(`/lasak/topics/${encodeURIComponent(topicId)}/notes`, {
    method: 'PUT', body: { body },
  });
  return { notes: str(payload.notes ?? payload.body ?? body) };
}

export async function saveVideoProgress(topicId, { lessonId, watchedSeconds, durationSeconds }) {
  return fetchJson(`/lasak/topics/${encodeURIComponent(topicId)}/video-progress`, {
    method: 'POST',
    body: { lessonId, watchedSeconds: asNumber(watchedSeconds), durationSeconds: asNumber(durationSeconds) },
  });
}

// Activities ------------------------------------------------------------------
function normalizeActivity(a) {
  const act = a && typeof a === 'object' ? a : {};
  return {
    ...act,
    id: act.id, kind: act.kind || 'practice',
    moduleId: act.moduleId ?? null, topicId: act.topicId ?? null,
    title: act.title || 'Activity', instructions: str(act.instructions),
    passingScore: asNumber(act.passingScore, 60), xpReward: asNumber(act.xpReward),
    attemptsUsed: asNumber(act.attemptsUsed),
    maxAttempts: act.maxAttempts == null ? null : asNumber(act.maxAttempts),
    bestScore: act.bestScore == null ? null : asNumber(act.bestScore),
    stars: act.stars == null ? null : asNumber(act.stars),
    passed: Boolean(act.passed),
    questions: asArray(act.questions).map((q) => ({
      ...q,
      type: q.type || 'mcq', prompt: str(q.prompt), points: asNumber(q.points, 1),
      options: asArray(q.options), left: asArray(q.left),
      right: asArray(q.right), items: asArray(q.items),
    })),
  };
}

export async function getTopicActivities(topicId, { allowDemoFallback = true } = {}) {
  try {
    const payload = await fetchJson(`/lasak/topics/${encodeURIComponent(topicId)}/activities`);
    return {
      simulated: false, source: payload.source || 'api',
      activities: pickArray(payload, ['activities', 'items']).map(normalizeActivity),
    };
  } catch (error) {
    if (!allowDemoFallback) throw error;
    return clone({
      simulated: true, source: 'demo', fallbackReason: fallbackReasonOf(error),
      activities: [{ ...demoActivity, topicId: topicId ?? demoActivity.topicId }],
    });
  }
}

// Contract guarantees activities-by-topic; a direct activity endpoint may or
// may not exist, so try the topic route first when topicId is known, then
// the direct route, then the labelled demo activity.
export async function getActivity(activityId, topicId = null) {
  const errors = [];
  if (topicId) {
    try {
      const payload = await fetchJson(`/lasak/topics/${encodeURIComponent(topicId)}/activities`);
      const found = pickArray(payload, ['activities', 'items'])
        .map(normalizeActivity)
        .find((a) => String(a.id) === String(activityId));
      if (found) return { simulated: false, source: payload.source || 'api', activity: found };
      errors.push(new LasakApiError('Activity not found for this topic.', { reason: 'not-found' }));
    } catch (error) { errors.push(error); }
  }
  try {
    const payload = await fetchJson(`/lasak/activities/${encodeURIComponent(activityId)}`);
    const raw = payload.activity && typeof payload.activity === 'object' ? payload.activity : payload;
    if (!raw || raw.id == null) throw new LasakApiError('The LASAK API returned no activity.', { reason: 'empty-response' });
    return { simulated: false, source: payload.source || 'api', activity: normalizeActivity(raw) };
  } catch (error) { errors.push(error); }
  return clone({
    simulated: true, source: 'demo',
    fallbackReason: fallbackReasonOf(errors[errors.length - 1]),
    activity: normalizeActivity(demoActivity),
  });
}

export async function submitActivityAttempt(activityId, answers) {
  const payload = await fetchJson(`/lasak/activities/${encodeURIComponent(activityId)}/attempts`, {
    method: 'POST', body: { answers },
  });
  const attempt = payload.attempt && typeof payload.attempt === 'object' ? payload.attempt : payload;
  return {
    simulated: false,
    attempt: {
      ...attempt,
      scorePercent: asNumber(attempt.scorePercent ?? attempt.score),
      passed: Boolean(attempt.passed),
      stars: asNumber(attempt.stars),
      xpAwarded: asNumber(attempt.xpAwarded),
      weakSkills: asArray(attempt.weakSkills),
      feedback: asArray(attempt.feedback),
      attemptsUsed: asNumber(attempt.attemptsUsed),
      bestScore: attempt.bestScore == null ? null : asNumber(attempt.bestScore),
    },
  };
}

// Local scoring for the labelled demo activity only (XP 0, not saved).
export function scoreDemoActivity(activity, answers) {
  let earned = 0;
  let total = 0;
  const feedback = activity.questions.map((q) => {
    const key = demoActivityAnswers[q.id];
    const points = asNumber(q.points, 1);
    total += points;
    const given = answers[q.id];
    let correct = false;
    if (key) {
      if (Array.isArray(key.answer)) {
        correct = Array.isArray(given) && given.length === key.answer.length
          && given.every((v, i) => String(v) === String(key.answer[i]));
      } else if (key.answer && typeof key.answer === 'object') {
        correct = given && typeof given === 'object'
          && Object.entries(key.answer).every(([k, v]) => String(given[k]) === String(v));
      } else {
        correct = String(given) === String(key.answer);
      }
    }
    const pointsEarned = correct ? points : 0;
    earned += pointsEarned;
    return {
      questionId: q.id, correct, pointsEarned, points,
      explanation: key?.explanation || '',
    };
  });
  const scorePercent = total > 0 ? Math.round((earned / total) * 100) : 0;
  const passed = scorePercent >= asNumber(activity.passingScore, 60);
  return {
    simulated: true, demo: true,
    attempt: {
      id: 'demo-attempt', scorePercent, passed,
      stars: scorePercent >= 90 ? 3 : scorePercent >= 75 ? 2 : passed ? 1 : 0,
      xpAwarded: 0, weakSkills: [], feedback,
      attemptsUsed: 1, bestScore: scorePercent,
    },
  };
}

// Assignments -----------------------------------------------------------------
function normalizeSubmission(s) {
  if (!s || typeof s !== 'object') return null;
  return {
    ...s, id: s.id, status: s.status || 'submitted',
    marks: s.marks == null ? null : asNumber(s.marks),
    feedback: s.feedback ?? null, text: str(s.text), url: s.url ?? null,
    fileName: s.fileName ?? s.filename ?? s.file_name ?? null,
    hasFile: Boolean(s.hasFile ?? s.has_file ?? s.fileName ?? s.filename ?? s.file_name ?? s.fileUrl ?? s.file_url ?? s.filePath ?? s.file_path),
    fileUrl: s.fileUrl ?? s.file_url ?? null,
    submittedAt: s.submittedAt ?? s.createdAt ?? null,
  };
}
function normalizeAssignment(a) {
  const item = a && typeof a === 'object' ? a : {};
  const submission = normalizeSubmission(item.submission || item.mySubmission || item.latestSubmission);
  return {
    ...item, id: item.id, title: item.title || 'Assignment',
    moduleId: item.moduleId ?? null, moduleCode: item.moduleCode ?? null,
    moduleTitle: item.moduleTitle ?? item.module?.title ?? null,
    instructions: str(item.instructions || item.description),
    dueDate: item.dueDate ?? item.dueAt ?? item.due_at ?? null,
    dueLabel: item.dueLabel || formatWhen(item.dueDate ?? item.dueAt ?? item.due_at) || '',
    status: item.status || submission?.status || 'not_submitted',
    maxMarks: item.maxMarks == null ? null : asNumber(item.maxMarks),
    xpReward: asNumber(item.xpReward),
    submission,
  };
}

export async function getAssignments() {
  try {
    const payload = await fetchJson('/lasak/assignments');
    return {
      simulated: false, source: payload.source || 'api',
      assignments: pickArray(payload, ['assignments', 'items']).map(normalizeAssignment),
    };
  } catch (error) {
    return clone({
      simulated: true, source: 'demo', fallbackReason: fallbackReasonOf(error),
      assignments: demoAssignments.map(normalizeAssignment),
    });
  }
}

export async function getAssignment(assignmentId, { allowDemoFallback = true } = {}) {
  try {
    const payload = await fetchJson(`/lasak/assignments/${encodeURIComponent(assignmentId)}`);
    const raw = payload.assignment && typeof payload.assignment === 'object' ? payload.assignment : payload;
    if (!raw || raw.id == null) throw new LasakApiError('The LASAK API returned no assignment.', { reason: 'empty-response' });
    return { simulated: false, source: payload.source || 'api', assignment: normalizeAssignment(raw) };
  } catch (error) {
    const demo = demoAssignments.find((a) => String(a.id) === String(assignmentId));
    if (!allowDemoFallback || !demo) throw error;
    return clone({
      simulated: true, source: 'demo', fallbackReason: fallbackReasonOf(error),
      assignment: normalizeAssignment(demo),
    });
  }
}

export const SUBMISSION_FILE_EXTENSIONS = ['pdf', 'png', 'jpg', 'jpeg', 'docx', 'txt', 'md'];
export const SUBMISSION_MAX_BYTES = 10 * 1024 * 1024;

// Real API only. JSON when no file, multipart when a file is attached.
export async function submitAssignment(assignmentId, { text = '', url = '', file = null } = {}) {
  let payload;
  if (file) {
    const form = new FormData();
    form.append('file', file);
    if (text) form.append('text', text);
    if (url) form.append('url', url);
    payload = await fetchForm(`/lasak/assignments/${encodeURIComponent(assignmentId)}/submissions`, form);
  } else {
    payload = await fetchJson(`/lasak/assignments/${encodeURIComponent(assignmentId)}/submissions`, {
      method: 'POST', body: { text, url },
    });
  }
  const raw = payload.submission && typeof payload.submission === 'object' ? payload.submission : payload;
  return { simulated: false, submission: normalizeSubmission(raw) };
}

export async function getMySubmissions() {
  const payload = await fetchJson('/lasak/submissions/mine');
  return {
    simulated: false,
    submissions: pickArray(payload, ['submissions', 'items']).map(normalizeSubmission),
  };
}

// Staff -----------------------------------------------------------------------
function normalizeKpis(payload) {
  const raw = payload.kpis || payload.stats || payload.summary || payload.counts;
  if (Array.isArray(raw)) {
    return raw.map((k, i) => ({ key: k.key ?? `kpi-${i}`, label: k.label || k.key || 'Metric', value: k.value ?? '—' }));
  }
  if (raw && typeof raw === 'object') {
    return Object.entries(raw).map(([key, value]) => ({
      key, label: key.replace(/([A-Z])/g, ' $1').replace(/^./, (c) => c.toUpperCase()),
      value: value && typeof value === 'object' ? (value.value ?? '—') : value,
    }));
  }
  const numeric = Object.entries(payload || {})
    .filter(([key, value]) => !['simulated', 'source'].includes(key)
      && (typeof value === 'number' || typeof value === 'string') && value !== '')
    .map(([key, value]) => ({
      key, label: key.replace(/([A-Z_])/g, ' $1').replace(/_/g, ' ').replace(/^./, (c) => c.toUpperCase()).trim(), value,
    }));
  if (numeric.length) return numeric;
  return [
    { key: 'students', label: 'Assigned students', value: asArray(payload.students).length },
    { key: 'pendingReviews', label: 'Pending reviews', value: asNumber(payload.pendingReviews ?? payload.reviewQueueCount) },
  ];
}
function normalizeStaffStudent(s) {
  const item = s && typeof s === 'object' ? s : {};
  return {
    ...item, id: item.id, name: item.name || 'Student', email: item.email ?? null,
    level: asNumber(item.level, 1), xp: asNumber(item.xp),
    progressPercent: Math.max(0, Math.min(100, asNumber(item.progressPercent ?? item.progress?.percent ?? item.courseProgress?.percent))),
    weakSkills: normalizeSkills(item.weakSkills),
    pendingSubmissions: asNumber(item.pendingSubmissions),
  };
}
function normalizeQueueItem(s) {
  const item = s && typeof s === 'object' ? s : {};
  return {
    ...normalizeSubmission(item),
    assignmentId: item.assignmentId ?? item.assignment?.id ?? null,
    assignmentTitle: item.assignmentTitle || item.assignment?.title || 'Assignment',
    studentId: item.studentId ?? item.student?.id ?? null,
    studentName: item.studentName || item.student?.name || 'Student',
    maxMarks: item.maxMarks == null ? null : asNumber(item.maxMarks),
  };
}

export async function getStaffDashboard() {
  try {
    const payload = await fetchJson('/lasak/staff/dashboard');
    return {
      simulated: false, source: payload.source || 'api',
      kpis: normalizeKpis(payload),
      students: pickArray(payload, ['students', 'assignedStudents']).map(normalizeStaffStudent),
      reviewQueue: pickArray(payload, ['reviewQueue', 'queue', 'pendingSubmissions']).map(normalizeQueueItem),
    };
  } catch (error) {
    return clone({
      simulated: true, source: 'demo', fallbackReason: fallbackReasonOf(error),
      kpis: demoStaff.kpis,
      students: demoStaff.students.map(normalizeStaffStudent),
      reviewQueue: demoStaff.reviewQueue.map(normalizeQueueItem),
    });
  }
}

export async function getReviewQueue({ allowDemoFallback = true } = {}) {
  try {
    const payload = await fetchJson('/lasak/staff/review-queue');
    return {
      simulated: false, source: payload.source || 'api',
      queue: pickArray(payload, ['queue', 'reviewQueue', 'submissions', 'items']).map(normalizeQueueItem),
    };
  } catch (error) {
    if (!allowDemoFallback) throw error;
    return clone({
      simulated: true, source: 'demo', fallbackReason: fallbackReasonOf(error),
      queue: demoStaff.reviewQueue.map(normalizeQueueItem),
    });
  }
}

export async function getStaffStudent(studentId, { allowDemoFallback = true } = {}) {
  try {
    const payload = await fetchJson(`/lasak/staff/students/${encodeURIComponent(studentId)}`);
    const student = normalizeStudent(payload.student || payload);
    if (!student || student.id == null) throw new LasakApiError('The LASAK API returned no student.', { reason: 'empty-response' });
    return {
      simulated: false, source: payload.source || 'api', student,
      courseProgress: normalizeCourseProgress(payload.courseProgress || payload.progress),
      weakSkills: normalizeSkills(payload.weakSkills),
      skills: normalizeSkills(payload.skills),
      submissions: pickArray(payload, ['submissions']).map((s) => ({
        ...normalizeSubmission(s),
        assignmentTitle: s.assignmentTitle || s.assignment?.title || 'Assignment',
      })),
    };
  } catch (error) {
    if (!allowDemoFallback) throw error;
    return clone({
      simulated: true, source: 'demo', fallbackReason: fallbackReasonOf(error),
      ...demoStaffStudent,
      student: normalizeStudent({ ...demoStaffStudent.student, id: studentId }),
      submissions: demoStaffStudent.submissions.map((s) => ({ ...normalizeSubmission(s), assignmentTitle: s.assignmentTitle })),
    });
  }
}

// Real API only — a review decision is never faked.
export async function reviewSubmission(submissionId, { decision, marks, feedback }) {
  const payload = await fetchJson(`/lasak/submissions/${encodeURIComponent(submissionId)}/review`, {
    method: 'POST',
    body: { decision, marks: marks === '' || marks == null ? null : asNumber(marks), feedback },
  });
  const raw = payload.submission && typeof payload.submission === 'object' ? payload.submission : payload;
  return { simulated: false, submission: normalizeSubmission(raw) };
}

// Notifications ---------------------------------------------------------------
export async function getNotifications() {
  try {
    const payload = await fetchJson('/lasak/notifications');
    const notifications = pickArray(payload, ['notifications', 'items']).map((n, i) => ({
      id: n.id ?? `notification-${i}`,
      title: n.title || n.label || 'Notification',
      message: str(n.message || n.body),
      read: Boolean(n.read ?? n.isRead),
      type: n.type || n.notificationType || n.notification_type || 'info',
      createdAt: n.createdAt ?? null,
      when: formatWhen(n.createdAt ?? n.when),
      url: n.url ?? n.link ?? null,
    }));
    return {
      simulated: false, source: payload.source || 'api', notifications,
      unreadCount: payload.unreadCount == null
        ? notifications.filter((n) => !n.read).length
        : asNumber(payload.unreadCount),
    };
  } catch (error) {
    // Demo-safe: an empty, labelled inbox instead of invented notifications.
    return { simulated: true, source: 'demo', fallbackReason: fallbackReasonOf(error), notifications: [], unreadCount: 0 };
  }
}

export async function markNotificationRead(notificationId) {
  return fetchJson(`/lasak/notifications/${encodeURIComponent(notificationId)}/read`, {
    method: 'POST', body: {},
  });
}

// Google Ads simulator ----------------------------------------------------------
// Scenario data is simulated by design (simulated: true from the API too).
// `source: 'demo'` means the offline fixture is shown because the API was
// unreachable; in that case draft/submit are blocked in the UI rather than
// producing fake scores.
const optionList = (list) => asArray(list).map((item, i) => (
  typeof item === 'string'
    ? { id: item, label: item, text: item }
    : { ...item, id: item.id ?? `option-${i}`, label: item.label || item.text || item.name || String(item.id ?? i), text: item.text || item.label || item.name || '' }
));

function normalizeScenario(raw) {
  const s = raw && typeof raw === 'object' ? raw : {};
  const budget = typeof s.budget === 'number' ? { monthlyBudget: s.budget } : (s.budget || {});
  return {
    simulated: true,
    locked: Boolean(s.locked),
    lockMessage: str(s.lockMessage || s.message),
    business: typeof s.business === 'string'
      ? { name: s.business, description: '' }
      : { name: s.business?.name || 'Simulated business', description: str(s.business?.description), location: s.business?.location ?? null },
    budget: {
      monthlyBudget: asNumber(budget.monthlyBudget ?? budget.recommended ?? budget.amount, 30000),
      min: budget.min == null ? null : asNumber(budget.min),
      max: budget.max == null ? null : asNumber(budget.max),
      recommended: budget.recommended == null ? null : asNumber(budget.recommended),
    },
    economics: s.economics && typeof s.economics === 'object' ? s.economics : {},
    objectives: optionList(s.objectives),
    biddingStrategies: optionList(s.biddingStrategies),
    keywordBank: asArray(s.keywordBank).map((k) => ({
      ...k, id: k.id, text: str(k.text || k.keyword),
      adGroup: k.adGroup || 'General',
      monthlySearches: asNumber(k.monthlySearches),
      competition: str(k.competition), estimatedCpc: asNumber(k.estimatedCpc),
      intent: str(k.intent),
    })),
    negativeSuggestions: optionList(s.negativeSuggestions).map((n) => n.text),
    rsaHeadlines: optionList(s.rsaHeadlines),
    rsaDescriptions: optionList(s.rsaDescriptions),
    sitelinks: optionList(s.sitelinks),
    callouts: optionList(s.callouts),
    landingPages: asArray(s.landingPages).map((lp) => ({
      ...lp, id: lp.id, name: lp.name || 'Landing page', description: str(lp.description),
      quality: asNumber(lp.quality), relevance: asNumber(lp.relevance),
      speed: asNumber(lp.speed), trust: asNumber(lp.trust),
    })),
    explanationQuestions: asArray(s.explanationQuestions).map((q) => ({
      ...q, id: q.id, prompt: str(q.prompt), options: optionList(q.options),
    })),
    rubric: Array.isArray(s.rubric)
      ? s.rubric.map((r, i) => ({ key: r.key ?? `rubric-${i}`, label: r.label || r.key || 'Criterion', weight: asNumber(r.weight ?? r.maxScore) }))
      : Object.entries(s.rubric || {}).map(([key, value]) => ({
        key, label: key, weight: asNumber(typeof value === 'object' ? (value.weight ?? value.maxScore) : value),
      })),
    guidedHints: asArray(s.guidedHints).map((h) => (typeof h === 'string' ? h : str(h.text || h.hint || h.label))),
  };
}

export async function getGoogleAdsScenario() {
  try {
    const payload = await fetchJson('/lasak/simulations/google-ads/scenario');
    const raw = payload.scenario && typeof payload.scenario === 'object' ? payload.scenario : payload;
    if (!asArray(raw.keywordBank).length) {
      throw new LasakApiError('The LASAK API returned no simulation scenario.', { reason: 'empty-response' });
    }
    return { simulated: true, source: 'api', scenario: normalizeScenario(raw) };
  } catch (error) {
    return {
      simulated: true, source: 'demo', fallbackReason: fallbackReasonOf(error),
      scenario: normalizeScenario(clone(demoScenario)),
    };
  }
}

// Draft/submit/attempt: real API only, errors propagate (no fake scoring).
export async function saveGoogleAdsDraft(config, mode) {
  const payload = await fetchJson('/lasak/simulations/google-ads/draft', {
    method: 'POST', body: { config, mode },
  });
  return { simulated: true, draft: payload.draft || payload };
}

function normalizeSimulationAttempt(raw) {
  const attempt = raw && typeof raw === 'object' ? raw : {};
  const metrics = attempt.metrics && typeof attempt.metrics === 'object' ? attempt.metrics : {};
  return {
    ...attempt,
    id: attempt.id, mode: attempt.mode || 'independent', status: attempt.status || 'completed',
    score: asNumber(attempt.score), mastery: attempt.mastery ?? null,
    criticalFailures: asArray(attempt.criticalFailures).map((f) => (typeof f === 'string' ? f : str(f.message || f.label || f.code))),
    breakdown: attempt.breakdown ?? [],
    metrics: {
      impressions: asNumber(metrics.impressions), clicks: asNumber(metrics.clicks),
      ctr: asNumber(metrics.ctr), avgCpc: asNumber(metrics.avgCpc),
      cost: asNumber(metrics.cost), conversions: asNumber(metrics.conversions),
      conversionRate: asNumber(metrics.conversionRate), cpa: asNumber(metrics.cpa),
      revenue: asNumber(metrics.revenue), roas: asNumber(metrics.roas),
    },
    daily: asArray(attempt.daily).map((d, i) => ({
      day: d.day ?? i + 1, impressions: asNumber(d.impressions),
      clicks: asNumber(d.clicks), cost: asNumber(d.cost),
      conversions: asNumber(d.conversions), revenue: asNumber(d.revenue),
    })),
    explanations: attempt.explanations ?? null,
    feedback: attempt.feedback ?? null,
    xpAwarded: asNumber(attempt.xpAwarded),
    simulated: true,
  };
}

export async function submitGoogleAdsSimulation(config, mode) {
  const payload = await fetchJson('/lasak/simulations/google-ads/submit', {
    method: 'POST', body: { config, mode },
  });
  const raw = payload.attempt && typeof payload.attempt === 'object' ? payload.attempt : payload;
  return { simulated: true, attempt: normalizeSimulationAttempt(raw) };
}

export async function getGoogleAdsAttempt(attemptId) {
  const payload = await fetchJson(`/lasak/simulations/google-ads/attempts/${encodeURIComponent(attemptId)}`);
  const raw = payload.attempt && typeof payload.attempt === 'object' ? payload.attempt : payload;
  if (!raw || raw.id == null) throw new LasakApiError('The LASAK API returned no simulation attempt.', { reason: 'empty-response' });
  return { simulated: true, source: 'api', attempt: normalizeSimulationAttempt(raw) };
}

export { normalizeSimulationAttempt };

// Boss --------------------------------------------------------------------------
export async function getModuleBoss(moduleId) {
  try {
    const payload = await fetchJson(`/lasak/modules/${encodeURIComponent(moduleId)}/boss`);
    const boss = payload.boss && typeof payload.boss === 'object' ? payload.boss : payload;
    return {
      simulated: false, source: payload.source || 'api',
      boss: {
        state: boss.state || 'draft', kind: boss.kind || null,
        passingScore: boss.passingScore == null ? null : asNumber(boss.passingScore),
        activityId: boss.activityId ?? null,
        simulationMode: boss.simulationMode ?? null,
        message: str(boss.message),
        moduleId,
      },
    };
  } catch (error) {
    const raw = String(moduleId ?? '');
    const codeMatch = raw.match(/^(?:module-)?(\d{1,2})$/i);
    const code = codeMatch ? codeMatch[1].padStart(2, '0') : null;
    const demoBoss = code === '06'
      ? { state: 'available', kind: 'simulation', passingScore: 70, activityId: null, simulationMode: 'boss', message: 'Demo preview: the Module 06 boss is the Google Ads simulator in boss mode. Sign in with live data for your real boss state.' }
      : code === '09' || code === '18'
        ? { state: 'locked', kind: 'activity', passingScore: 70, activityId: null, simulationMode: null, message: 'Demo preview: this boss unlocks after completing the earlier modules.' }
        : { state: 'draft', kind: null, passingScore: null, activityId: null, simulationMode: null, message: 'Demo preview: no boss challenge is published for this module yet.' };
    return clone({
      simulated: true, source: 'demo', fallbackReason: fallbackReasonOf(error),
      boss: { ...demoBoss, moduleId },
    });
  }
}

// --- Increment 4 -------------------------------------------------------------
// Tutor / workflows / prompts / admin. Same honesty rules: reads may fall back
// to labelled simulated demo data; mutations are real-API only and errors
// propagate (success is never faked). Admin reads only demo-fall-back when
// there is no auth token at all — a live 401/403 surfaces gracefully instead
// of being masked by demo data. Demo tutor replies are demo-lesson content,
// never presented as AI.

export const ADMIN_ROLES = ['admin', 'college_admin'];
export const isAdminRole = (role) => ADMIN_ROLES.includes(String(role || '').toLowerCase());

const enc = encodeURIComponent;
const idValue = (v) => (typeof v === 'string' && /^\d+$/.test(v) ? Number(v) : v);
const qs = (params) => {
  const entries = Object.entries(params || {}).filter(([, v]) => v !== '' && v != null && v !== false);
  return entries.length ? `?${entries.map(([k, v]) => `${enc(k)}=${enc(v)}`).join('&')}` : '';
};

// Tutor -----------------------------------------------------------------------
export const TUTOR_MODES = [
  { key: 'standard', label: 'Standard' },
  { key: 'simple', label: 'Simple' },
  { key: 'tamil', label: 'Tamil' },
];
export const TUTOR_SOURCE_LABELS = {
  ai: 'AI',
  demo_lesson: 'Demo lesson — not AI',
  unavailable: 'Unavailable',
  guardrail: 'Guardrail',
};

function normalizeQuota(quota) {
  if (!quota || typeof quota !== 'object') return null;
  const limit = quota.limit == null ? null : asNumber(quota.limit);
  const used = quota.used == null ? null : asNumber(quota.used);
  const remaining = quota.remaining == null
    ? (limit != null && used != null ? Math.max(0, limit - used) : null)
    : asNumber(quota.remaining);
  return { limit, used, remaining };
}
function normalizeTutorMessage(m, i = 0) {
  const msg = m && typeof m === 'object' ? m : {};
  // Images may arrive as imageUrl/image_url/image or an attachments list.
  // URLs are kept raw here; Tutor.jsx loads protected ones as authenticated
  // blobs (never a plain <img src> to a protected endpoint).
  const imageCandidates = [
    msg.imageUrl, msg.image_url,
    typeof msg.image === 'string' ? msg.image : msg.image?.url,
    ...asArray(msg.attachments).map((a) => (typeof a === 'string' ? a : a?.url || a?.imageUrl || a?.image_url)),
    ...asArray(msg.images).map((a) => (typeof a === 'string' ? a : a?.url || a?.imageUrl || a?.image_url)),
  ].filter((url) => typeof url === 'string' && url.trim());
  return {
    id: msg.id ?? `message-${i}`,
    role: msg.role || 'assistant',
    content: str(msg.content ?? msg.body ?? msg.text),
    source: msg.source ?? null,
    createdAt: msg.createdAt ?? msg.created_at ?? null,
    imageUrl: imageCandidates[0] || null,
    imageUrls: [...new Set(imageCandidates)],
    imageAlt: str(msg.imageAlt ?? msg.image_alt) || 'Image shared in this tutor message',
  };
}
function normalizeConversation(c, i = 0) {
  const conv = c && typeof c === 'object' ? c : {};
  return {
    id: conv.id ?? `conversation-${i}`,
    title: conv.title || 'Tutor conversation',
    moduleId: conv.moduleId ?? conv.module_id ?? null,
    topicId: conv.topicId ?? conv.topic_id ?? null,
    updatedAt: conv.updatedAt ?? conv.updated_at ?? conv.createdAt ?? conv.created_at ?? null,
    messages: asArray(conv.messages).map(normalizeTutorMessage),
  };
}

export async function getTutorStatus() {
  try {
    const payload = await fetchJson('/lasak/tutor/status');
    const raw = payload.status && typeof payload.status === 'object' ? payload.status : payload;
    return {
      simulated: false, source: payload.source || 'api',
      available: Boolean(raw.available ?? raw.aiAvailable ?? raw.ai_available ?? raw.configured ?? raw.enabled),
      aiConfigured: Boolean(raw.aiConfigured ?? raw.ai_configured ?? raw.configured ?? raw.available),
      message: str(raw.message),
      quota: normalizeQuota(raw.quota),
      suggestedPrompts: asArray(raw.suggestedPrompts ?? raw.suggested_prompts).filter((x) => typeof x === 'string'),
    };
  } catch (error) {
    return clone({
      simulated: true, source: 'demo', fallbackReason: fallbackReasonOf(error),
      ...demoTutor.status, quota: normalizeQuota(demoTutor.status.quota),
    });
  }
}

export async function listTutorConversations() {
  try {
    const payload = await fetchJson('/lasak/tutor/conversations');
    return {
      simulated: false, source: payload.source || 'api',
      conversations: pickArray(payload, ['conversations', 'items']).map(normalizeConversation),
    };
  } catch (error) {
    return clone({
      simulated: true, source: 'demo', fallbackReason: fallbackReasonOf(error),
      conversations: demoTutor.conversations.map(normalizeConversation),
    });
  }
}

// Real API only.
export async function createTutorConversation({ title, moduleId, topicId } = {}) {
  const payload = await fetchJson('/lasak/tutor/conversations', {
    method: 'POST',
    body: { title: title || undefined, module_id: idValue(moduleId) || undefined, topic_id: idValue(topicId) || undefined },
  });
  const raw = payload.conversation && typeof payload.conversation === 'object' ? payload.conversation : payload;
  return { simulated: false, conversation: normalizeConversation(raw) };
}

export async function getTutorConversation(conversationId) {
  try {
    const payload = await fetchJson(`/lasak/tutor/conversations/${enc(conversationId)}`);
    const raw = payload.conversation && typeof payload.conversation === 'object' ? payload.conversation : payload;
    if (!raw || raw.id == null) throw new LasakApiError('The LASAK API returned no conversation.', { reason: 'empty-response' });
    return { simulated: false, source: payload.source || 'api', conversation: normalizeConversation(raw) };
  } catch (error) {
    if (!String(conversationId).startsWith('demo-')) throw error;
    const base = demoTutor.conversations.find((c) => String(c.id) === String(conversationId))
      || demoTutor.conversations[0];
    return clone({
      simulated: true, source: 'demo', fallbackReason: fallbackReasonOf(error),
      conversation: { ...normalizeConversation(base), messages: demoTutor.messages.map(normalizeTutorMessage) },
    });
  }
}

// Real API only — a tutor reply is never faked as AI. Demo mode uses
// demoTutorReply() below, labelled demo_lesson / simulated.
export async function sendTutorMessage(conversationId, { message, moduleId, topicId, mode = 'standard', attemptId } = {}) {
  const payload = await fetchJson(`/lasak/tutor/conversations/${enc(conversationId)}/messages`, {
    method: 'POST',
    body: {
      message,
      module_id: idValue(moduleId) || undefined,
      topic_id: idValue(topicId) || undefined,
      mode,
      attempt_id: idValue(attemptId) || undefined,
    },
  });
  const rawMessage = payload.message && typeof payload.message === 'object' ? payload.message : payload;
  return {
    simulated: false,
    message: normalizeTutorMessage({ ...rawMessage, role: rawMessage.role || 'assistant', source: rawMessage.source ?? payload.source ?? null }),
    source: payload.source ?? rawMessage.source ?? null,
    quota: normalizeQuota(payload.quota),
    context: payload.context ?? null,
  };
}

// Local simulated reply for demo mode only. Always source demo_lesson.
export function demoTutorReply({ message = '', mode = 'standard', moduleTitle = '', topicTitle = '' } = {}) {
  const context = topicTitle || moduleTitle || 'this topic';
  let content;
  if (mode === 'tamil') {
    content = `Simulated demo lesson — not AI. இது ஒரு டெமோ பாடம் (AI அல்ல). "${context}" பற்றி: முதலில் வாடிக்கையாளரின் நோக்கத்தைப் புரிந்துகொள்ளுங்கள், பிறகு அதற்கேற்ப உங்கள் செய்தியை அமையுங்கள், இறுதியாக முடிவை அளவிடுங்கள். உங்கள் கேள்வி: "${message}" — நேரடி AI டியூட்டர் கிடைக்கும்போது இதற்கு விரிவான பதில் கிடைக்கும்.`;
  } else if (mode === 'simple') {
    content = `Simulated demo lesson — not AI. In simple words, for ${context}: 1) Know what the customer wants. 2) Say it clearly. 3) Check if it worked. You asked: "${message}". Sign in with live data for a real AI tutor answer.`;
  } else {
    content = `Simulated demo lesson — not AI. For ${context}, work in this order: understand the customer's intent, match your message and offer to that intent, then measure the result before spending more. You asked: "${message}". This is fixed demo-lesson content; sign in with live data for a real AI tutor answer.`;
  }
  return {
    simulated: true,
    message: { id: `demo-reply-${Date.now()}`, role: 'assistant', content, source: 'demo_lesson' },
    source: 'demo_lesson',
    quota: null,
    context: { moduleTitle, topicTitle },
  };
}

// Workflows -------------------------------------------------------------------
export const WORKFLOW_NODE_TYPES = [
  { key: 'trigger', label: 'Trigger', icon: 'bi-lightning' },
  { key: 'input', label: 'Input', icon: 'bi-box-arrow-in-down' },
  { key: 'ai', label: 'AI step', icon: 'bi-robot' },
  { key: 'conditional', label: 'Conditional', icon: 'bi-signpost-split' },
  { key: 'action', label: 'Action', icon: 'bi-play-circle' },
  { key: 'approval', label: 'Approval', icon: 'bi-person-check' },
  { key: 'output', label: 'Output', icon: 'bi-box-arrow-up' },
];

export function normalizeWorkflowGraph(graph) {
  const g = graph && typeof graph === 'object' ? graph : {};
  const nodes = asArray(g.nodes).map((n, i) => ({
    id: String(n.id ?? `node-${i + 1}`),
    type: WORKFLOW_NODE_TYPES.some((t) => t.key === n.type) ? n.type : 'action',
    label: str(n.label || n.title) || 'Step',
    config: n.config && typeof n.config === 'object' ? { ...n.config } : {},
    x: asNumber(n.x, 24 + (i % 4) * 240),
    y: asNumber(n.y, 24 + Math.floor(i / 4) * 130),
  }));
  const ids = new Set(nodes.map((n) => n.id));
  const edges = asArray(g.edges)
    .filter((e) => ids.has(String(e.source)) && ids.has(String(e.target)))
    .map((e, i) => ({ id: String(e.id ?? `edge-${i + 1}`), source: String(e.source), target: String(e.target) }));
  return { nodes, edges };
}
function normalizeWorkflow(w, i = 0) {
  const item = w && typeof w === 'object' ? w : {};
  const graph = normalizeWorkflowGraph(item.graph || { nodes: item.nodes, edges: item.edges });
  return {
    ...item,
    id: item.id ?? `workflow-${i}`,
    name: str(item.name || item.title) || 'Untitled workflow',
    title: str(item.title || item.name) || 'Untitled workflow',
    description: str(item.description),
    status: item.status || 'draft',
    isExample: Boolean(item.isExample ?? item.is_example),
    graph,
    updatedAt: item.updatedAt ?? item.updated_at ?? item.createdAt ?? item.created_at ?? null,
  };
}
function normalizeWorkflowRun(r, i = 0) {
  const run = r && typeof r === 'object' ? r : {};
  return {
    ...run,
    id: run.id ?? `run-${i}`,
    status: run.status || 'completed',
    log: asArray(run.log || run.steps).map((entry, j) => ({
      node_id: entry.node_id ?? entry.nodeId ?? `node-${j}`,
      label: str(entry.label) || 'Step',
      type: entry.type || 'action',
      status: entry.status || 'completed',
      output: typeof entry.output === 'string' ? entry.output : (entry.output == null ? '' : JSON.stringify(entry.output)),
    })),
    createdAt: run.createdAt ?? run.created_at ?? run.startedAt ?? null,
  };
}
const workflowBody = ({ name, title, description, graph }) => ({
  name: name || title, title: title || name, description: description || '', graph,
});

export async function listWorkflows() {
  try {
    const payload = await fetchJson('/lasak/workflows');
    return { simulated: false, source: payload.source || 'api', workflows: pickArray(payload, ['workflows', 'items']).map(normalizeWorkflow) };
  } catch (error) {
    return clone({ simulated: true, source: 'demo', fallbackReason: fallbackReasonOf(error), workflows: demoWorkflows.map(normalizeWorkflow) });
  }
}
export async function getWorkflowExamples() {
  try {
    const payload = await fetchJson('/lasak/workflows/examples');
    const examples = pickArray(payload, ['examples', 'workflows', 'items']).map(normalizeWorkflow);
    if (!examples.length) throw new LasakApiError('No workflow examples returned.', { reason: 'empty-response' });
    return { simulated: false, source: payload.source || 'api', examples };
  } catch (error) {
    return clone({ simulated: true, source: 'demo', fallbackReason: fallbackReasonOf(error), examples: demoWorkflowExamples.map(normalizeWorkflow) });
  }
}
export async function getWorkflow(workflowId) {
  try {
    const payload = await fetchJson(`/lasak/workflows/${enc(workflowId)}`);
    const raw = payload.workflow && typeof payload.workflow === 'object' ? payload.workflow : payload;
    if (!raw || raw.id == null) throw new LasakApiError('The LASAK API returned no workflow.', { reason: 'empty-response' });
    return { simulated: false, source: payload.source || 'api', workflow: normalizeWorkflow(raw) };
  } catch (error) {
    const demo = [...demoWorkflows, ...demoWorkflowExamples].find((w) => String(w.id) === String(workflowId));
    if (!demo) throw error;
    return clone({ simulated: true, source: 'demo', fallbackReason: fallbackReasonOf(error), workflow: normalizeWorkflow(demo) });
  }
}
// Mutations: real API only.
export async function createWorkflow(data) {
  const payload = await fetchJson('/lasak/workflows', { method: 'POST', body: workflowBody(data) });
  const raw = payload.workflow && typeof payload.workflow === 'object' ? payload.workflow : payload;
  return { simulated: false, workflow: normalizeWorkflow(raw) };
}
export async function updateWorkflow(workflowId, data) {
  const payload = await fetchJson(`/lasak/workflows/${enc(workflowId)}`, { method: 'PUT', body: workflowBody(data) });
  const raw = payload.workflow && typeof payload.workflow === 'object' ? payload.workflow : payload;
  return { simulated: false, workflow: normalizeWorkflow({ ...data, ...raw, id: raw.id ?? workflowId }) };
}
export async function deleteWorkflow(workflowId) {
  return fetchJson(`/lasak/workflows/${enc(workflowId)}`, { method: 'DELETE' });
}
export async function validateWorkflow(workflowId, graph) {
  const payload = await fetchJson(`/lasak/workflows/${enc(workflowId)}/validate`, {
    method: 'POST', body: graph ? { graph } : {},
  });
  return {
    simulated: false,
    valid: Boolean(payload.valid),
    errors: asArray(payload.errors).map((e) => (typeof e === 'string' ? e : str(e.message || e.label || JSON.stringify(e)))),
    warnings: asArray(payload.warnings).map((e) => (typeof e === 'string' ? e : str(e.message || e.label || JSON.stringify(e)))),
  };
}
export async function simulateWorkflow(workflowId, graph) {
  const payload = await fetchJson(`/lasak/workflows/${enc(workflowId)}/simulate`, {
    method: 'POST', body: graph ? { graph } : {},
  });
  const raw = payload.run && typeof payload.run === 'object' ? payload.run : payload;
  return { simulated: true, source: 'api', run: normalizeWorkflowRun(raw) };
}
export async function resumeWorkflowRun(runId, approved) {
  const payload = await fetchJson(`/lasak/workflow-runs/${enc(runId)}/resume`, {
    method: 'POST', body: { approved: Boolean(approved) },
  });
  const raw = payload.run && typeof payload.run === 'object' ? payload.run : payload;
  return { simulated: true, source: 'api', run: normalizeWorkflowRun(raw) };
}
export async function getWorkflowRuns(workflowId) {
  const payload = await fetchJson(`/lasak/workflows/${enc(workflowId)}/runs`);
  return { simulated: true, source: 'api', runs: pickArray(payload, ['runs', 'items']).map(normalizeWorkflowRun) };
}

// Local validation/simulation for labelled demo mode only (simulated-only;
// nothing external runs and nothing is saved).
export function validateWorkflowLocal(graph) {
  const { nodes, edges } = normalizeWorkflowGraph(graph);
  const errors = [];
  const warnings = [];
  if (!nodes.length) errors.push('Add at least one node.');
  if (nodes.length && !nodes.some((n) => n.type === 'trigger')) warnings.push('No trigger node — how does this workflow start?');
  if (nodes.length && !nodes.some((n) => n.type === 'output')) warnings.push('No output node — where does the result go?');
  const connected = new Set(edges.flatMap((e) => [e.source, e.target]));
  nodes.filter((n) => nodes.length > 1 && !connected.has(n.id))
    .forEach((n) => warnings.push(`"${n.label}" is not connected to any other node.`));
  nodes.filter((n) => n.config?.external && !nodes.some((a) => a.type === 'approval'))
    .forEach((n) => warnings.push(`"${n.label}" is marked external but there is no approval step before it.`));
  edges.forEach((e) => { if (e.source === e.target) errors.push('A node cannot connect to itself.'); });
  return { simulated: true, valid: errors.length === 0, errors, warnings };
}
export function simulateWorkflowLocal(graph, { approved = null, resumeFrom = null } = {}) {
  const { nodes, edges } = normalizeWorkflowGraph(graph);
  const indegree = new Map(nodes.map((n) => [n.id, 0]));
  edges.forEach((e) => indegree.set(e.target, (indegree.get(e.target) || 0) + 1));
  const queue = nodes.filter((n) => (indegree.get(n.id) || 0) === 0);
  const ordered = [];
  const seen = new Set();
  while (queue.length) {
    const current = queue.shift();
    if (seen.has(current.id)) continue;
    seen.add(current.id); ordered.push(current);
    edges.filter((e) => e.source === current.id).forEach((e) => {
      const next = nodes.find((n) => n.id === e.target);
      if (next && !seen.has(next.id)) queue.push(next);
    });
  }
  nodes.forEach((n) => { if (!seen.has(n.id)) ordered.push(n); });
  const log = [];
  let status = 'completed';
  for (const n of ordered) {
    if (approved === false && n.type === 'approval') {
      log.push({ node_id: n.id, label: n.label, type: n.type, status: 'rejected', output: 'Simulated: approval rejected, workflow stopped. Nothing external was run.' });
      status = 'rejected';
      break;
    }
    if (n.type === 'approval' && approved === null) {
      log.push({ node_id: n.id, label: n.label, type: n.type, status: 'waiting_approval', output: 'Simulated: waiting for human approval before continuing.' });
      status = 'waiting_approval';
      break;
    }
    log.push({
      node_id: n.id, label: n.label, type: n.type, status: 'completed',
      output: n.config?.external
        ? 'Simulated only — external action was NOT performed.'
        : `Simulated ${n.type} step completed.`,
    });
  }
  return { id: resumeFrom || `demo-run-${Date.now()}`, status, log };
}

// Prompt library --------------------------------------------------------------
export function extractPromptVariables(body) {
  const found = [];
  String(body || '').replace(/\{\{\s*([a-zA-Z0-9_]+)\s*\}\}/g, (_, name) => {
    if (!found.includes(name)) found.push(name);
    return _;
  });
  return found;
}
function normalizePrompt(p, i = 0) {
  const item = p && typeof p === 'object' ? p : {};
  const storedId = getStoredUser()?.id;
  const ownerId = item.ownerId ?? item.owner_id ?? item.userId ?? item.user_id ?? null;
  const isSeed = Boolean(item.is_seed ?? item.isSeed);
  const variables = asArray(item.variables).map((v) => (typeof v === 'string' ? v : str(v.name || v.key))).filter(Boolean);
  return {
    ...item,
    id: item.id ?? `prompt-${i}`,
    title: str(item.title) || 'Untitled prompt',
    body: str(item.body),
    category: str(item.category) || 'General',
    tags: asArray(item.tags).map((t) => String(t)),
    variables: variables.length ? variables : extractPromptVariables(item.body),
    shared: Boolean(item.shared),
    is_seed: isSeed,
    isSeed,
    isOwn: Boolean(item.isOwn ?? item.is_own ?? (ownerId != null && storedId != null && String(ownerId) === String(storedId))),
  };
}
export async function listPrompts({ q = '', category = '', shared = '' } = {}) {
  try {
    const payload = await fetchJson(`/lasak/prompts${qs({ q, category, shared })}`);
    const prompts = pickArray(payload, ['prompts', 'items']).map(normalizePrompt);
    return {
      simulated: false, source: payload.source || 'api', prompts,
      categories: asArray(payload.categories).map(String).length
        ? asArray(payload.categories).map(String)
        : [...new Set(prompts.map((p) => p.category))],
    };
  } catch (error) {
    const needle = q.trim().toLowerCase();
    const prompts = demoPrompts.map(normalizePrompt).filter((p) => (
      (!needle || `${p.title} ${p.body} ${p.tags.join(' ')}`.toLowerCase().includes(needle))
      && (!category || p.category === category)
      && (shared === '' || String(p.shared) === String(shared))
    ));
    return clone({
      simulated: true, source: 'demo', fallbackReason: fallbackReasonOf(error), prompts,
      categories: [...new Set(demoPrompts.map((p) => p.category))],
    });
  }
}
const promptBody = ({ title, body, category, tags, variables, shared }) => ({
  title, body, category: category || 'General',
  tags: asArray(tags), variables: asArray(variables).length ? asArray(variables) : extractPromptVariables(body),
  shared: Boolean(shared),
});
export async function createPrompt(data) {
  const payload = await fetchJson('/lasak/prompts', { method: 'POST', body: promptBody(data) });
  const raw = payload.prompt && typeof payload.prompt === 'object' ? payload.prompt : payload;
  return { simulated: false, prompt: normalizePrompt({ ...data, ...raw, isOwn: true }) };
}
export async function updatePrompt(promptId, data) {
  const payload = await fetchJson(`/lasak/prompts/${enc(promptId)}`, { method: 'PUT', body: promptBody(data) });
  const raw = payload.prompt && typeof payload.prompt === 'object' ? payload.prompt : payload;
  return { simulated: false, prompt: normalizePrompt({ ...data, ...raw, id: raw.id ?? promptId, isOwn: true }) };
}
export async function deletePrompt(promptId) {
  return fetchJson(`/lasak/prompts/${enc(promptId)}`, { method: 'DELETE' });
}

// Staff submission file download (blob, auth header) --------------------------
export async function downloadStaffSubmissionFile(submissionId) {
  const token = getToken();
  if (!token) throw new LasakApiError('Sign in as staff to download submission files.', { reason: 'no-auth-token' });
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 30000);
  let response;
  try {
    response = await fetch(`${API_BASE}/lasak/staff/submissions/${enc(submissionId)}/file`, {
      signal: controller.signal,
      headers: { Authorization: `Bearer ${token}` },
    });
  } catch (error) {
    if (error?.name === 'AbortError') throw new LasakApiError('The download took too long.', { reason: 'timeout' });
    throw new LasakApiError('Could not reach the LASAK API.', { reason: 'network-error' });
  } finally {
    clearTimeout(timer);
  }
  if (!response.ok) {
    const text = await response.text().catch(() => '');
    let message = `Download failed (${response.status}).`;
    try { message = JSON.parse(text)?.message || JSON.parse(text)?.error || message; } catch { /* keep default */ }
    throw new LasakApiError(message, {
      status: response.status,
      reason: response.status === 401 || response.status === 403 ? 'unauthorized' : `http-${response.status}`,
    });
  }
  const disposition = response.headers.get('content-disposition') || '';
  const match = disposition.match(/filename\*?=(?:UTF-8'')?"?([^";]+)"?/i);
  return { blob: await response.blob(), filename: match ? decodeURIComponent(match[1]) : null };
}

// Admin -----------------------------------------------------------------------
async function adminRead(path, demoValue, normalize) {
  try {
    const payload = await fetchJson(path);
    return { simulated: false, source: payload.source || 'api', ...normalize(payload) };
  } catch (error) {
    // Only a missing token gets the labelled demo preview; a real 401/403 (or
    // any other live error) propagates so the page can handle it gracefully.
    if (error?.reason !== 'no-auth-token') throw error;
    return clone({ simulated: true, source: 'demo', fallbackReason: fallbackReasonOf(error), ...normalize(demoValue) });
  }
}
const normalizeAdminPerson = (p, i = 0) => {
  const item = p && typeof p === 'object' ? p : {};
  return {
    ...item, id: item.id ?? `person-${i}`,
    name: str(item.name) || 'Unnamed', email: item.email ?? null,
    role: item.role ?? null, status: item.status ?? null,
    level: item.level == null ? null : asNumber(item.level),
    xp: item.xp == null ? null : asNumber(item.xp),
    progressPercent: item.progressPercent == null && item.progress_percent == null && item.progress?.percent == null
      ? null : Math.max(0, Math.min(100, asNumber(item.progressPercent ?? item.progress_percent ?? item.progress?.percent))),
    assignedStudents: item.assignedStudents == null && item.assigned_students == null
      ? null : asNumber(item.assignedStudents ?? item.assigned_students),
    assignedStaff: item.assignedStaff ?? item.assigned_staff ?? item.staffName ?? null,
  };
};
const normalizeCurriculumItem = (item, i = 0) => {
  const raw = item && typeof item === 'object' ? item : {};
  return {
    ...raw, id: raw.id ?? `item-${i}`, code: raw.code ?? '',
    title: str(raw.title) || 'Untitled',
    xp: asNumber(raw.xp ?? raw.xpReward ?? raw.xp_reward),
    xpReward: asNumber(raw.xpReward ?? raw.xp ?? raw.xp_reward),
    passingScore: raw.passingScore == null && raw.passing_score == null && raw.passing == null
      ? null : asNumber(raw.passingScore ?? raw.passing_score ?? raw.passing),
    status: raw.status ?? (raw.published === true ? 'published' : raw.published === false ? 'draft' : 'draft'),
    topics: asArray(raw.topics).map((t, j) => ({ ...normalizeCurriculumItem(t, j), topics: [] })),
  };
};
function normalizeCurriculum(payload) {
  const rawModules = pickArray(payload, ['modules', 'curriculum', 'items']);
  const fromPhases = asArray(payload.phases).flatMap((phase) => asArray(phase.modules));
  const modules = (rawModules.length ? rawModules : fromPhases).map(normalizeCurriculumItem);
  return { modules };
}
function normalizeBadgesAdmin(payload) {
  return {
    badges: pickArray(payload, ['badges', 'items']).map((b, i) => ({
      ...b, id: b.id ?? `badge-${i}`,
      title: str(b.title || b.label || b.name) || 'Badge',
      description: str(b.description), icon: b.icon || 'bi-award',
      xp: b.xp == null && b.xpReward == null ? null : asNumber(b.xp ?? b.xpReward),
      status: b.status ?? (b.active === false ? 'inactive' : 'active'),
      active: b.active == null ? b.status !== 'inactive' : Boolean(b.active),
    })),
  };
}
function normalizeSettings(payload) {
  const raw = payload.settings && typeof payload.settings === 'object' && !Array.isArray(payload.settings)
    ? payload.settings
    : Array.isArray(payload.settings)
      ? Object.fromEntries(payload.settings.map((s) => [s.key, s.value]))
      : payload;
  const settings = {};
  Object.entries(raw || {}).forEach(([key, value]) => {
    if (['simulated', 'source'].includes(key)) return;
    settings[key] = value;
  });
  return { settings };
}
const normalizeAudit = (payload) => ({
  entries: pickArray(payload, ['entries', 'auditLog', 'audit_log', 'logs', 'items']).map((e, i) => ({
    ...e, id: e.id ?? `audit-${i}`,
    action: str(e.action || e.event) || 'event',
    actor: str(e.actor || e.actorName || e.user || e.userName) || '—',
    detail: str(e.detail || e.details || e.message),
    createdAt: e.createdAt ?? e.created_at ?? e.when ?? null,
  })),
});

export const getAdminOverview = () => adminRead('/lasak/admin/overview', demoAdmin.overview,
  (payload) => ({ kpis: normalizeKpis(payload), note: str(payload.note), raw: payload }));
export const getAdminStudents = () => adminRead('/lasak/admin/students', { students: demoAdmin.students },
  (payload) => ({ students: pickArray(payload, ['students', 'items']).map(normalizeAdminPerson) }));
export const getAdminStaff = () => adminRead('/lasak/admin/staff', { staff: demoAdmin.staff },
  (payload) => ({ staff: pickArray(payload, ['staff', 'items']).map(normalizeAdminPerson) }));
export const getAdminCurriculum = () => adminRead('/lasak/admin/curriculum', { modules: demoAdmin.curriculum }, normalizeCurriculum);
export const getAdminBadges = () => adminRead('/lasak/admin/badges', { badges: demoAdmin.badges }, normalizeBadgesAdmin);
export const getAdminSettings = () => adminRead('/lasak/admin/settings', { settings: demoAdmin.settings }, normalizeSettings);
export const getAdminReports = () => adminRead('/lasak/admin/reports/summary', demoAdmin.reports,
  (payload) => ({ kpis: normalizeKpis(payload), note: str(payload.note), raw: payload }));
export const getAdminAuditLog = () => adminRead('/lasak/admin/audit-log', { entries: demoAdmin.auditLog }, normalizeAudit);

// Admin mutations: real API only, errors propagate.
export async function createAdminStaff({ name, email, password, role = 'staff' }) {
  const payload = await fetchJson('/lasak/admin/staff', {
    method: 'POST', body: { name, email, password: password || undefined, role },
  });
  const raw = payload.staff && typeof payload.staff === 'object' ? payload.staff : payload;
  return { simulated: false, staff: normalizeAdminPerson(raw) };
}
export async function assignStaffToStudent({ staffId, studentId }) {
  return fetchJson('/lasak/admin/staff-assignments', {
    method: 'POST',
    body: { staff_id: idValue(staffId), student_id: idValue(studentId), staffId: idValue(staffId), studentId: idValue(studentId) },
  });
}
const curriculumPatchBody = ({ title, xp, passingScore, status }) => ({
  title,
  xp: xp === '' || xp == null ? undefined : asNumber(xp),
  xpReward: xp === '' || xp == null ? undefined : asNumber(xp),
  xp_reward: xp === '' || xp == null ? undefined : asNumber(xp),
  passingScore: passingScore === '' || passingScore == null ? undefined : asNumber(passingScore),
  passing_score: passingScore === '' || passingScore == null ? undefined : asNumber(passingScore),
  passing: passingScore === '' || passingScore == null ? undefined : asNumber(passingScore),
  status,
});
export async function updateAdminModule(moduleId, data) {
  const payload = await fetchJson(`/lasak/admin/modules/${enc(moduleId)}`, { method: 'PATCH', body: curriculumPatchBody(data) });
  const raw = payload.module && typeof payload.module === 'object' ? payload.module : payload;
  return { simulated: false, module: normalizeCurriculumItem({ ...data, ...raw, id: raw.id ?? moduleId }) };
}
export async function updateAdminTopic(topicId, data) {
  const payload = await fetchJson(`/lasak/admin/topics/${enc(topicId)}`, { method: 'PATCH', body: curriculumPatchBody(data) });
  const raw = payload.topic && typeof payload.topic === 'object' ? payload.topic : payload;
  return { simulated: false, topic: normalizeCurriculumItem({ ...data, ...raw, id: raw.id ?? topicId }) };
}
export async function updateAdminBadge(badgeId, { title, description, icon, xp, status, active }) {
  const payload = await fetchJson(`/lasak/admin/badges/${enc(badgeId)}`, {
    method: 'PATCH',
    body: {
      title, name: title, label: title, description, icon,
      xp: xp === '' || xp == null ? undefined : asNumber(xp),
      status, active: active == null ? undefined : Boolean(active),
    },
  });
  const raw = payload.badge && typeof payload.badge === 'object' ? payload.badge : payload;
  return { simulated: false, badge: normalizeBadgesAdmin({ badges: [{ title, description, icon, xp, status, active, ...raw, id: raw.id ?? badgeId }] }).badges[0] };
}
export async function updateAdminSettings(settings) {
  const payload = await fetchJson('/lasak/admin/settings', { method: 'PATCH', body: { ...settings } });
  return { simulated: false, ...normalizeSettings(payload.settings ? payload : { settings }) };
}

// --- Increment 5 -------------------------------------------------------------
// Simulations hub + generic simulators, capstone, certificates, notifications
// centre, leaderboard, admin content editors. Same honesty rules: reads may
// fall back to labelled demo fixtures; every mutation is real-API only and
// errors propagate — success, scores and certificates are never faked.
// Notification read endpoints are POST (existing backend): POST
// /notifications/<id>/read and POST /notifications/read-all.

export { SIMULATION_SLUGS };

const normalizeSimulationSummary = (s, i = 0) => {
  const raw = s && typeof s === 'object' ? s : {};
  const slug = str(raw.slug || raw.id || `simulation-${i}`).replace(/^google_ads$/, 'google-ads');
  return {
    ...raw,
    slug,
    title: str(raw.title || raw.name) || slug.replace(/[_-]/g, ' '),
    description: str(raw.description || raw.brief),
    moduleNumber: raw.moduleNumber == null && raw.module_number == null && raw.module == null
      ? null : asNumber(raw.moduleNumber ?? raw.module_number ?? raw.module),
    moduleCode: raw.moduleCode ?? null,
    skillCode: raw.skillCode ?? raw.skill_code ?? null,
    locked: Boolean(raw.locked ?? raw.isLocked),
    lockMessage: str(raw.lockMessage || raw.lock_message),
    simulated: raw.simulated == null ? true : Boolean(raw.simulated),
    bestScore: raw.bestScore == null ? null : asNumber(raw.bestScore),
    passed: raw.passed == null ? null : Boolean(raw.passed),
  };
};

export async function getSimulations() {
  try {
    const payload = await fetchJson('/lasak/simulations');
    const simulations = pickArray(payload, ['simulations', 'items']).map(normalizeSimulationSummary);
    if (!simulations.length) {
      throw new LasakApiError('The LASAK API returned no simulations.', { reason: 'empty-response' });
    }
    return { simulated: true, source: payload.source || 'api', simulations };
  } catch (error) {
    return clone({
      simulated: true, source: 'demo', fallbackReason: fallbackReasonOf(error),
      simulations: demoSimulations.map(normalizeSimulationSummary),
    });
  }
}

// Generic scenario: returned largely as-is because each engine's fields vary;
// the generic simulator page renders it adaptively. Demo fallback only for
// known slugs; an unknown slug with no API scenario is an honest error.
export async function getSimulationScenario(slug) {
  try {
    const payload = await fetchJson(`/lasak/simulations/${enc(slug)}/scenario`);
    // Backend merges scenario fields at top level and nests them under
    // `scenario`; locked/label/skill live at top level. Merge both, with
    // top-level lock state winning, and drop the nested copy.
    const nested = payload.scenario && typeof payload.scenario === 'object' ? payload.scenario : {};
    const { scenario: _nested, fixtureConfig: _fixture, ...topLevel } = payload;
    const scenario = {
      ...nested, ...topLevel,
      brief: nested.brief || topLevel.brief,
      instructions: nested.instructions || topLevel.instructions,
      decisions: nested.decisions || topLevel.decisions,
    };
    if (!scenario || typeof scenario !== 'object' || !Object.keys(scenario).length) {
      throw new LasakApiError('The LASAK API returned no simulation scenario.', { reason: 'empty-response' });
    }
    return {
      simulated: scenario.simulated == null ? true : Boolean(scenario.simulated),
      source: 'api',
      scenario: { ...scenario, slug: scenario.slug || slug, title: scenario.title || slug },
    };
  } catch (error) {
    const demo = demoScenarios[slug];
    if (!demo) throw error;
    return clone({
      simulated: true, source: 'demo', fallbackReason: fallbackReasonOf(error),
      scenario: demo,
    });
  }
}

const normalizeRubric = (rubric) => {
  if (Array.isArray(rubric)) {
    return rubric.map((r, i) => (typeof r === 'string'
      ? { key: `rubric-${i}`, label: r, score: null, maxScore: null, weight: null, feedback: '' }
      : {
        ...r,
        key: r.key ?? r.slug ?? `rubric-${i}`,
        label: str(r.label || r.title || r.key) || `Criterion ${i + 1}`,
        score: r.score == null && r.points == null ? null : asNumber(r.score ?? r.points),
        maxScore: r.maxScore == null && r.max == null ? null : asNumber(r.maxScore ?? r.max),
        weight: r.weight == null ? null : asNumber(r.weight),
        feedback: str(r.feedback || r.comment || r.explanation),
      }));
  }
  if (rubric && typeof rubric === 'object') {
    return Object.entries(rubric).map(([key, value]) => (value && typeof value === 'object'
      ? {
        key, label: str(value.label || value.title) || key,
        score: value.score == null ? null : asNumber(value.score),
        maxScore: value.maxScore == null && value.max == null ? null : asNumber(value.maxScore ?? value.max),
        weight: value.weight == null ? null : asNumber(value.weight),
        feedback: str(value.feedback || value.comment || value.explanation),
      }
      : { key, label: key, score: asNumber(value), maxScore: null, weight: null, feedback: '' }));
  }
  return [];
};

const normalizeExplanations = (explanations) => {
  if (Array.isArray(explanations)) {
    return explanations.map((e, i) => (typeof e === 'string'
      ? { key: `explanation-${i}`, label: '', text: e }
      : {
        key: e.key ?? e.id ?? `explanation-${i}`,
        label: str(e.label || e.title || e.key),
        text: str(e.text || e.explanation || e.message || e.detail),
      })).filter((e) => e.text || e.label);
  }
  if (explanations && typeof explanations === 'object') {
    return Object.entries(explanations).map(([key, value]) => ({
      key, label: key, text: typeof value === 'string' ? value : str(value?.text || value?.explanation || value?.message),
    })).filter((e) => e.text);
  }
  return explanations ? [{ key: 'explanation', label: '', text: str(explanations) }] : [];
};

export function normalizeGenericAttempt(raw) {
  const attempt = raw && typeof raw === 'object' ? raw : {};
  const metrics = attempt.metrics && typeof attempt.metrics === 'object' && !Array.isArray(attempt.metrics)
    ? attempt.metrics : {};
  return {
    ...attempt,
    id: attempt.id ?? null,
    slug: attempt.slug ?? attempt.simulationSlug ?? null,
    score: attempt.score == null ? null : asNumber(attempt.score),
    mastery: attempt.mastery ?? null,
    passed: attempt.passed == null ? null : Boolean(attempt.passed),
    metrics,
    explanations: normalizeExplanations(attempt.explanations),
    criticalFailures: asArray(attempt.criticalFailures ?? attempt.critical_failures)
      .map((f) => (typeof f === 'string' ? f : str(f.message || f.label || f.code || f.text))).filter(Boolean),
    // Engine feedback is [{area, score, max, comment}] — that IS the rubric
    // breakdown, so render it as rubric bars instead of a raw list.
    feedback: Array.isArray(attempt.feedback)
      && attempt.feedback.some((f) => f && typeof f === 'object' && (f.area || f.max != null))
      ? null : (attempt.feedback ?? null),
    rubric: normalizeRubric(
      Array.isArray(attempt.feedback) && attempt.feedback.length
        ? attempt.feedback.map((f) => (f && typeof f === 'object'
          ? { ...f, label: f.label || f.area, maxScore: f.maxScore ?? f.max, feedback: f.feedback || f.comment }
          : f))
        : (Array.isArray(attempt.rubric) && attempt.rubric.length
          ? attempt.rubric
          : (attempt.breakdown ?? [])),
    ),
    weakSkills: asArray(attempt.weakSkills).map((w) => (typeof w === 'string' ? w : str(w.label || w.key))).filter(Boolean),
    xpAwarded: asNumber(attempt.xpAwarded ?? attempt.xp_awarded),
    simulated: attempt.simulated == null ? true : Boolean(attempt.simulated),
    label: str(attempt.label),
  };
}

// Real API only — a simulation score is never faked.
export async function submitSimulation(slug, config) {
  const payload = await fetchJson(`/lasak/simulations/${enc(slug)}/submit`, {
    method: 'POST', body: { config },
  });
  const raw = payload.attempt && typeof payload.attempt === 'object' ? payload.attempt : payload;
  return { simulated: true, attempt: normalizeGenericAttempt(raw) };
}

export async function getSimulationAttempt(slug, attemptId) {
  const payload = await fetchJson(
    `/lasak/simulations/${enc(slug)}/attempts/${enc(attemptId)}`,
  );
  const raw = payload.attempt && typeof payload.attempt === 'object' ? payload.attempt : payload;
  if (!raw || (raw.id == null && raw.score == null)) {
    throw new LasakApiError('The LASAK API returned no simulation attempt.', { reason: 'empty-response' });
  }
  return { simulated: true, source: 'api', attempt: normalizeGenericAttempt(raw) };
}

// Capstone ----------------------------------------------------------------------
const normalizeDeliverable = (d, i = 0) => {
  const raw = d && typeof d === 'object' ? d : {};
  return {
    ...raw,
    kind: str(raw.kind || raw.slug || raw.id || `deliverable-${i}`),
    title: str(raw.title || raw.label) || str(raw.kind || `Deliverable ${i + 1}`).replace(/_/g, ' '),
    description: str(raw.description || raw.instructions || raw.hint),
    status: raw.complete ? 'completed'
      : (raw.status && raw.status !== 'empty' ? raw.status
        : (raw.text || raw.url || raw.fileName ? 'draft' : 'not_started')),
    complete: Boolean(raw.complete),
    text: str(raw.text ?? raw.body ?? raw.bodyMd ?? raw.content),
    url: str(raw.url ?? raw.link),
    fileName: raw.fileName ?? raw.file_name ?? null,
    feedback: raw.feedback ?? null,
    updatedAt: raw.updatedAt ?? raw.updated_at ?? null,
  };
};

function normalizeCapstone(payload) {
  // Backend shape: {capstone: {status, progressPercent, deliverables, ...}}.
  const unwrapped = payload.capstone && typeof payload.capstone === 'object'
    ? payload.capstone : payload;
  const project = unwrapped.project && typeof unwrapped.project === 'object'
    ? unwrapped.project : unwrapped;
  const deliverables = pickArray(unwrapped, ['deliverables', 'checklist', 'items'])
    .map(normalizeDeliverable);
  const done = deliverables.filter((d) => ['completed', 'complete', 'approved', 'submitted', 'done']
    .includes(String(d.status).toLowerCase())).length;
  const computed = deliverables.length ? Math.round((done / deliverables.length) * 100) : 0;
  return {
    project: {
      ...project,
      status: project.status || 'in_progress',
      title: str(project.title),
      progressPercent: project.progressPercent == null && project.progress_percent == null
        ? computed
        : Math.max(0, Math.min(100, asNumber(project.progressPercent ?? project.progress_percent))),
      portfolioCaseStudy: str(project.portfolioCaseStudy ?? project.portfolio_case_study),
      feedback: project.feedback ?? project.reviewFeedback ?? null,
      marks: project.marks == null ? null : asNumber(project.marks),
      submittedAt: project.submittedAt ?? project.submitted_at ?? null,
      editable: project.editable == null ? null : Boolean(project.editable),
    },
    deliverables,
  };
}

export async function getCapstone() {
  try {
    const payload = await fetchJson('/lasak/capstone');
    const capstone = normalizeCapstone(payload);
    if (!capstone.deliverables.length) {
      throw new LasakApiError('The LASAK API returned no capstone deliverables.', { reason: 'empty-response' });
    }
    return { simulated: false, source: payload.source || 'api', ...capstone };
  } catch (error) {
    return clone({
      simulated: true, source: 'demo', fallbackReason: fallbackReasonOf(error),
      ...normalizeCapstone(demoCapstone),
    });
  }
}

// Capstone mutations: real API only, errors propagate.
export async function saveCapstoneDeliverable(kind, { text = '', url = '' } = {}) {
  const payload = await fetchJson(`/lasak/capstone/deliverables/${enc(kind)}`, {
    method: 'PUT', body: { text, url },
  });
  const raw = payload.deliverable && typeof payload.deliverable === 'object' ? payload.deliverable : payload;
  return {
    simulated: false,
    deliverable: normalizeDeliverable({ kind, text, url, ...raw }),
    project: payload.project ? normalizeCapstone(payload).project : null,
  };
}

export async function uploadCapstoneDeliverableFile(kind, file) {
  const formData = new FormData();
  formData.append('file', file);
  const payload = await fetchForm(`/lasak/capstone/deliverables/${enc(kind)}/upload`, formData);
  const raw = payload.deliverable && typeof payload.deliverable === 'object' ? payload.deliverable : payload;
  return {
    simulated: false,
    deliverable: normalizeDeliverable({ kind, fileName: file?.name ?? null, ...raw }),
    project: payload.project ? normalizeCapstone(payload).project : null,
  };
}

export async function submitCapstone() {
  const payload = await fetchJson('/lasak/capstone/submit', { method: 'POST', body: {} });
  return { simulated: false, ...normalizeCapstone(payload.project || payload.deliverables ? payload : { project: payload }) };
}

const normalizeCapstoneQueueItem = (item, i = 0) => {
  const raw = item && typeof item === 'object' ? item : {};
  const project = raw.project && typeof raw.project === 'object' ? raw.project : raw;
  return {
    studentId: raw.studentId ?? raw.student_id ?? raw.student?.id ?? project.studentId ?? `student-${i}`,
    studentName: str(raw.studentName || raw.student?.name || project.studentName) || 'Student',
    status: project.status || raw.status || 'submitted',
    progressPercent: project.progressPercent == null && raw.progressPercent == null
      ? null : Math.max(0, Math.min(100, asNumber(project.progressPercent ?? raw.progressPercent))),
    submittedAt: project.submittedAt ?? raw.submittedAt ?? null,
    feedback: project.feedback ?? raw.feedback ?? null,
    marks: (project.marks ?? raw.marks) == null ? null : asNumber(project.marks ?? raw.marks),
    deliverables: asArray(raw.deliverables ?? project.deliverables).map(normalizeDeliverable),
  };
};

export async function getStaffCapstoneQueue() {
  try {
    const payload = await fetchJson('/lasak/staff/capstone-queue');
    return {
      simulated: false, source: payload.source || 'api',
      queue: pickArray(payload, ['queue', 'items', 'projects', 'submissions', 'capstones'])
        .map(normalizeCapstoneQueueItem),
    };
  } catch (error) {
    return clone({
      simulated: true, source: 'demo', fallbackReason: fallbackReasonOf(error),
      queue: demoCapstoneQueue.map(normalizeCapstoneQueueItem),
    });
  }
}

// Real API only — a capstone review decision is never faked.
export async function reviewCapstone(studentId, { decision, feedback = '', marks = null }) {
  const payload = await fetchJson(`/lasak/staff/capstone/${enc(studentId)}/review`, {
    method: 'POST',
    body: { decision, feedback, marks: marks === '' || marks == null ? null : asNumber(marks) },
  });
  return { simulated: false, result: payload };
}

// Certificates ------------------------------------------------------------------
const normalizeCertificate = (c, i = 0) => {
  const raw = c && typeof c === 'object' ? c : {};
  return {
    ...raw,
    id: raw.id ?? raw.code ?? `certificate-${i}`,
    code: str(raw.code || raw.certificateCode),
    status: raw.status || 'issued',
    issuedAt: raw.issuedAt ?? raw.issued_at ?? null,
    courseTitle: str(raw.courseTitle || raw.course_title || raw.title),
    studentName: str(raw.studentName || raw.student_name),
  };
};

const normalizeEligibility = (payload) => {
  const raw = payload.eligibility && typeof payload.eligibility === 'object' ? payload.eligibility : payload;
  return {
    eligible: Boolean(raw.eligible),
    reasons: asArray(raw.reasons).map((r) => (typeof r === 'string' ? r : str(r.message || r.label || r.reason))).filter(Boolean),
    checks: (asArray(raw.checks).length ? asArray(raw.checks) : [
      ...(raw.modulesTotal != null ? [{
        key: 'modules', label: `All ${raw.modulesTotal} modules completed`,
        passed: Boolean(raw.allModulesCompleted),
        detail: `${raw.modulesCompleted ?? 0}/${raw.modulesTotal} completed`,
      }] : []),
      ...(raw.capstoneStatus != null || raw.capstoneApproved != null ? [{
        key: 'capstone', label: 'Capstone approved',
        passed: Boolean(raw.capstoneApproved),
        detail: raw.capstoneStatus ? `Current status: ${String(raw.capstoneStatus).replace(/_/g, ' ')}` : '',
      }] : []),
    ]).map((check, i) => (typeof check === 'string'
      ? { key: `check-${i}`, label: check, passed: false, detail: '' }
      : {
        key: check.key ?? check.id ?? `check-${i}`,
        label: str(check.label || check.title || check.key) || `Check ${i + 1}`,
        passed: Boolean(check.passed ?? check.met ?? check.complete ?? check.completed),
        detail: str(check.detail || check.message || check.hint),
      })),
  };
};

export async function getCertificates() {
  try {
    // Eligibility + mine together, so the page never mixes real and demo.
    const [eligibilityPayload, minePayload] = await Promise.all([
      fetchJson('/lasak/certificates/eligibility'),
      fetchJson('/lasak/certificates/mine'),
    ]);
    return {
      simulated: false, source: 'api',
      eligibility: normalizeEligibility(eligibilityPayload),
      certificates: pickArray(minePayload, ['certificates', 'items']).map(normalizeCertificate),
    };
  } catch (error) {
    return clone({
      simulated: true, source: 'demo', fallbackReason: fallbackReasonOf(error),
      eligibility: normalizeEligibility(demoCertificates.eligibility),
      certificates: demoCertificates.certificates.map(normalizeCertificate),
    });
  }
}

// Real API only — a certificate is never issued locally.
export async function issueCertificate() {
  const payload = await fetchJson('/lasak/certificates/issue', { method: 'POST', body: {} });
  const raw = payload.certificate && typeof payload.certificate === 'object' ? payload.certificate : payload;
  return { simulated: false, certificate: normalizeCertificate(raw) };
}

async function fetchBlob(path, errorLabel) {
  const token = getToken();
  if (!token) throw new LasakApiError(`Sign in to ${errorLabel} — no auth token available.`, { reason: 'no-auth-token' });
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 30000);
  let response;
  try {
    response = await fetch(`${API_BASE}${path}`, {
      signal: controller.signal,
      headers: { Authorization: `Bearer ${token}` },
    });
  } catch (error) {
    if (error?.name === 'AbortError') throw new LasakApiError('The download took too long.', { reason: 'timeout' });
    throw new LasakApiError('Could not reach the LASAK API.', { reason: 'network-error' });
  } finally {
    clearTimeout(timer);
  }
  if (!response.ok) {
    const text = await response.text().catch(() => '');
    let message = `Download failed (${response.status}).`;
    try { message = JSON.parse(text)?.message || JSON.parse(text)?.error || message; } catch { /* keep default */ }
    throw new LasakApiError(message, {
      status: response.status,
      reason: response.status === 401 || response.status === 403 ? 'unauthorized' : `http-${response.status}`,
    });
  }
  const disposition = response.headers.get('content-disposition') || '';
  const match = disposition.match(/filename\*?=(?:UTF-8'')?"?([^";]+)"?/i);
  return { blob: await response.blob(), filename: match ? decodeURIComponent(match[1]) : null };
}

export const downloadCertificate = (code) => fetchBlob(
  `/lasak/certificates/${enc(code)}/download`, 'download your certificate',
);

// Public verification: no auth token is sent. Never falls back to demo data
// (a fake "valid" would be dishonest) — the only demo result is the explicit
// code "demo", clearly labelled. Errors (404/network) propagate.
export async function verifyCertificate(code) {
  if (String(code).toLowerCase() === 'demo') {
    return {
      simulated: true, source: 'demo', valid: true, status: 'demo',
      studentName: 'Demo Student (simulated)', courseTitle: 'LASAK EDU — Digital Marketing with AI Agents (demo)',
      issuedAt: null, code: 'demo',
    };
  }
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), TIMEOUT_MS);
  let response;
  try {
    response = await fetch(`${API_BASE}/lasak/verify/${enc(code)}`, {
      signal: controller.signal, headers: { Accept: 'application/json' },
    });
  } catch (error) {
    if (error?.name === 'AbortError') throw new LasakApiError('Verification took too long to respond.', { reason: 'timeout' });
    throw new LasakApiError('Could not reach the verification service.', { reason: 'network-error' });
  } finally {
    clearTimeout(timer);
  }
  const text = await response.text().catch(() => '');
  let payload = null;
  if (text) { try { payload = JSON.parse(text); } catch { payload = null; } }
  if (!response.ok) {
    throw new LasakApiError(
      payload?.message || payload?.error || `Verification failed (${response.status}).`,
      { status: response.status, reason: `http-${response.status}` },
    );
  }
  const raw = payload?.certificate && typeof payload.certificate === 'object'
    ? { ...payload, ...payload.certificate } : (payload || {});
  return {
    simulated: false, source: 'api',
    valid: Boolean(raw.valid),
    status: raw.status || (raw.valid ? 'valid' : 'invalid'),
    studentName: str(raw.studentName || raw.student_name),
    courseTitle: str(raw.courseTitle || raw.course_title || raw.title),
    issuedAt: raw.issuedAt ?? raw.issued_at ?? null,
    code: str(raw.code) || code,
  };
}

// Notifications centre ------------------------------------------------------------
// Existing backend: POST /notifications/<id>/read (markNotificationRead above)
// and POST /notifications/read-all.
export async function markAllNotificationsRead() {
  return fetchJson('/lasak/notifications/read-all', { method: 'POST', body: {} });
}

// Leaderboard ---------------------------------------------------------------------
const normalizeLeaderboardEntry = (entry, i = 0) => {
  const raw = entry && typeof entry === 'object' ? entry : {};
  return {
    rank: raw.rank == null ? i + 1 : asNumber(raw.rank, i + 1),
    studentId: raw.studentId ?? raw.student_id ?? raw.id ?? `entry-${i}`,
    name: str(raw.name || raw.studentName || raw.displayName) || 'Student',
    xp: asNumber(raw.xp ?? raw.totalXp),
    level: raw.level == null ? null : asNumber(raw.level),
    isCurrentUser: Boolean(raw.isCurrentUser ?? raw.is_current_user ?? raw.currentUser ?? raw.isYou),
  };
};

export async function getLeaderboard() {
  try {
    const payload = await fetchJson('/lasak/leaderboard?per_page=50');
    const entries = pickArray(payload, ['entries', 'leaderboard', 'students', 'items'])
      .map(normalizeLeaderboardEntry);
    const currentRaw = payload.currentUser && typeof payload.currentUser === 'object'
      ? payload.currentUser : null;
    const optedInRaw = payload.optedIn ?? payload.leaderboardOptIn ?? currentRaw?.optedIn
      ?? currentRaw?.leaderboardOptIn;
    return {
      simulated: false, source: payload.source || 'api', entries,
      currentUser: currentRaw ? normalizeLeaderboardEntry(currentRaw) : entries.find((e) => e.isCurrentUser) || null,
      // The API does not report opt-in directly; appearing on the board
      // proves opt-in, absence is ambiguous (opted out or below the page).
      optedIn: optedInRaw == null
        ? (entries.some((e) => e.isCurrentUser) ? true : null)
        : Boolean(optedInRaw),
    };
  } catch (error) {
    return clone({
      simulated: true, source: 'demo', fallbackReason: fallbackReasonOf(error),
      entries: demoLeaderboard.entries.map(normalizeLeaderboardEntry),
      currentUser: null, optedIn: demoLeaderboard.optedIn,
    });
  }
}

// Real API only — the opt-in preference is never faked locally.
export async function updateLeaderboardOptIn(leaderboardOptIn) {
  const payload = await fetchJson('/lasak/student/settings', {
    method: 'PATCH', body: { leaderboardOptIn: Boolean(leaderboardOptIn), leaderboard_opt_in: Boolean(leaderboardOptIn) },
  });
  const raw = payload.settings && typeof payload.settings === 'object' ? payload.settings : payload;
  const value = raw.leaderboardOptIn ?? raw.optedIn;
  return { simulated: false, optedIn: value == null ? Boolean(leaderboardOptIn) : Boolean(value) };
}

// Admin content editors -------------------------------------------------------------
const normalizeAdminLesson = (lesson, i = 0) => {
  const raw = lesson && typeof lesson === 'object' ? lesson : {};
  return {
    ...raw,
    id: raw.id ?? `lesson-${i}`,
    title: str(raw.title) || 'Untitled lesson',
    topicId: raw.topicId ?? raw.topic_id ?? null,
    moduleId: raw.moduleId ?? raw.module_id ?? null,
    kind: raw.kind || raw.type || 'learn',
    status: raw.status || raw.contentStatus || raw.content_status || 'draft',
    contentStatus: raw.contentStatus || raw.content_status || raw.status || 'draft',
    bodyMd: str(raw.bodyMd ?? raw.body_md ?? raw.body ?? raw.content),
    videoUrl: str(raw.videoUrl ?? raw.video_url),
  };
};

const normalizeAdminQuestion = (question, i = 0) => {
  const raw = question && typeof question === 'object' ? question : {};
  return {
    ...raw,
    id: raw.id ?? `question-${i}`,
    prompt: str(raw.prompt || raw.question || raw.text),
    type: raw.type || 'mcq',
    activityId: raw.activityId ?? raw.activity_id ?? null,
    topicId: raw.topicId ?? raw.topic_id ?? null,
    points: raw.points == null ? 1 : asNumber(raw.points, 1),
    status: raw.status || raw.contentStatus || raw.content_status || 'draft',
    contentStatus: raw.contentStatus || raw.content_status || raw.status || 'draft',
    options: optionList(raw.options),
    correctAnswer: raw.correctAnswer ?? raw.correct_answer ?? raw.answer ?? '',
    explanation: str(raw.explanation),
  };
};

const RUBRIC_SLUGS = ['google-ads', ...SIMULATION_SLUGS];
const normalizeRubricSummary = (slug, payload) => {
  const raw = payload?.rubric && typeof payload.rubric === 'object' ? payload.rubric : (payload || {});
  return {
    slug: raw.slug || slug,
    title: str(raw.title || raw.label) || slug.replace(/[_-]/g, ' '),
    passingScore: raw.passingScore == null && raw.passing_score == null && raw.passing == null
      ? null : asNumber(raw.passingScore ?? raw.passing_score ?? raw.passing),
    criteria: normalizeRubric(raw.criteria ?? raw.rubric),
  };
};

// Lessons + questions follow the admin pattern: only a missing token gets the
// labelled demo preview; live errors propagate to the tab. Rubrics are
// per-slug and tolerant — a missing rubric endpoint shows as unavailable
// instead of breaking the whole Content tab.
export async function getAdminContent() {
  try {
    const [lessonsPayload, questionsPayload] = await Promise.all([
      fetchJson('/lasak/admin/lessons'),
      fetchJson('/lasak/admin/questions'),
    ]);
    const rubrics = await Promise.all(RUBRIC_SLUGS.map(async (slug) => {
      try {
        return normalizeRubricSummary(slug, await fetchJson(`/lasak/admin/rubrics/${enc(slug)}`));
      } catch {
        return { slug, title: slug.replace(/[_-]/g, ' '), passingScore: null, criteria: [], unavailable: true };
      }
    }));
    return {
      simulated: false, source: 'api',
      lessons: pickArray(lessonsPayload, ['lessons', 'items']).map(normalizeAdminLesson),
      questions: pickArray(questionsPayload, ['questions', 'items']).map(normalizeAdminQuestion),
      rubrics,
    };
  } catch (error) {
    if (error?.reason !== 'no-auth-token') throw error;
    return clone({
      simulated: true, source: 'demo', fallbackReason: fallbackReasonOf(error),
      lessons: demoAdminContent.lessons.map(normalizeAdminLesson),
      questions: demoAdminContent.questions.map(normalizeAdminQuestion),
      rubrics: demoAdminContent.rubrics.map((r) => ({ ...r, criteria: [] })),
    });
  }
}

const lessonBody = ({ title, topicId, kind, status, contentStatus, bodyMd, videoUrl }) => ({
  title,
  topicId: topicId === '' || topicId == null ? undefined : idValue(topicId),
  topic_id: topicId === '' || topicId == null ? undefined : idValue(topicId),
  kind, type: kind, status,
  contentStatus, content_status: contentStatus,
  bodyMd, body_md: bodyMd, body: bodyMd, content: bodyMd,
  videoUrl: videoUrl || undefined, video_url: videoUrl || undefined,
});
const questionBody = ({ prompt, type, activityId, topicId, points, status, contentStatus, options, correctAnswer, explanation }) => ({
  prompt, question: prompt, type,
  activityId: activityId === '' || activityId == null ? undefined : idValue(activityId),
  activity_id: activityId === '' || activityId == null ? undefined : idValue(activityId),
  topicId: topicId === '' || topicId == null ? undefined : idValue(topicId),
  topic_id: topicId === '' || topicId == null ? undefined : idValue(topicId),
  points: points === '' || points == null ? undefined : asNumber(points),
  status, contentStatus, content_status: contentStatus,
  options, correctAnswer, correct_answer: correctAnswer, answer: correctAnswer,
  explanation: explanation || undefined,
});

// Admin content mutations: real API only, errors propagate.
export async function createAdminLesson(data) {
  const payload = await fetchJson('/lasak/admin/lessons', { method: 'POST', body: lessonBody(data) });
  const raw = payload.lesson && typeof payload.lesson === 'object' ? payload.lesson : payload;
  return { simulated: false, lesson: normalizeAdminLesson({ ...data, ...raw }) };
}
export async function updateAdminLesson(lessonId, data) {
  const payload = await fetchJson(`/lasak/admin/lessons/${enc(lessonId)}`, { method: 'PATCH', body: lessonBody(data) });
  const raw = payload.lesson && typeof payload.lesson === 'object' ? payload.lesson : payload;
  return { simulated: false, lesson: normalizeAdminLesson({ ...data, ...raw, id: raw.id ?? lessonId }) };
}
export const deleteAdminLesson = (lessonId) => fetchJson(`/lasak/admin/lessons/${enc(lessonId)}`, { method: 'DELETE' });

export async function createAdminQuestion(data) {
  const payload = await fetchJson('/lasak/admin/questions', { method: 'POST', body: questionBody(data) });
  const raw = payload.question && typeof payload.question === 'object' ? payload.question : payload;
  return { simulated: false, question: normalizeAdminQuestion({ ...data, ...raw }) };
}
export async function updateAdminQuestion(questionId, data) {
  const payload = await fetchJson(`/lasak/admin/questions/${enc(questionId)}`, { method: 'PATCH', body: questionBody(data) });
  const raw = payload.question && typeof payload.question === 'object' ? payload.question : payload;
  return { simulated: false, question: normalizeAdminQuestion({ ...data, ...raw, id: raw.id ?? questionId }) };
}
export const deleteAdminQuestion = (questionId) => fetchJson(`/lasak/admin/questions/${enc(questionId)}`, { method: 'DELETE' });

export async function updateAdminActivity(activityId, { title, passingScore, xpReward, status, contentStatus }) {
  const payload = await fetchJson(`/lasak/admin/activities/${enc(activityId)}`, {
    method: 'PATCH',
    body: {
      title: title || undefined,
      passingScore: passingScore === '' || passingScore == null ? undefined : asNumber(passingScore),
      passing_score: passingScore === '' || passingScore == null ? undefined : asNumber(passingScore),
      xpReward: xpReward === '' || xpReward == null ? undefined : asNumber(xpReward),
      xp_reward: xpReward === '' || xpReward == null ? undefined : asNumber(xpReward),
      status, contentStatus, content_status: contentStatus,
    },
  });
  return { simulated: false, activity: payload.activity || payload };
}

export async function updateAdminRubric(slug, { passingScore }) {
  const payload = await fetchJson(`/lasak/admin/rubrics/${enc(slug)}`, {
    method: 'PATCH',
    body: {
      passingScore: asNumber(passingScore),
      passing_score: asNumber(passingScore),
      passing: asNumber(passingScore),
    },
  });
  return { simulated: false, rubric: normalizeRubricSummary(slug, payload) };
}

// --- Increment 6: admin content verification ---------------------------------
// GET  /lasak/admin/content/completeness
// GET  /lasak/admin/content/review-queue?kind=&status=
// POST /lasak/admin/content/<kind>/<id>/verify { action, note }
// Reads follow the admin pattern (only a missing token gets the labelled demo
// preview; live errors propagate). The verify mutation is real-API only —
// success is never faked. Normalizers tolerate camelCase/snake_case and
// nested-or-flat count shapes so the UI survives minor backend differences.
export const CONTENT_KINDS = ['lesson', 'question', 'activity', 'assignment', 'boss'];
export const VERIFY_ACTIONS = ['verify', 'reject', 'publish', 'unpublish'];

const COMPLETENESS_KINDS = [
  ['topics', ['topics', 'topic']],
  ['lessons', ['lessons', 'lesson']],
  ['questions', ['questions', 'question']],
  ['assignments', ['assignments', 'assignment']],
  ['simulations', ['simulations', 'simulation', 'sims', 'sim']],
  ['boss', ['boss', 'bosses', 'bossChallenge', 'boss_challenge']],
];

const countOrNull = (v) => (v == null || v === '' ? null : asNumber(v));

function normalizeKindCounts(raw, aliases) {
  // Backend shape: byKind: { lesson: {total,draft,verified,published}, ... }
  if (raw.byKind && typeof raw.byKind === 'object') {
    for (const alias of aliases) {
      const singular = alias.replace(/s$/, '');
      if (raw.byKind[singular] && typeof raw.byKind[singular] === 'object') {
        const c = raw.byKind[singular];
        return {
          total: countOrNull(c.total), draft: countOrNull(c.draft),
          verified: countOrNull(c.verified), published: countOrNull(c.published),
        };
      }
    }
  }
  if (aliases.includes('boss') && (raw.bossCount != null || raw.bossModules != null)) {
    return { total: asNumber(raw.bossCount ?? raw.bossModules), draft: null, verified: null, published: null };
  }
  let source = null;
  for (const alias of aliases) {
    if (raw[alias] != null) { source = raw[alias]; break; }
    if (raw.counts && typeof raw.counts === 'object' && raw.counts[alias] != null) {
      source = raw.counts[alias]; break;
    }
  }
  if (Array.isArray(source)) {
    return { total: source.length, draft: null, verified: null, published: null };
  }
  if (typeof source === 'number') {
    return { total: source, draft: null, verified: null, published: null };
  }
  if (source && typeof source === 'object') {
    const draft = countOrNull(source.draft ?? source.in_review ?? source.inReview ?? source.unverified);
    const verified = countOrNull(source.verified);
    const published = countOrNull(source.published);
    const total = countOrNull(source.total ?? source.count)
      ?? ((draft ?? 0) + (verified ?? 0) + (published ?? 0) || null);
    return { total, draft, verified, published };
  }
  // Flat shape: topics_total / topics_draft / topics_verified / topics_published
  const flat = {};
  let found = false;
  for (const alias of aliases) {
    for (const field of ['total', 'draft', 'verified', 'published']) {
      const value = raw[`${alias}_${field}`] ?? raw[`${alias}${field[0].toUpperCase()}${field.slice(1)}`];
      if (value != null) { flat[field] = asNumber(value); found = true; }
    }
    if (found) break;
  }
  return found
    ? { total: flat.total ?? null, draft: flat.draft ?? null, verified: flat.verified ?? null, published: flat.published ?? null }
    : { total: null, draft: null, verified: null, published: null };
}

function normalizeCompletenessModule(rawModule, i = 0) {
  const raw = rawModule && typeof rawModule === 'object' ? rawModule : {};
  const counts = {};
  let totalAll = 0;
  let verifiedAll = 0;
  let hasCounts = false;
  for (const [key, aliases] of COMPLETENESS_KINDS) {
    counts[key] = normalizeKindCounts(raw, aliases);
    if (counts[key].total != null) {
      hasCounts = true;
      totalAll += counts[key].total;
      verifiedAll += (counts[key].verified ?? 0) + (counts[key].published ?? 0);
    }
  }
  const reported = raw.percentVerified ?? raw.percent_verified
    ?? raw.verifiedPercent ?? raw.verified_percent ?? raw.completenessPercent;
  const percentVerified = reported != null
    ? Math.max(0, Math.min(100, asNumber(reported)))
    : (hasCounts && totalAll > 0 ? Math.round((verifiedAll / totalAll) * 100) : null);
  return {
    id: raw.id ?? raw.moduleId ?? raw.module_id ?? `module-${i}`,
    code: str(raw.code || raw.moduleCode || raw.module_code),
    title: str(raw.title || raw.name || raw.moduleTitle || raw.module_title) || 'Untitled module',
    counts,
    total: hasCounts ? totalAll : countOrNull(raw.total),
    verifiedOrPublished: hasCounts ? verifiedAll : null,
    percentVerified,
  };
}

function normalizeCompleteness(payload) {
  const rawModules = pickArray(payload, ['modules', 'completeness', 'items', 'results']);
  const modules = rawModules.map(normalizeCompletenessModule);
  const totals = payload.totals && typeof payload.totals === 'object'
    ? normalizeCompletenessModule({ id: 'totals', title: 'All modules', ...payload.totals })
    : null;
  return { modules, totals };
}

export const getAdminContentCompleteness = () => adminRead(
  '/lasak/admin/content/completeness', demoContentCompleteness, normalizeCompleteness,
);

const normalizeReviewItem = (item, i = 0) => {
  const raw = item && typeof item === 'object' ? item : {};
  const kind = str(raw.kind || raw.type || raw.contentKind || raw.content_kind).toLowerCase() || 'lesson';
  return {
    ...raw,
    id: raw.id ?? raw.contentId ?? raw.content_id ?? `review-${i}`,
    kind,
    title: str(raw.title || raw.prompt || raw.name || raw.question) || '(untitled)',
    moduleId: raw.moduleId ?? raw.module_id ?? null,
    moduleCode: str(raw.moduleCode || raw.module_code),
    moduleTitle: str(raw.moduleTitle || raw.module_title),
    topicId: raw.topicId ?? raw.topic_id ?? null,
    status: raw.status || raw.contentStatus || raw.content_status
      || raw.verificationStatus || raw.verification_status || 'draft',
    contentStatus: raw.contentStatus || raw.content_status || raw.status || 'draft',
    note: str(raw.note || raw.reviewNote || raw.review_note || raw.verificationNote),
    updatedAt: raw.updatedAt ?? raw.updated_at ?? raw.createdAt ?? raw.created_at ?? null,
  };
};

export function getAdminContentReviewQueue({ kind = '', status = '' } = {}) {
  const params = new URLSearchParams();
  if (kind) params.set('kind', kind);
  // Backend defaults to status=draft; send explicitly so "all" really is all.
  params.set('status', status || 'all');
  params.set('perPage', '50');
  const query = params.toString();
  const path = `/lasak/admin/content/review-queue${query ? `?${query}` : ''}`;
  return adminRead(path, demoReviewQueue, (payload) => {
    let items = pickArray(payload, ['items', 'queue', 'reviewQueue', 'review_queue', 'results'])
      .map(normalizeReviewItem);
    // Demo fixture is unfiltered; apply the same filters client-side only for
    // the demo preview so filter controls behave honestly there too.
    if (payload === demoReviewQueue) {
      if (kind) items = items.filter((item) => item.kind === kind);
      if (status && status !== 'all') items = items.filter((item) => item.contentStatus === status);
    }
    return { items, total: payload.total == null ? items.length : asNumber(payload.total, items.length) };
  });
}

// Real API only — verification decisions are never faked locally.
export async function verifyAdminContent(kind, id, { action, note = '' } = {}) {
  if (!VERIFY_ACTIONS.includes(action)) {
    throw new LasakApiError(`Unknown verification action "${action}".`, { reason: 'invalid-action' });
  }
  const payload = await fetchJson(
    `/lasak/admin/content/${enc(kind)}/${enc(id)}/verify`,
    { method: 'POST', body: { action, note: note || undefined } },
  );
  const raw = payload.item && typeof payload.item === 'object' ? payload.item
    : payload.content && typeof payload.content === 'object' ? payload.content : payload;
  return { simulated: false, item: normalizeReviewItem({ kind, id, ...raw }), message: str(payload.message) };
}

// --- Increment 7: course search + topic bookmarks -----------------------------
// Contract (coordinator backend, coded defensively):
//   GET    /lasak/search?q=          -> { results: [{ type, moduleNumber,
//     moduleTitle, topicId, topicTitle, lessonKind, title, snippet, path }] }
//   GET    /lasak/bookmarks          -> { bookmarks: [{ id, topicId,
//     topicTitle, moduleNumber, moduleTitle, createdAt, path }] }
//   POST   /lasak/bookmarks { topicId }
//   DELETE /lasak/bookmarks/<topicId>
// Reads fall back to labelled demo data when the API is unreachable / the
// endpoint is not there yet. Writes NEVER fall back: a bookmark toggle that
// did not reach the API must not look saved.

function normalizeSearchResult(raw, i = 0) {
  const r = raw && typeof raw === 'object' ? raw : {};
  const type = ['module', 'topic', 'lesson'].includes(r.type) ? r.type : 'topic';
  const moduleNumber = r.moduleNumber ?? r.module_number ?? null;
  const topicId = r.topicId ?? r.topic_id ?? null;
  const fallbackPath = moduleNumber != null
    ? `/learn/${encodeURIComponent(moduleNumber)}${topicId != null
      ? `?topicId=${encodeURIComponent(topicId)}${r.lessonKind ? `&step=${encodeURIComponent(r.lessonKind)}` : ''}`
      : ''}`
    : '/map';
  return {
    id: r.id ?? `${type}-${topicId ?? moduleNumber ?? i}-${i}`,
    type,
    moduleNumber,
    moduleTitle: r.moduleTitle ?? r.module_title ?? '',
    topicId,
    topicTitle: r.topicTitle ?? r.topic_title ?? '',
    lessonKind: r.lessonKind ?? r.lesson_kind ?? null,
    title: r.title || r.topicTitle || r.moduleTitle || 'Result',
    snippet: r.snippet || r.description || '',
    path: safeInternalPath(r.path) || fallbackPath,
  };
}

function demoSearch(query) {
  const q = query.trim().toLowerCase();
  if (!q) return [];
  const results = [];
  for (const phase of demoData.phases) {
    for (const module of phase.modules) {
      const moduleNumber = Number(module.code);
      const moduleHaystack = `${module.title} ${module.subtitle} module ${module.code}`.toLowerCase();
      if (moduleHaystack.includes(q)) {
        results.push({
          type: 'module', moduleNumber, moduleTitle: module.title, topicId: null,
          topicTitle: '', lessonKind: null, title: module.title,
          snippet: module.subtitle, path: `/learn/${module.id}`,
        });
      }
      for (const topic of module.topics) {
        const topicHaystack = `${topic.title} ${(topic.objectives || []).join(' ')}`.toLowerCase();
        if (topicHaystack.includes(q)) {
          results.push({
            type: 'topic', moduleNumber, moduleTitle: module.title, topicId: topic.id,
            topicTitle: topic.title, lessonKind: null, title: topic.title,
            snippet: (topic.objectives || [])[0] || '',
            path: `/learn/${module.id}?topicId=${encodeURIComponent(topic.id)}`,
          });
        }
      }
    }
  }
  return results.slice(0, 30).map(normalizeSearchResult);
}

export async function searchCourse(query) {
  const q = String(query || '').trim();
  if (!q) return { simulated: false, source: 'api', results: [] };
  try {
    const payload = await fetchJson(`/lasak/search?q=${enc(q)}`);
    return {
      simulated: false, source: payload.source || 'api',
      results: pickArray(payload, ['results', 'items']).map(normalizeSearchResult),
    };
  } catch (error) {
    return {
      simulated: true, source: 'demo', fallbackReason: fallbackReasonOf(error),
      results: demoSearch(q),
    };
  }
}

function normalizeBookmark(raw, i = 0) {
  const b = raw && typeof raw === 'object' ? raw : {};
  const topicId = b.topicId ?? b.topic_id ?? null;
  const moduleNumber = b.moduleNumber ?? b.module_number ?? null;
  const fallbackPath = moduleNumber != null
    ? `/learn/${encodeURIComponent(moduleNumber)}${topicId != null ? `?topicId=${encodeURIComponent(topicId)}` : ''}`
    : '/map';
  return {
    id: b.id ?? `bookmark-${topicId ?? i}`,
    topicId,
    topicTitle: b.topicTitle ?? b.topic_title ?? b.title ?? 'Bookmarked topic',
    moduleNumber,
    moduleTitle: b.moduleTitle ?? b.module_title ?? '',
    createdAt: b.createdAt ?? b.created_at ?? null,
    when: formatWhen(b.createdAt ?? b.created_at),
    path: safeInternalPath(b.path) || fallbackPath,
  };
}

function demoBookmarks() {
  const picks = [
    ['06', 'm06-t2'], ['03', 'm03-t2'], ['05', 'm05-t2'],
  ];
  const bookmarks = [];
  for (const phase of demoData.phases) {
    for (const module of phase.modules) {
      for (const topic of module.topics) {
        if (picks.some(([code, id]) => code === module.code && id === topic.id)) {
          bookmarks.push({
            id: `demo-bookmark-${topic.id}`, topicId: topic.id, topicTitle: topic.title,
            moduleNumber: Number(module.code), moduleTitle: module.title,
            createdAt: null, path: `/learn/${module.id}?topicId=${encodeURIComponent(topic.id)}`,
          });
        }
      }
    }
  }
  return bookmarks.map(normalizeBookmark);
}

export async function getBookmarks() {
  try {
    const payload = await fetchJson('/lasak/bookmarks');
    return {
      simulated: false, source: payload.source || 'api',
      bookmarks: pickArray(payload, ['bookmarks', 'items']).map(normalizeBookmark),
    };
  } catch (error) {
    return {
      simulated: true, source: 'demo', fallbackReason: fallbackReasonOf(error),
      bookmarks: demoBookmarks(),
    };
  }
}

// Real API only — errors propagate so the UI never shows a fake save.
export async function addBookmark(topicId) {
  const payload = await fetchJson('/lasak/bookmarks', {
    method: 'POST',
    body: { topicId: idValue(topicId), topic_id: idValue(topicId) },
  });
  const raw = payload.bookmark && typeof payload.bookmark === 'object' ? payload.bookmark : payload;
  return { simulated: false, bookmark: normalizeBookmark({ topicId, ...raw }) };
}

export async function removeBookmark(topicId) {
  await fetchJson(`/lasak/bookmarks/${enc(topicId)}`, { method: 'DELETE' });
  return { simulated: false, topicId };
}

// --- Authenticated image fetch (tutor images) ---------------------------------
// Protected image endpoints (e.g. /api/student/tutor-images/<file>) need the
// Authorization header, so a plain <img src> gets a 401. Fetch as a blob and
// hand the caller an object URL to revoke. External/data/blob URLs are
// reported as not-protected so the caller can render them directly.
export function isProtectedImageUrl(url) {
  const value = typeof url === 'string' ? url.trim() : '';
  if (!value || value.startsWith('data:') || value.startsWith('blob:')) return false;
  if (value.startsWith('/api/') || value.includes('/tutor-images/')) return true;
  try {
    const parsed = new URL(value);
    const api = new URL(API_BASE);
    return parsed.origin === api.origin && parsed.pathname.startsWith('/api/');
  } catch {
    return false;
  }
}

export async function fetchAuthenticatedImage(url) {
  const token = getToken();
  if (!token) {
    throw new LasakApiError('Sign in to view this image — no auth token available.', { reason: 'no-auth-token' });
  }
  // Normalise to a path under API_BASE: strip origin and the /api prefix the
  // backend includes in image URLs (API_BASE already ends in /api).
  let path = String(url).trim();
  try {
    const parsed = new URL(path);
    path = `${parsed.pathname}${parsed.search}`;
  } catch { /* already a path */ }
  if (path.startsWith('/api/')) path = path.slice('/api'.length);
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 30000);
  let response;
  try {
    response = await fetch(`${API_BASE}${path}`, {
      signal: controller.signal,
      headers: { Authorization: `Bearer ${token}` },
    });
  } catch (error) {
    if (error?.name === 'AbortError') throw new LasakApiError('The image took too long to load.', { reason: 'timeout' });
    throw new LasakApiError('Could not reach the LASAK API to load this image.', { reason: 'network-error' });
  } finally {
    clearTimeout(timer);
  }
  if (!response.ok) {
    throw new LasakApiError(`Image could not be loaded (${response.status}).`, {
      status: response.status,
      reason: response.status === 401 || response.status === 403 ? 'unauthorized' : `http-${response.status}`,
    });
  }
  const blob = await response.blob();
  if (!blob.type.startsWith('image/')) {
    throw new LasakApiError('The server did not return an image.', { reason: 'not-an-image' });
  }
  return blob;
}

// --- Increment 8: trainer verification + lesson video ------------------------
// Contract (backend built in parallel; coded defensively — response shapes
// are normalised from items/results/data arrays, camelCase or snake_case):
//   GET    /lasak/trainer/queue?module_id&status&type&q&mine&page
//   GET    /lasak/trainer/progress
//   POST   /lasak/trainer/items/<type>/<id>/action { action, note }
//   PATCH  /lasak/trainer/items/<type>/<id> { ...fields, fields }
//   GET    /lasak/trainer/items/<type>/<id>/versions
//   GET    /lasak/trainer/export?module_id&format=json|csv   (file download)
//   POST   /lasak/trainer/import { pack, dry_run }
//   GET/POST/DELETE /lasak/trainer/assignments[/<id>]
//   PATCH  /lasak/trainer/lessons/<id>/video
//   GET    /lasak/lessons/<id>/video
//   POST   /lasak/lessons/<id>/video/progress
// Reads follow the admin pattern: only a missing token gets the labelled
// demo preview; live errors (incl. 403 for non-trainers) propagate. Every
// mutation is real-API only — verification, edits, imports and video
// progress are never faked locally.
export const TRAINER_ROLES = ['trainer', 'staff', 'faculty', 'college_admin', 'admin'];
export const isTrainerRole = (role) => TRAINER_ROLES.includes(String(role || '').toLowerCase());
export const TRAINER_TYPES = ['lesson', 'question', 'activity', 'assignment'];
export const TRAINER_STATUSES = ['draft', 'verified', 'published', 'archived'];
export const TRAINER_ACTIONS = ['verify', 'publish', 'reject', 'unpublish'];

// Editable/displayable content fields, in display order. An item's draft (or
// flat fields) may carry any subset; the UI renders what is present.
export const TRAINER_FIELD_KEYS = [
  'title', 'prompt', 'body', 'bodyMd', 'content', 'instructions',
  'description', 'concept', 'example', 'explanation', 'keyPoints',
  'passingScore', 'xpReward', 'maxAttempts', 'points', 'difficulty',
  'skillCode', 'videoUrl',
];
// Text fields the PATCH endpoint accepts (strict whitelist server-side;
// unknown or duplicate-alias fields are 400, so edits send only these,
// flat, once each). Video fields go through the video endpoint instead.
export const TRAINER_EDITABLE_KEYS = [
  'title', 'prompt', 'bodyMd', 'concept', 'example', 'instructions',
  'explanation', 'keyPoints',
];
const FIELD_ALIASES = {
  bodyMd: ['bodyMd', 'body_md'],
  videoUrl: ['videoUrl', 'video_url'],
  keyPoints: ['keyPoints', 'key_points'],
  passingScore: ['passingScore', 'passing_score'],
  xpReward: ['xpReward', 'xp_reward'],
  maxAttempts: ['maxAttempts', 'max_attempts'],
  skillCode: ['skillCode', 'skill_code'],
  body: ['body'],
};

function normalizeTrainerFields(raw) {
  if (!raw || typeof raw !== 'object') return null;
  const fields = {};
  for (const key of TRAINER_FIELD_KEYS) {
    const aliases = FIELD_ALIASES[key] || [key];
    for (const alias of aliases) {
      const value = raw[alias];
      if (value == null || value === '') continue;
      fields[key] = Array.isArray(value)
        ? value.map((entry) => (typeof entry === 'string' ? entry : JSON.stringify(entry))).join('\n')
        : str(value);
      break;
    }
  }
  return Object.keys(fields).length ? fields : null;
}

function normalizeTrainerItem(raw, i = 0) {
  const item = raw && typeof raw === 'object' ? raw : {};
  const type = str(item.type || item.kind || item.contentType || item.content_type).toLowerCase() || 'lesson';
  const draft = normalizeTrainerFields(item.draft || item.draftFields || item.fields || item)
    || { title: str(item.title || item.prompt || item.name) };
  const published = normalizeTrainerFields(
    item.published || item.publishedFields || item.publishedSnapshot
    || item.live || item.current,
  );
  const snapshotFields = item.fields && typeof item.fields === 'object' ? item.fields : {};
  return {
    raw: item,
    id: item.id ?? item.contentId ?? item.content_id ?? `trainer-item-${i}`,
    type,
    title: draft.title || str(item.title || item.prompt || item.name) || '(untitled)',
    // contentStatus is the verification state; status is visibility.
    status: str(item.contentStatus || item.content_status
      || item.verificationStatus || item.verification_status
      || item.status || 'draft').toLowerCase(),
    allowedActions: Array.isArray(item.allowedActions) ? item.allowedActions : null,
    hasUnpublishedChanges: Boolean(item.hasUnpublishedChanges),
    moduleId: item.moduleId ?? item.module_id ?? item.module?.id ?? null,
    moduleCode: str(item.moduleCode || item.module_code || item.module?.code),
    moduleTitle: str(item.moduleTitle || item.module_title || item.module?.title),
    topicId: item.topicId ?? item.topic_id ?? null,
    topicTitle: str(item.topicTitle || item.topic_title || item.topic?.title),
    assignedTo: str(item.assignedTo || item.assigned_to || item.assignee?.name
      || item.trainerName || item.trainer_name),
    assignedToMe: Boolean(item.assignedToMe ?? item.assigned_to_me ?? item.mine),
    updatedAt: item.updatedAt ?? item.updated_at ?? item.createdAt ?? item.created_at ?? null,
    draft,
    published,
    versions: asArray(item.versions).map(normalizeTrainerVersion),
    video: normalizeLessonVideo(item.video || {
      url: snapshotFields.video_url ?? item.videoUrl ?? item.video_url,
      provider: snapshotFields.video_provider,
      durationSeconds: snapshotFields.video_duration_seconds,
      chapters: snapshotFields.video_chapters,
      transcript: snapshotFields.video_transcript,
      captionsUrl: snapshotFields.captions_url,
    }, item.id),
  };
}

function normalizeTrainerVersion(raw, i = 0) {
  const v = raw && typeof raw === 'object' ? raw : {};
  const changedFields = asArray(v.changedFields)
    .map((c) => (typeof c === 'string' ? c : c?.field)).filter(Boolean);
  return {
    id: v.id ?? `version-${v.versionNo ?? i}`,
    version: v.version ?? v.versionNo ?? v.versionNumber ?? v.version_number ?? null,
    action: str(v.action || v.event || v.status)
      || (changedFields.length ? `changed ${changedFields.join(', ')}` : 'edit'),
    actor: str(v.actor || v.actorName || v.actor_name || v.user || v.userName
      || v.createdBy || (v.changedBy != null ? `user ${v.changedBy}` : '')),
    note: str(v.note || v.changeNote || v.message || v.comment),
    createdAt: v.createdAt ?? v.created_at ?? v.when ?? null,
    fields: normalizeTrainerFields(v.fields || v.snapshot || v.content || v),
  };
}

function normalizeTrainerProgressModule(raw, i = 0) {
  const m = raw && typeof raw === 'object' ? raw : {};
  const counts = m.counts && typeof m.counts === 'object' ? m.counts : m;
  const total = countOrNull(counts.total ?? counts.totalItems ?? counts.items);
  const verified = countOrNull(counts.verified);
  const published = countOrNull(counts.published);
  const draft = countOrNull(counts.draft ?? counts.unverified ?? counts.inReview ?? counts.in_review);
  const done = (verified ?? 0) + (published ?? 0);
  const reported = m.percentVerified ?? m.percent_verified ?? m.verifiedPercent
    ?? m.verified_percent ?? m.percent ?? m.completenessPercent;
  const percentVerified = reported != null
    ? Math.max(0, Math.min(100, Math.round(asNumber(reported))))
    : (total > 0 ? Math.round((done / total) * 100) : null);
  const remaining = countOrNull(m.remaining ?? counts.remaining)
    ?? (total != null ? Math.max(0, total - done) : draft);
  return {
    id: m.id ?? m.moduleId ?? m.module_id ?? `module-${i}`,
    moduleId: m.moduleId ?? m.module_id ?? m.id ?? null,
    code: str(m.code || m.moduleCode || m.module_code),
    title: str(m.title || m.name || m.moduleTitle || m.module_title) || 'Untitled module',
    total, verified, published, draft, remaining, percentVerified,
  };
}

export function getTrainerProgress() {
  return adminRead('/lasak/trainer/progress', demoTrainerProgress, (payload) => {
    const modules = pickArray(payload, ['modules', 'progress', 'items', 'results', 'data'])
      .map(normalizeTrainerProgressModule);
    const totalsRaw = payload.totals || payload.summary || payload.overall;
    return {
      modules,
      totals: totalsRaw && typeof totalsRaw === 'object'
        ? normalizeTrainerProgressModule({ id: 'totals', title: 'All modules', ...totalsRaw })
        : null,
    };
  });
}

export function getTrainerQueue({
  moduleId = '', status = '', type = '', q = '', mine = false, page = 1, perPage = 20,
} = {}) {
  const params = new URLSearchParams();
  if (moduleId) { params.set('module_id', moduleId); params.set('moduleId', moduleId); }
  if (status) params.set('status', status);
  if (type) params.set('type', type);
  if (q) params.set('q', q);
  if (mine) params.set('mine', '1');
  params.set('page', String(page));
  params.set('per_page', String(perPage));
  params.set('perPage', String(perPage));
  return adminRead(`/lasak/trainer/queue?${params.toString()}`, demoTrainerQueue, (payload) => {
    let items = pickArray(payload, ['items', 'results', 'data', 'queue'])
      .map(normalizeTrainerItem);
    let total = payload.total ?? payload.count ?? payload.pagination?.total;
    // Demo fixture is unfiltered; apply the same filters/paging client-side
    // only for the demo preview so the controls behave honestly there too.
    if (payload === demoTrainerQueue) {
      if (moduleId) items = items.filter((it) => String(it.moduleId) === String(moduleId));
      if (status) items = items.filter((it) => it.status === status);
      if (type) items = items.filter((it) => it.type === type);
      if (mine) items = items.filter((it) => it.assignedToMe);
      if (q) {
        const needle = q.trim().toLowerCase();
        items = items.filter((it) => `${it.title} ${it.topicTitle} ${it.moduleTitle}`
          .toLowerCase().includes(needle));
      }
      total = items.length;
      items = items.slice((page - 1) * perPage, page * perPage);
    }
    return {
      items,
      total: total == null ? items.length : asNumber(total, items.length),
      page: asNumber(payload.page ?? payload.pagination?.page, page),
      perPage: asNumber(payload.perPage ?? payload.per_page ?? payload.pagination?.perPage, perPage),
      pageCount: payload.pageCount ?? payload.pages ?? payload.pagination?.pages ?? null,
    };
  });
}

const trainerItemFromPayload = (payload, fallback) => {
  const raw = payload?.item && typeof payload.item === 'object' ? payload.item
    : payload?.content && typeof payload.content === 'object' ? payload.content
      : payload && typeof payload === 'object' && (payload.id != null || payload.title) ? payload
        : null;
  return raw ? normalizeTrainerItem({ ...fallback, ...raw }) : null;
};

// Real API only — a verification decision is never faked.
export async function trainerItemAction(type, id, { action, note = '' } = {}) {
  if (!TRAINER_ACTIONS.includes(action)) {
    throw new LasakApiError(`Unknown trainer action "${action}".`, { reason: 'invalid-action' });
  }
  const payload = await fetchJson(
    `/lasak/trainer/items/${enc(type)}/${enc(id)}/action`,
    { method: 'POST', body: { action, note: note || undefined } },
  );
  return {
    simulated: false,
    item: trainerItemFromPayload(payload, { type, id }),
    message: str(payload.message),
  };
}

// Real API only. Sends fields both flat and nested so either backend
// convention works; empty strings are sent (clearing a field is an edit).
export async function updateTrainerItem(type, id, fields) {
  const clean = {};
  for (const key of TRAINER_EDITABLE_KEYS) {
    if (fields?.[key] === undefined) continue;
    clean[key] = key === 'keyPoints'
      ? String(fields[key]).split('\n').map((line) => line.trim()).filter(Boolean)
      : fields[key];
  }
  const body = { ...clean };
  const payload = await fetchJson(`/lasak/trainer/items/${enc(type)}/${enc(id)}`, {
    method: 'PATCH', body,
  });
  return {
    simulated: false,
    item: trainerItemFromPayload(payload, { type, id, draft: clean }),
    message: str(payload.message),
  };
}

export function getTrainerItemVersions(type, id) {
  const demo = {
    versions: (demoTrainerQueue.items.find(
      (it) => String(it.id) === String(id) && it.type === type,
    )?.versions) || [],
  };
  return adminRead(
    `/lasak/trainer/items/${enc(type)}/${enc(id)}/versions`,
    demo,
    (payload) => ({
      versions: pickArray(payload, ['versions', 'items', 'results', 'data', 'history'])
        .map(normalizeTrainerVersion),
    }),
  );
}

// Export is a file download (JSON pack or CSV). Real API only: in demo mode
// the page disables the buttons rather than downloading fixture data as if
// it were a real content pack.
export function exportTrainerPack({ moduleId = '', format = 'json' } = {}) {
  const params = new URLSearchParams({ format });
  if (moduleId) { params.set('module_id', moduleId); params.set('moduleId', moduleId); }
  return fetchBlob(`/lasak/trainer/export?${params.toString()}`, 'export the content pack');
}

// Import: dry_run first for a preview, then apply. Real API only.
export async function importTrainerPack(pack, { dryRun = true } = {}) {
  const payload = await fetchJson('/lasak/trainer/import', {
    method: 'POST',
    body: { pack, dry_run: Boolean(dryRun), dryRun: Boolean(dryRun) },
  });
  const result = payload.result && typeof payload.result === 'object' ? payload.result : payload;
  const counts = result.counts && typeof result.counts === 'object' ? result.counts : {};
  const count = (...keys) => {
    for (const key of keys) {
      if (result[key] != null) return asNumber(result[key]);
      if (counts[key] != null) return asNumber(counts[key]);
    }
    return null;
  };
  return {
    simulated: false,
    dryRun: Boolean(result.dryRun ?? result.dry_run ?? dryRun),
    created: count('created', 'create', 'toCreate', 'to_create'),
    updated: count('updated', 'update', 'toUpdate', 'to_update'),
    skipped: count('skipped', 'skip', 'unchanged'),
    errors: pickArray(result, ['errors', 'problems', 'issues'])
      .map((e) => (typeof e === 'string' ? e : str(e.message || e.error || JSON.stringify(e)))),
    warnings: pickArray(result, ['warnings'])
      .map((w) => (typeof w === 'string' ? w : str(w.message || JSON.stringify(w)))),
    message: str(result.message),
    raw: result,
  };
}

function normalizeTrainerAssignment(raw, i = 0) {
  const a = raw && typeof raw === 'object' ? raw : {};
  return {
    id: a.id ?? `assignment-${i}`,
    trainerId: a.trainerId ?? a.trainer_id ?? a.userId ?? a.user_id ?? a.staffId ?? a.staff_id ?? a.trainer?.id ?? null,
    trainerName: str(a.trainerName || a.trainer_name || a.trainer?.name || a.name),
    trainerEmail: a.trainerEmail ?? a.trainer_email ?? a.trainer?.email ?? a.email ?? null,
    moduleId: a.moduleId ?? a.module_id ?? a.module?.id ?? null,
    moduleCode: str(a.moduleCode || a.module_code || a.module?.code),
    moduleTitle: str(a.moduleTitle || a.module_title || a.module?.title),
  };
}

export function getTrainerAssignments() {
  return adminRead('/lasak/trainer/assignments', demoTrainerAssignments, (payload) => ({
    assignments: pickArray(payload, ['assignments', 'items', 'results', 'data'])
      .map(normalizeTrainerAssignment),
  }));
}

// Admin assignment mutations: real API only.
export async function createTrainerAssignment({ trainerId, moduleId }) {
  const payload = await fetchJson('/lasak/trainer/assignments', {
    method: 'POST',
    body: {
      trainer_id: idValue(trainerId), trainerId: idValue(trainerId),
      user_id: idValue(trainerId), userId: idValue(trainerId),
      module_id: idValue(moduleId), moduleId: idValue(moduleId),
    },
  });
  const raw = payload.assignment && typeof payload.assignment === 'object' ? payload.assignment : payload;
  return { simulated: false, assignment: normalizeTrainerAssignment({ trainerId, moduleId, ...raw }) };
}

export async function deleteTrainerAssignment(assignmentId) {
  await fetchJson(`/lasak/trainer/assignments/${enc(assignmentId)}`, { method: 'DELETE' });
  return { simulated: false, assignmentId };
}

// --- Lesson video -------------------------------------------------------------
// Video shape (normalised): { lessonId, url, provider, durationSeconds,
// chapters: [{ title, startSeconds }], transcript, captionsUrl,
// progress: { positionSeconds, percent, completed } | null }
export function normalizeLessonVideo(raw, lessonId = null) {
  const v = raw && typeof raw === 'object' ? raw : {};
  const inner = v.video && typeof v.video === 'object' ? v.video : v;
  const url = str(inner.url || inner.videoUrl || inner.video_url);
  const chapters = asArray(inner.chapters).map((c, i) => {
    const chapter = c && typeof c === 'object' ? c : {};
    return {
      title: str(chapter.title || chapter.label) || `Chapter ${i + 1}`,
      startSeconds: Math.max(0, asNumber(
        chapter.startSeconds ?? chapter.start_seconds ?? chapter.start ?? chapter.time ?? chapter.at,
      )),
    };
  }).sort((a, b) => a.startSeconds - b.startSeconds);
  const progressRaw = inner.progress || v.progress || inner.videoProgress || v.videoProgress;
  const durationSeconds = inner.durationSeconds ?? inner.duration_seconds ?? inner.duration;
  const position = progressRaw && typeof progressRaw === 'object'
    ? progressRaw.positionSeconds ?? progressRaw.position_seconds
      ?? progressRaw.watchedSeconds ?? progressRaw.watched_seconds ?? progressRaw.position
    : null;
  const percent = progressRaw && typeof progressRaw === 'object'
    ? progressRaw.percent ?? progressRaw.percentWatched ?? progressRaw.percent_watched
    : null;
  return {
    lessonId: inner.lessonId ?? inner.lesson_id ?? v.lessonId ?? lessonId ?? null,
    url,
    provider: str(inner.provider).toLowerCase() || null,
    durationSeconds: durationSeconds == null ? null : Math.max(0, asNumber(durationSeconds)),
    chapters,
    transcript: str(inner.transcript),
    captionsUrl: str(inner.captionsUrl || inner.captions_url || inner.captions) || null,
    progress: progressRaw && typeof progressRaw === 'object'
      ? {
        positionSeconds: Math.max(0, asNumber(position)),
        percent: percent == null
          ? (durationSeconds > 0 && position != null
            ? Math.min(100, Math.round((asNumber(position) / asNumber(durationSeconds)) * 100))
            : null)
          : Math.max(0, Math.min(100, Math.round(asNumber(percent)))),
        completed: Boolean(progressRaw.completed)
          || (percent != null && asNumber(percent) >= 90),
      }
      : null,
  };
}

// Read: falls back to "no video known" (simulated: true, url: '') rather
// than inventing one — the player then uses any video fields already on the
// lesson, or shows its honest empty state.
export async function getLessonVideo(lessonId) {
  try {
    const payload = await fetchJson(`/lasak/lessons/${enc(lessonId)}/video`);
    return { simulated: false, source: payload.source || 'api', video: normalizeLessonVideo(payload, lessonId) };
  } catch (error) {
    return {
      simulated: true, source: 'demo', fallbackReason: fallbackReasonOf(error),
      video: normalizeLessonVideo({}, lessonId),
    };
  }
}

// Trainer/admin video edit: real API only, errors propagate.
export async function updateLessonVideo(lessonId, {
  url = '', durationSeconds = null, chapters = [], transcript = '',
} = {}) {
  const payload = await fetchJson(`/lasak/trainer/lessons/${enc(lessonId)}/video`, {
    method: 'PATCH',
    body: {
      url, videoUrl: url, video_url: url,
      // NB: no duration_seconds alias — the video PATCH validator rejects
      // unknown keys, and that spelling is not in its allowlist.
      durationSeconds: durationSeconds == null || durationSeconds === '' ? null : asNumber(durationSeconds),
      chapters: asArray(chapters).map((c) => ({
        title: str(c.title),
        startSeconds: Math.max(0, asNumber(c.startSeconds)),
        start_seconds: Math.max(0, asNumber(c.startSeconds)),
      })),
      transcript,
    },
  });
  return { simulated: false, video: normalizeLessonVideo(payload, lessonId) };
}

// Progress save: real API only — watched position is never faked locally.
export async function saveLessonVideoProgress(lessonId, {
  positionSeconds, durationSeconds = null, completed = false,
} = {}) {
  const position = Math.max(0, Math.round(asNumber(positionSeconds)));
  const duration = durationSeconds == null ? null : Math.max(0, Math.round(asNumber(durationSeconds)));
  const percent = duration > 0 ? Math.min(100, Math.round((position / duration) * 100)) : null;
  const payload = await fetchJson(`/lasak/lessons/${enc(lessonId)}/video/progress`, {
    method: 'POST',
    body: {
      positionSeconds: position, position_seconds: position,
      watchedSeconds: position, watched_seconds: position,
      durationSeconds: duration, duration_seconds: duration,
      percent, completed: Boolean(completed) || (percent != null && percent >= 90),
    },
  });
  return { simulated: false, video: normalizeLessonVideo(payload, lessonId), percent };
}
