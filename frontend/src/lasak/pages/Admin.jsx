import React, { useCallback, useEffect, useState } from 'react';
import AppShell from '../components/AppShell';
import {
  Button, Chip, DataSourceBadge, EmptyState, Field, GlassCard, LoadingSkeleton,
  Notice, ScrollRegion, Select, StatCard, StatusChip, TextArea, TextInput,
  handleTabListKeyDown,
} from '../components/primitives';
import {
  assignStaffToStudent, createAdminStaff, getAdminAuditLog, getAdminBadges, getAdminContent,
  getAdminCurriculum, getAdminOverview, getAdminReports, getAdminSettings,
  getAdminStaff, getAdminStudents, getStoredRole, isAdminRole, updateAdminBadge,
  updateAdminModule, updateAdminSettings, updateAdminTopic,
} from '../services/lasakApi';
import AdminContent from './AdminContent';

// LASAK admin. A known non-admin role is denied up front; a live 401/403 from
// the API is shown gracefully per tab. With no auth token the labelled demo
// preview renders and mutations explain instead of faking success.
const TABS = [
  { key: 'overview', label: 'Overview', icon: 'bi-speedometer2', load: getAdminOverview },
  { key: 'students', label: 'Students', icon: 'bi-people', load: getAdminStudents },
  { key: 'staff', label: 'Staff', icon: 'bi-person-badge', load: getAdminStaff },
  { key: 'curriculum', label: 'Curriculum', icon: 'bi-collection', load: getAdminCurriculum },
  { key: 'content', label: 'Content', icon: 'bi-journal-text', load: getAdminContent },
  { key: 'badges', label: 'Badges', icon: 'bi-award', load: getAdminBadges },
  { key: 'settings', label: 'Settings', icon: 'bi-gear', load: getAdminSettings },
  { key: 'reports', label: 'Reports', icon: 'bi-bar-chart', load: getAdminReports },
  { key: 'audit', label: 'Audit log', icon: 'bi-list-check', load: getAdminAuditLog },
];

function TabError({ error, onRetry }) {
  const denied = error?.status === 401 || error?.status === 403;
  return (
    <GlassCard className="tw-text-center tw-py-10" role="alert">
      <i className={`bi ${denied ? 'bi-shield-lock' : 'bi-exclamation-triangle'} tw-text-3xl tw-text-error`} aria-hidden="true" />
      <h2 className="tw-font-display tw-text-xl tw-font-bold tw-mt-2">
        {denied ? 'Admin access required' : 'Could not load this section'}
      </h2>
      <p className="tw-text-sm tw-text-muted tw-mt-2 tw-mb-5">
        {denied
          ? `The API refused this request (${error.status}). Sign in with an admin account to use LASAK admin tools.`
          : (error?.message || 'Something went wrong.')}
      </p>
      <Button onClick={onRetry}><i className="bi bi-arrow-clockwise" aria-hidden="true" /> Try again</Button>
    </GlassCard>
  );
}

function KpiGrid({ kpis }) {
  if (!kpis?.length) return <EmptyState icon="bi-bar-chart" title="No metrics returned" message="The API returned no summary numbers for this section." />;
  return (
    <div className="tw-grid tw-gap-4 sm:tw-grid-cols-2 lg:tw-grid-cols-4">
      {kpis.slice(0, 8).map((kpi, i) => (
        <StatCard key={kpi.key} label={kpi.label} value={kpi.value}
          icon={['bi-people', 'bi-person-badge', 'bi-collection', 'bi-inbox', 'bi-graph-up', 'bi-award', 'bi-stars', 'bi-check-circle'][i] || 'bi-bar-chart'} />
      ))}
    </div>
  );
}

// Generic renderer for report payloads beyond KPIs (arrays of objects become
// tables, plain objects become key/value lists) so nothing returned is hidden.
function RawSections({ raw }) {
  if (!raw || typeof raw !== 'object') return null;
  const skip = new Set(['simulated', 'source', 'kpis', 'stats', 'summary', 'counts', 'note']);
  const sections = Object.entries(raw).filter(([key, value]) => (
    !skip.has(key) && value != null && typeof value === 'object'
  ));
  if (!sections.length) return null;
  return (
    <div className="tw-grid tw-gap-4 tw-mt-4">
      {sections.map(([key, value]) => (
        <GlassCard key={key} aria-label={key}>
          <h3 className="tw-font-display tw-font-bold tw-mb-3">{key.replace(/([A-Z_])/g, ' $1').trim()}</h3>
          {Array.isArray(value) ? (
            value.length === 0
              ? <p className="tw-text-sm tw-text-muted">Nothing here yet.</p>
              : typeof value[0] === 'object' ? (
                <ScrollRegion label={`${key} table (scrollable)`}>
                  <table className="tw-w-full tw-text-sm tw-min-w-[560px]">
                    <thead>
                      <tr className="tw-text-left tw-text-muted tw-border-b tw-border-solid tw-border-outlineVariant">
                        {Object.keys(value[0]).slice(0, 6).map((col) => (
                          <th key={col} scope="col" className="tw-py-2 tw-pr-3 tw-font-semibold">{col}</th>
                        ))}
                      </tr>
                    </thead>
                    <tbody>
                      {value.slice(0, 25).map((row, i) => (
                        <tr key={i} className="tw-border-b tw-border-solid tw-border-outlineVariant/60">
                          {Object.keys(value[0]).slice(0, 6).map((col) => (
                            <td key={col} className="tw-py-2 tw-pr-3">
                              {row[col] == null ? '—' : typeof row[col] === 'object' ? JSON.stringify(row[col]) : String(row[col])}
                            </td>
                          ))}
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </ScrollRegion>
              ) : (
                <ul className="tw-grid tw-gap-1">
                  {value.map((item, i) => <li key={i} className="tw-text-sm">{String(item)}</li>)}
                </ul>
              )
          ) : (
            <dl className="tw-grid tw-gap-1.5">
              {Object.entries(value).map(([k, v]) => (
                <div key={k} className="tw-flex tw-flex-wrap tw-gap-2 tw-text-sm">
                  <dt className="tw-font-semibold tw-min-w-[160px]">{k}</dt>
                  <dd className="tw-text-muted">{typeof v === 'object' ? JSON.stringify(v) : String(v)}</dd>
                </div>
              ))}
            </dl>
          )}
        </GlassCard>
      ))}
    </div>
  );
}

export default function Admin() {
  const role = getStoredRole();
  const denied = Boolean(role) && !isAdminRole(role);
  const [tab, setTab] = useState('overview');
  const [cache, setCache] = useState({});
  const [errors, setErrors] = useState({});
  const [loadingTab, setLoadingTab] = useState('');
  const [notice, setNotice] = useState(null);
  const [busy, setBusy] = useState('');

  const loadTab = useCallback(async (key, { force = false } = {}) => {
    if (!force && cache[key]) return cache[key];
    const definition = TABS.find((t) => t.key === key);
    setLoadingTab(key);
    setErrors((current) => ({ ...current, [key]: null }));
    try {
      const data = await definition.load();
      setCache((current) => ({ ...current, [key]: data }));
      return data;
    } catch (error) {
      setErrors((current) => ({ ...current, [key]: error }));
      return null;
    } finally {
      setLoadingTab('');
    }
  }, [cache]);

  useEffect(() => {
    if (!denied) loadTab('overview');
  }, [denied]); // eslint-disable-line react-hooks/exhaustive-deps

  const openTab = (key) => {
    setTab(key);
    setNotice(null);
    if (!cache[key]) loadTab(key);
    if (key === 'staff' && !cache.students) loadTab('students');
  };

  const data = cache[tab];
  const simulated = Boolean(data?.simulated);
  const guardMutation = () => {
    if (!simulated) return false;
    setNotice({ tone: 'error', message: 'Demo preview: nothing was saved. Sign in as an admin with live data to make changes.' });
    return true;
  };
  const runMutation = async (key, action, successMessage, after) => {
    if (busy || guardMutation()) return;
    setBusy(key);
    setNotice(null);
    try {
      await action();
      setNotice({ tone: 'success', message: successMessage });
      if (after) await after();
    } catch (error) {
      setNotice({ tone: 'error', message: `Could not save: ${error?.message || 'something went wrong.'}` });
    } finally {
      setBusy('');
    }
  };

  if (denied) {
    return (
      <AppShell>
        <GlassCard className="tw-text-center tw-py-10" role="alert">
          <i className="bi bi-shield-lock tw-text-3xl tw-text-error" aria-hidden="true" />
          <h1 className="tw-font-display tw-text-2xl tw-font-bold tw-mt-2">Admin access only</h1>
          <p className="tw-text-sm tw-text-muted tw-mt-2 tw-mb-5">
            Your account role ({role}) cannot use LASAK admin tools. If you should have admin
            access, ask your college admin.
          </p>
          <Button to="/dashboard"><i className="bi bi-speedometer2" aria-hidden="true" /> Go to my dashboard</Button>
        </GlassCard>
      </AppShell>
    );
  }

  return (
    <AppShell>
      <div className="tw-flex tw-flex-wrap tw-items-start tw-gap-3 tw-mb-6">
        <div className="tw-flex-1 tw-min-w-[220px]">
          <h1 className="tw-font-display tw-text-3xl sm:tw-text-4xl tw-font-bold">LASAK Admin</h1>
          <p className="tw-text-muted tw-mt-1">Students, staff, curriculum, content, badges, settings, reports, and audit.</p>
        </div>
        {data && <DataSourceBadge simulated={simulated} fallbackReason={data.fallbackReason} />}
      </div>
      {simulated && (
        <div className="tw-mb-4">
          <Notice tone="info">Simulated demo preview — sign in as an admin for live data. Changes are not saved here.</Notice>
        </div>
      )}
      {notice && <div className="tw-mb-4"><Notice tone={notice.tone}>{notice.message}</Notice></div>}

      <div role="tablist" aria-label="Admin sections" onKeyDown={handleTabListKeyDown}
        className="lasak-nav-scroll tw-flex tw-flex-nowrap tw-gap-2 tw-mb-4 tw-pb-1">
        {TABS.map((item) => (
          <button key={item.key} type="button" role="tab" aria-selected={tab === item.key}
            id={`admin-tab-${item.key}`} aria-controls="admin-tab-panel"
            tabIndex={tab === item.key ? 0 : -1}
            onClick={() => openTab(item.key)}
            className={`tw-min-h-[44px] tw-shrink-0 tw-whitespace-nowrap tw-px-4 tw-rounded-full tw-border tw-border-solid tw-text-sm tw-font-semibold ${tab === item.key ? 'tw-bg-primaryContainer tw-text-white tw-border-primary' : 'tw-border-outlineVariant tw-text-muted hover:tw-text-ink hover:tw-border-primary'}`}>
            <i className={`bi ${item.icon} tw-mr-1.5`} aria-hidden="true" />{item.label}
          </button>
        ))}
        <Button variant="ghost" className="tw-shrink-0" onClick={() => loadTab(tab, { force: true })} disabled={loadingTab === tab}>
          <i className={`bi bi-arrow-clockwise ${loadingTab === tab ? 'tw-animate-spin' : ''}`} aria-hidden="true" />
          {loadingTab === tab ? 'Refreshing…' : 'Refresh'}
        </Button>
      </div>

      {errors[tab] ? (
        <TabError error={errors[tab]} onRetry={() => loadTab(tab, { force: true })} />
      ) : !data || loadingTab === tab ? (
        <LoadingSkeleton rows={4} label={`Loading admin ${tab}`} />
      ) : (
        <div role="tabpanel" id="admin-tab-panel" aria-labelledby={`admin-tab-${tab}`}>
        <AdminTabContent
          tab={tab} data={data} cache={cache} busy={busy}
          runMutation={runMutation} reload={(key) => loadTab(key, { force: true })}
          setNotice={setNotice}
        />
        </div>
      )}
    </AppShell>
  );
}

function PeopleTable({ people, emptyTitle, emptyMessage }) {
  if (!people.length) return <EmptyState icon="bi-people" title={emptyTitle} message={emptyMessage} />;
  return (
    <ScrollRegion label="People table (scrollable)">
      <table className="tw-w-full tw-text-sm tw-min-w-[600px]">
        <thead>
          <tr className="tw-text-left tw-text-muted tw-border-b tw-border-solid tw-border-outlineVariant">
            <th scope="col" className="tw-py-2 tw-pr-3 tw-font-semibold">Name</th>
            <th scope="col" className="tw-py-2 tw-pr-3 tw-font-semibold">Email</th>
            <th scope="col" className="tw-py-2 tw-pr-3 tw-font-semibold">Role / status</th>
            <th scope="col" className="tw-py-2 tw-font-semibold">Progress</th>
          </tr>
        </thead>
        <tbody>
          {people.map((person) => (
            <tr key={person.id} className="tw-border-b tw-border-solid tw-border-outlineVariant/60">
              <td className="tw-py-3 tw-pr-3 tw-font-semibold">{person.name}</td>
              <td className="tw-py-3 tw-pr-3 tw-text-muted">{person.email || '—'}</td>
              <td className="tw-py-3 tw-pr-3">
                <span className="tw-flex tw-flex-wrap tw-gap-1.5">
                  {person.role && <Chip icon="bi-person-badge">{person.role}</Chip>}
                  {person.status && <StatusChip status={person.status} />}
                  {!person.role && !person.status && <span className="tw-text-muted">—</span>}
                </span>
              </td>
              <td className="tw-py-3 tw-text-muted">
                {person.progressPercent != null && <>{person.progressPercent}%</>}
                {person.level != null && <> · Lv {person.level}</>}
                {person.xp != null && <> · {person.xp.toLocaleString()} XP</>}
                {person.assignedStudents != null && <>{person.assignedStudents} assigned students</>}
                {person.progressPercent == null && person.assignedStudents == null && '—'}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </ScrollRegion>
  );
}

function CurriculumEditor({ item, kind, busy, onSave }) {
  const [form, setForm] = useState({
    title: item.title, xp: item.xp, passingScore: item.passingScore ?? '', status: item.status,
  });
  useEffect(() => {
    setForm({ title: item.title, xp: item.xp, passingScore: item.passingScore ?? '', status: item.status });
  }, [item]);
  const idPrefix = `${kind}-${item.id}`;
  return (
    <form className="tw-grid tw-gap-3 sm:tw-grid-cols-2 lg:tw-grid-cols-5 tw-items-end"
      onSubmit={(e) => { e.preventDefault(); onSave(item, form); }}
      aria-label={`Edit ${kind} ${item.title}`}>
      <Field label="Title" htmlFor={`${idPrefix}-title`}>
        <TextInput id={`${idPrefix}-title`} value={form.title} required
          onChange={(e) => setForm({ ...form, title: e.target.value })} />
      </Field>
      <Field label="XP" htmlFor={`${idPrefix}-xp`}>
        <TextInput id={`${idPrefix}-xp`} type="number" min="0" value={form.xp}
          onChange={(e) => setForm({ ...form, xp: e.target.value })} />
      </Field>
      <Field label="Passing score %" htmlFor={`${idPrefix}-passing`}>
        <TextInput id={`${idPrefix}-passing`} type="number" min="0" max="100" value={form.passingScore}
          onChange={(e) => setForm({ ...form, passingScore: e.target.value })} />
      </Field>
      <Field label="Status" htmlFor={`${idPrefix}-status`}>
        <Select id={`${idPrefix}-status`} value={form.status}
          onChange={(e) => setForm({ ...form, status: e.target.value })}>
          <option value="draft">Draft</option>
          <option value="published">Published</option>
          <option value="archived">Archived</option>
          {!['draft', 'published', 'archived'].includes(form.status) && (
            <option value={form.status}>{form.status}</option>
          )}
        </Select>
      </Field>
      <Button type="submit" variant="ghost" disabled={Boolean(busy)}>
        <i className="bi bi-save" aria-hidden="true" /> {busy === `${kind}-${item.id}` ? 'Saving…' : `Save ${kind}`}
      </Button>
    </form>
  );
}

function BadgeEditor({ badge, busy, onSave }) {
  const [form, setForm] = useState({
    title: badge.title, description: badge.description, icon: badge.icon,
    xp: badge.xp ?? '', status: badge.status, active: badge.active,
  });
  useEffect(() => {
    setForm({
      title: badge.title, description: badge.description, icon: badge.icon,
      xp: badge.xp ?? '', status: badge.status, active: badge.active,
    });
  }, [badge]);
  return (
    <form className="tw-rounded-lasak tw-border tw-border-solid tw-border-outlineVariant tw-bg-containerLow tw-p-4 tw-grid tw-gap-3"
      onSubmit={(e) => { e.preventDefault(); onSave(badge, form); }}
      aria-label={`Edit badge ${badge.title}`}>
      <p className="tw-flex tw-items-center gap-2 tw-gap-2">
        <i className={`bi ${form.icon || 'bi-award'} tw-text-gold tw-text-xl`} aria-hidden="true" />
        <span className="tw-font-display tw-font-bold">{badge.title}</span>
        <StatusChip status={badge.status} />
      </p>
      <div className="tw-grid tw-gap-3 sm:tw-grid-cols-2">
        <Field label="Title" htmlFor={`badge-title-${badge.id}`}>
          <TextInput id={`badge-title-${badge.id}`} value={form.title} required
            onChange={(e) => setForm({ ...form, title: e.target.value })} />
        </Field>
        <Field label="Icon (Bootstrap icon class)" htmlFor={`badge-icon-${badge.id}`}>
          <TextInput id={`badge-icon-${badge.id}`} value={form.icon}
            onChange={(e) => setForm({ ...form, icon: e.target.value })} placeholder="bi-award" />
        </Field>
        <Field label="XP" htmlFor={`badge-xp-${badge.id}`}>
          <TextInput id={`badge-xp-${badge.id}`} type="number" min="0" value={form.xp}
            onChange={(e) => setForm({ ...form, xp: e.target.value })} />
        </Field>
        <Field label="Status" htmlFor={`badge-status-${badge.id}`}>
          <Select id={`badge-status-${badge.id}`} value={form.status}
            onChange={(e) => setForm({ ...form, status: e.target.value, active: e.target.value === 'active' })}>
            <option value="active">Active</option>
            <option value="inactive">Inactive</option>
            {!['active', 'inactive'].includes(form.status) && <option value={form.status}>{form.status}</option>}
          </Select>
        </Field>
      </div>
      <Field label="Description" htmlFor={`badge-description-${badge.id}`}>
        <TextArea id={`badge-description-${badge.id}`} rows={2} value={form.description}
          onChange={(e) => setForm({ ...form, description: e.target.value })} />
      </Field>
      <div>
        <Button type="submit" variant="ghost" disabled={Boolean(busy)}>
          <i className="bi bi-save" aria-hidden="true" /> {busy === `badge-${badge.id}` ? 'Saving…' : 'Save badge'}
        </Button>
      </div>
    </form>
  );
}

function SettingsForm({ settings, busy, onSave }) {
  const [values, setValues] = useState({});
  useEffect(() => {
    const initial = {};
    Object.entries(settings || {}).forEach(([key, value]) => {
      initial[key] = value != null && typeof value === 'object' ? JSON.stringify(value, null, 2) : value;
    });
    setValues(initial);
  }, [settings]);
  const entries = Object.entries(settings || {});
  if (!entries.length) {
    return <EmptyState icon="bi-gear" title="No settings returned" message="The API returned no editable settings." />;
  }
  const submit = (e) => {
    e.preventDefault();
    const parsed = {};
    for (const [key, original] of entries) {
      const value = values[key];
      if (original != null && typeof original === 'object') {
        try {
          parsed[key] = JSON.parse(value);
        } catch {
          onSave(null, `Setting "${key}" is not valid JSON.`);
          return;
        }
      } else if (typeof original === 'number') {
        parsed[key] = value === '' ? null : Number(value);
      } else {
        parsed[key] = value;
      }
    }
    onSave(parsed, null);
  };
  return (
    <form onSubmit={submit} className="tw-grid tw-gap-4" aria-label="Edit settings">
      <div className="tw-grid tw-gap-4 sm:tw-grid-cols-2">
        {entries.map(([key, original]) => {
          const label = key.replace(/([A-Z_])/g, ' $1').trim();
          if (typeof original === 'boolean') {
            return (
              <label key={key} className="tw-flex tw-items-center tw-gap-2 tw-text-sm tw-font-semibold tw-min-h-[44px]">
                <input type="checkbox" className="tw-w-5 tw-h-5" checked={Boolean(values[key])}
                  onChange={(e) => setValues({ ...values, [key]: e.target.checked })} />
                {label}
              </label>
            );
          }
          return (
            <Field key={key} label={label} htmlFor={`setting-${key}`}>
              {original != null && typeof original === 'object' ? (
                <TextArea id={`setting-${key}`} rows={4} value={values[key] ?? ''}
                  onChange={(e) => setValues({ ...values, [key]: e.target.value })} />
              ) : (
                <TextInput id={`setting-${key}`}
                  type={typeof original === 'number' ? 'number' : 'text'}
                  value={values[key] ?? ''}
                  onChange={(e) => setValues({ ...values, [key]: e.target.value })} />
              )}
            </Field>
          );
        })}
      </div>
      <div>
        <Button type="submit" disabled={Boolean(busy)}>
          <i className="bi bi-save" aria-hidden="true" /> {busy === 'settings' ? 'Saving…' : 'Save settings'}
        </Button>
      </div>
    </form>
  );
}

function AdminTabContent({ tab, data, cache, busy, runMutation, reload, setNotice }) {
  const [staffForm, setStaffForm] = useState({ name: '', email: '', password: '', role: 'staff' });
  const [assignment, setAssignment] = useState({ staffId: '', studentId: '' });

  if (tab === 'overview' || tab === 'reports') {
    return (
      <div>
        <KpiGrid kpis={data.kpis} />
        {data.note && <p className="tw-text-sm tw-text-muted tw-mt-3">{data.note}</p>}
        <RawSections raw={data.raw} />
      </div>
    );
  }
  if (tab === 'students') {
    return (
      <GlassCard aria-label="Students">
        <h2 className="tw-font-display tw-text-xl tw-font-bold tw-mb-4">Students ({data.students.length})</h2>
        <PeopleTable people={data.students} emptyTitle="No students" emptyMessage="Students will appear here once enrolled." />
      </GlassCard>
    );
  }
  if (tab === 'staff') {
    const students = cache.students?.students || [];
    return (
      <div className="tw-grid tw-gap-4">
        <GlassCard aria-label="Staff members">
          <h2 className="tw-font-display tw-text-xl tw-font-bold tw-mb-4">Staff ({data.staff.length})</h2>
          <PeopleTable people={data.staff} emptyTitle="No staff yet" emptyMessage="Create the first staff account below." />
        </GlassCard>
        <div className="tw-grid tw-gap-4 lg:tw-grid-cols-2 tw-items-start">
          <GlassCard aria-label="Create staff account">
            <h2 className="tw-font-display tw-text-xl tw-font-bold tw-mb-4">Create staff</h2>
            <form className="tw-grid tw-gap-3"
              onSubmit={(e) => {
                e.preventDefault();
                if (!staffForm.name.trim() || !staffForm.email.trim()) {
                  setNotice({ tone: 'error', message: 'Staff name and email are required.' });
                  return;
                }
                runMutation('create-staff',
                  () => createAdminStaff(staffForm),
                  `Staff account for ${staffForm.name.trim()} created.`,
                  async () => { setStaffForm({ name: '', email: '', password: '', role: 'staff' }); await reload('staff'); });
              }}>
              <Field label="Name" htmlFor="staff-name">
                <TextInput id="staff-name" value={staffForm.name} required
                  onChange={(e) => setStaffForm({ ...staffForm, name: e.target.value })} />
              </Field>
              <Field label="Email" htmlFor="staff-email">
                <TextInput id="staff-email" type="email" value={staffForm.email} required
                  onChange={(e) => setStaffForm({ ...staffForm, email: e.target.value })} />
              </Field>
              <Field label="Temporary password" htmlFor="staff-password"
                hint="Leave blank if the API generates/invites instead.">
                <TextInput id="staff-password" type="password" value={staffForm.password} autoComplete="new-password"
                  onChange={(e) => setStaffForm({ ...staffForm, password: e.target.value })} />
              </Field>
              <Field label="Role" htmlFor="staff-role">
                <Select id="staff-role" value={staffForm.role}
                  onChange={(e) => setStaffForm({ ...staffForm, role: e.target.value })}>
                  <option value="staff">Staff</option>
                  <option value="faculty">Faculty</option>
                  <option value="college_admin">College admin</option>
                  <option value="admin">Admin</option>
                </Select>
              </Field>
              <div>
                <Button type="submit" disabled={Boolean(busy)}>
                  <i className="bi bi-person-plus" aria-hidden="true" /> {busy === 'create-staff' ? 'Creating…' : 'Create staff'}
                </Button>
              </div>
            </form>
          </GlassCard>

          <GlassCard aria-label="Assign staff to student">
            <h2 className="tw-font-display tw-text-xl tw-font-bold tw-mb-4">Assign staff to student</h2>
            <form className="tw-grid tw-gap-3"
              onSubmit={(e) => {
                e.preventDefault();
                if (!assignment.staffId || !assignment.studentId) {
                  setNotice({ tone: 'error', message: 'Choose both a staff member and a student.' });
                  return;
                }
                runMutation('assign-staff',
                  () => assignStaffToStudent(assignment),
                  'Staff member assigned to the student.',
                  async () => { setAssignment({ staffId: '', studentId: '' }); await reload('staff'); });
              }}>
              <Field label="Staff member" htmlFor="assign-staff">
                <Select id="assign-staff" value={assignment.staffId}
                  onChange={(e) => setAssignment({ ...assignment, staffId: e.target.value })}>
                  <option value="">Choose staff</option>
                  {data.staff.map((person) => <option key={person.id} value={person.id}>{person.name}</option>)}
                </Select>
              </Field>
              <Field label="Student" htmlFor="assign-student"
                hint={students.length ? undefined : 'Student list is still loading — use Refresh if it stays empty.'}>
                <Select id="assign-student" value={assignment.studentId}
                  onChange={(e) => setAssignment({ ...assignment, studentId: e.target.value })}>
                  <option value="">Choose student</option>
                  {students.map((person) => <option key={person.id} value={person.id}>{person.name}</option>)}
                </Select>
              </Field>
              <div>
                <Button type="submit" disabled={Boolean(busy)}>
                  <i className="bi bi-link-45deg" aria-hidden="true" /> {busy === 'assign-staff' ? 'Assigning…' : 'Assign'}
                </Button>
              </div>
            </form>
          </GlassCard>
        </div>
      </div>
    );
  }
  if (tab === 'curriculum') {
    return (
      <div className="tw-grid tw-gap-4">
        {data.modules.length === 0 ? (
          <GlassCard><EmptyState icon="bi-collection" title="No curriculum returned" message="Modules will appear here once seeded." /></GlassCard>
        ) : data.modules.map((module) => (
          <GlassCard key={module.id} aria-label={`Module ${module.title}`}>
            <p className="tw-flex tw-flex-wrap tw-items-center tw-gap-2 tw-mb-3">
              {module.code && <Chip icon="bi-collection">{module.code}</Chip>}
              <span className="tw-font-display tw-text-lg tw-font-bold">{module.title}</span>
              <StatusChip status={module.status} />
            </p>
            <CurriculumEditor item={module} kind="module" busy={busy}
              onSave={(item, form) => runMutation(`module-${item.id}`,
                () => updateAdminModule(item.id, form),
                `Module "${form.title}" saved.`,
                () => reload('curriculum'))} />
            {module.topics.length > 0 && (
              <div className="tw-grid tw-gap-3 tw-mt-4">
                <h3 className="tw-font-display tw-font-bold">Topics</h3>
                {module.topics.map((topic) => (
                  <div key={topic.id} className="tw-rounded-lasak tw-border tw-border-solid tw-border-outlineVariant tw-bg-containerLow tw-p-3">
                    <p className="tw-font-semibold tw-text-sm tw-mb-2">{topic.title}</p>
                    <CurriculumEditor item={topic} kind="topic" busy={busy}
                      onSave={(item, form) => runMutation(`topic-${item.id}`,
                        () => updateAdminTopic(item.id, form),
                        `Topic "${form.title}" saved.`,
                        () => reload('curriculum'))} />
                  </div>
                ))}
              </div>
            )}
          </GlassCard>
        ))}
      </div>
    );
  }
  if (tab === 'content') {
    return (
      <AdminContent data={data} busy={busy} runMutation={runMutation}
        reload={reload} setNotice={setNotice} />
    );
  }
  if (tab === 'badges') {
    return (
      <div className="tw-grid tw-gap-4 md:tw-grid-cols-2 tw-items-start">
        {data.badges.length === 0 ? (
          <GlassCard><EmptyState icon="bi-award" title="No badges returned" message="Badges will appear here once seeded." /></GlassCard>
        ) : data.badges.map((badge) => (
          <BadgeEditor key={badge.id} badge={badge} busy={busy}
            onSave={(item, form) => runMutation(`badge-${item.id}`,
              () => updateAdminBadge(item.id, form),
              `Badge "${form.title}" saved.`,
              () => reload('badges'))} />
        ))}
      </div>
    );
  }
  if (tab === 'settings') {
    return (
      <GlassCard aria-label="Settings">
        <h2 className="tw-font-display tw-text-xl tw-font-bold tw-mb-4">Settings</h2>
        <SettingsForm settings={data.settings} busy={busy}
          onSave={(parsed, parseError) => {
            if (parseError) {
              setNotice({ tone: 'error', message: parseError });
              return;
            }
            runMutation('settings',
              () => updateAdminSettings(parsed),
              'Settings saved.',
              () => reload('settings'));
          }} />
      </GlassCard>
    );
  }
  if (tab === 'audit') {
    return (
      <GlassCard aria-label="Audit log">
        <h2 className="tw-font-display tw-text-xl tw-font-bold tw-mb-4">Audit log ({data.entries.length})</h2>
        {data.entries.length === 0 ? (
          <EmptyState icon="bi-list-check" title="No audit entries" message="Admin actions will be recorded here." />
        ) : (
          <ScrollRegion label="Audit log table (scrollable)">
            <table className="tw-w-full tw-text-sm tw-min-w-[640px]">
              <thead>
                <tr className="tw-text-left tw-text-muted tw-border-b tw-border-solid tw-border-outlineVariant">
                  <th scope="col" className="tw-py-2 tw-pr-3 tw-font-semibold">When</th>
                  <th scope="col" className="tw-py-2 tw-pr-3 tw-font-semibold">Actor</th>
                  <th scope="col" className="tw-py-2 tw-pr-3 tw-font-semibold">Action</th>
                  <th scope="col" className="tw-py-2 tw-font-semibold">Detail</th>
                </tr>
              </thead>
              <tbody>
                {data.entries.map((entry) => (
                  <tr key={entry.id} className="tw-border-b tw-border-solid tw-border-outlineVariant/60">
                    <td className="tw-py-3 tw-pr-3 tw-text-muted">{entry.createdAt ? String(entry.createdAt) : '—'}</td>
                    <td className="tw-py-3 tw-pr-3 tw-font-semibold">{entry.actor}</td>
                    <td className="tw-py-3 tw-pr-3">{entry.action}</td>
                    <td className="tw-py-3 tw-text-muted">{entry.detail || '—'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </ScrollRegion>
        )}
      </GlassCard>
    );
  }
  return null;
}
