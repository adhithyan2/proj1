import React, { useCallback, useEffect, useMemo, useState } from 'react';
import {
  Button, Chip, DataSourceBadge, EmptyState, Field, GlassCard, LoadingSkeleton,
  Notice, Pagination, ProgressBar, ScrollRegion, Select, StatusChip, TextArea,
  TextInput, handleTabListKeyDown, paginate,
} from '../components/primitives';
import {
  CONTENT_KINDS, createAdminLesson, createAdminQuestion, deleteAdminLesson,
  deleteAdminQuestion, getAdminContentCompleteness, getAdminContentReviewQueue,
  updateAdminActivity, updateAdminLesson, updateAdminQuestion, updateAdminRubric,
  verifyAdminContent,
} from '../services/lasakApi';

// Increment 5 admin Content tab: lessons + questions editors (list,
// create/edit, status/content_status, delete with confirm), simulation
// rubric passing-score editor, and a small activity-settings patch form.
// Mutations go through Admin's runMutation, which blocks demo-preview saves.

const STATUS_OPTIONS = ['draft', 'published', 'archived'];
const CONTENT_STATUS_OPTIONS = ['draft', 'in_review', 'published', 'archived'];

function StatusSelect({ id, label, value, options, onChange }) {
  return (
    <Field label={label} htmlFor={id}>
      <Select id={id} value={value} onChange={(e) => onChange(e.target.value)}>
        {options.map((option) => (
          <option key={option} value={option}>{option.replace(/_/g, ' ')}</option>
        ))}
        {!options.includes(value) && value && <option value={value}>{value}</option>}
      </Select>
    </Field>
  );
}

const emptyLesson = {
  title: '', topicId: '', kind: 'learn', status: 'draft',
  contentStatus: 'draft', bodyMd: '', videoUrl: '',
};

export function isValidVideoUrl(value) {
  const url = String(value || '').trim();
  if (!url) return true;
  try {
    return new URL(url).protocol === 'https:';
  } catch {
    return false;
  }
}

function LessonForm({ initial, busyKey, busy, submitLabel, onSubmit, onCancel }) {
  const [form, setForm] = useState(initial);
  const [videoError, setVideoError] = useState('');
  useEffect(() => { setForm(initial); setVideoError(''); }, [initial]);
  const prefix = `lesson-form-${initial.id || 'new'}`;
  const set = (key) => (value) => setForm((f) => ({ ...f, [key]: value }));
  const videoInvalid = Boolean(form.videoUrl?.trim()) && !isValidVideoUrl(form.videoUrl);
  return (
    <form className="tw-grid tw-gap-3" aria-label={submitLabel} noValidate
      onSubmit={(e) => {
        e.preventDefault();
        if (videoInvalid) {
          setVideoError('Video URL must be a valid https:// URL (http:// and other schemes are not accepted).');
          document.getElementById(`${prefix}-video`)?.focus();
          return;
        }
        setVideoError('');
        onSubmit({ ...form, videoUrl: form.videoUrl?.trim() || '' });
      }}>
      <div className="tw-grid tw-gap-3 sm:tw-grid-cols-2">
        <Field label="Title" htmlFor={`${prefix}-title`}>
          <TextInput id={`${prefix}-title`} value={form.title} required
            onChange={(e) => set('title')(e.target.value)} />
        </Field>
        <Field label="Topic ID" htmlFor={`${prefix}-topic`} hint="Topic this lesson belongs to.">
          <TextInput id={`${prefix}-topic`} value={form.topicId ?? ''}
            onChange={(e) => set('topicId')(e.target.value)} />
        </Field>
        <Field label="Kind" htmlFor={`${prefix}-kind`}>
          <Select id={`${prefix}-kind`} value={form.kind} onChange={(e) => set('kind')(e.target.value)}>
            {['learn', 'watch', 'explore', 'practice', 'challenge'].map((kind) => (
              <option key={kind} value={kind}>{kind}</option>
            ))}
            {!['learn', 'watch', 'explore', 'practice', 'challenge'].includes(form.kind) && (
              <option value={form.kind}>{form.kind}</option>
            )}
          </Select>
        </Field>
        <Field label="Video URL (optional)" htmlFor={`${prefix}-video`}
          hint="https:// only — e.g. https://www.youtube.com/watch?v=…">
          <TextInput id={`${prefix}-video`} type="url" inputMode="url" value={form.videoUrl || ''}
            aria-invalid={videoInvalid || undefined}
            aria-describedby={videoError ? `${prefix}-video-error` : undefined}
            onChange={(e) => { set('videoUrl')(e.target.value); setVideoError(''); }}
            placeholder="https://…" />
          {videoError && (
            <p id={`${prefix}-video-error`} role="alert" className="tw-text-xs tw-font-semibold tw-text-error">
              {videoError}
            </p>
          )}
        </Field>
        <StatusSelect id={`${prefix}-status`} label="Status" value={form.status}
          options={STATUS_OPTIONS} onChange={set('status')} />
        <StatusSelect id={`${prefix}-content-status`} label="Content status" value={form.contentStatus}
          options={CONTENT_STATUS_OPTIONS} onChange={set('contentStatus')} />
      </div>
      <Field label="Body (markdown)" htmlFor={`${prefix}-body`}>
        <TextArea id={`${prefix}-body`} rows={6} value={form.bodyMd || ''}
          onChange={(e) => set('bodyMd')(e.target.value)}
          placeholder="Lesson content in markdown…" />
      </Field>
      <div className="tw-flex tw-flex-wrap tw-gap-2">
        <Button type="submit" disabled={Boolean(busy)}>
          <i className="bi bi-save" aria-hidden="true" />
          {busy === busyKey ? 'Saving…' : submitLabel}
        </Button>
        {onCancel && (
          <Button variant="ghost" disabled={Boolean(busy)} onClick={onCancel}>Cancel</Button>
        )}
      </div>
    </form>
  );
}

const optionsToText = (options) => (options || [])
  .map((option) => `${option.id} | ${option.label}`).join('\n');
const textToOptions = (text) => text.split('\n').map((line) => line.trim()).filter(Boolean)
  .map((line, i) => {
    const [maybeId, ...rest] = line.split('|').map((part) => part.trim());
    return rest.length
      ? { id: maybeId || String.fromCharCode(97 + i), label: rest.join(' | ') }
      : { id: String.fromCharCode(97 + i), label: maybeId };
  });

const emptyQuestion = {
  prompt: '', type: 'mcq', activityId: '', topicId: '', points: 1,
  status: 'draft', contentStatus: 'draft', optionsText: '', correctAnswer: '', explanation: '',
};

function QuestionForm({ initial, busyKey, busy, submitLabel, onSubmit, onCancel }) {
  const [form, setForm] = useState(initial);
  useEffect(() => { setForm(initial); }, [initial]);
  const prefix = `question-form-${initial.id || 'new'}`;
  const set = (key) => (value) => setForm((f) => ({ ...f, [key]: value }));
  const parsedOptions = textToOptions(form.optionsText || '');
  return (
    <form className="tw-grid tw-gap-3" aria-label={submitLabel}
      onSubmit={(e) => {
        e.preventDefault();
        onSubmit({ ...form, options: parsedOptions });
      }}>
      <Field label="Prompt" htmlFor={`${prefix}-prompt`}>
        <TextArea id={`${prefix}-prompt`} rows={3} value={form.prompt} required
          onChange={(e) => set('prompt')(e.target.value)} />
      </Field>
      <div className="tw-grid tw-gap-3 sm:tw-grid-cols-2 lg:tw-grid-cols-3">
        <Field label="Type" htmlFor={`${prefix}-type`}>
          <Select id={`${prefix}-type`} value={form.type} onChange={(e) => set('type')(e.target.value)}>
            {['mcq', 'multi', 'scenario', 'matching', 'ordering', 'numeric', 'text'].map((type) => (
              <option key={type} value={type}>{type}</option>
            ))}
            {!['mcq', 'multi', 'scenario', 'matching', 'ordering', 'numeric', 'text'].includes(form.type) && (
              <option value={form.type}>{form.type}</option>
            )}
          </Select>
        </Field>
        <Field label="Activity ID" htmlFor={`${prefix}-activity`}>
          <TextInput id={`${prefix}-activity`} value={form.activityId ?? ''}
            onChange={(e) => set('activityId')(e.target.value)} />
        </Field>
        <Field label="Topic ID" htmlFor={`${prefix}-topic`}>
          <TextInput id={`${prefix}-topic`} value={form.topicId ?? ''}
            onChange={(e) => set('topicId')(e.target.value)} />
        </Field>
        <Field label="Points" htmlFor={`${prefix}-points`}>
          <TextInput id={`${prefix}-points`} type="number" min="0" step="any" value={form.points}
            onChange={(e) => set('points')(e.target.value)} />
        </Field>
        <StatusSelect id={`${prefix}-status`} label="Status" value={form.status}
          options={STATUS_OPTIONS} onChange={set('status')} />
        <StatusSelect id={`${prefix}-content-status`} label="Content status" value={form.contentStatus}
          options={CONTENT_STATUS_OPTIONS} onChange={set('contentStatus')} />
      </div>
      <Field label="Options (one per line: id | label)" htmlFor={`${prefix}-options`}
        hint="Example: a | Broad match. Lines without an id get a, b, c…">
        <TextArea id={`${prefix}-options`} rows={4} value={form.optionsText || ''}
          onChange={(e) => set('optionsText')(e.target.value)}
          placeholder={'a | First option\nb | Second option'} />
      </Field>
      <div className="tw-grid tw-gap-3 sm:tw-grid-cols-2">
        <Field label="Correct answer (option id)" htmlFor={`${prefix}-answer`}
          hint={parsedOptions.length ? `Option ids: ${parsedOptions.map((o) => o.id).join(', ')}` : undefined}>
          <TextInput id={`${prefix}-answer`} value={form.correctAnswer ?? ''}
            onChange={(e) => set('correctAnswer')(e.target.value)} placeholder="e.g. b" />
        </Field>
        <Field label="Explanation (optional)" htmlFor={`${prefix}-explanation`}>
          <TextInput id={`${prefix}-explanation`} value={form.explanation || ''}
            onChange={(e) => set('explanation')(e.target.value)} />
        </Field>
      </div>
      <div className="tw-flex tw-flex-wrap tw-gap-2">
        <Button type="submit" disabled={Boolean(busy)}>
          <i className="bi bi-save" aria-hidden="true" />
          {busy === busyKey ? 'Saving…' : submitLabel}
        </Button>
        {onCancel && (
          <Button variant="ghost" disabled={Boolean(busy)} onClick={onCancel}>Cancel</Button>
        )}
      </div>
    </form>
  );
}

function RubricEditor({ rubric, busy, onSave }) {
  const [passingScore, setPassingScore] = useState(rubric.passingScore ?? '');
  useEffect(() => { setPassingScore(rubric.passingScore ?? ''); }, [rubric]);
  return (
    <form className="tw-rounded-lasak tw-border tw-border-solid tw-border-outlineVariant tw-bg-containerLow tw-p-4 tw-grid tw-gap-3"
      aria-label={`Rubric for ${rubric.title}`}
      onSubmit={(e) => { e.preventDefault(); onSave(rubric, passingScore); }}>
      <p className="tw-flex tw-flex-wrap tw-items-center tw-gap-2">
        <span className="tw-font-display tw-font-bold tw-flex-1">{rubric.title}</span>
        <Chip icon="bi-joystick">{rubric.slug}</Chip>
        {rubric.unavailable && <Chip icon="bi-exclamation-circle" tone="tw-text-gold tw-border-gold">Not returned by API</Chip>}
      </p>
      {rubric.criteria?.length > 0 && (
        <ul className="tw-grid tw-gap-1">
          {rubric.criteria.map((criterion) => (
            <li key={criterion.key} className="tw-text-xs tw-text-muted">
              {criterion.label}
              {criterion.weight != null ? ` · weight ${criterion.weight}` : ''}
              {criterion.maxScore != null ? ` · max ${criterion.maxScore}` : ''}
            </li>
          ))}
        </ul>
      )}
      <Field label="Passing score %" htmlFor={`rubric-${rubric.slug}-passing`}>
        <TextInput id={`rubric-${rubric.slug}-passing`} type="number" min="0" max="100"
          value={passingScore} required
          onChange={(e) => setPassingScore(e.target.value)} placeholder="e.g. 70" />
      </Field>
      <div>
        <Button type="submit" variant="ghost" disabled={Boolean(busy)}>
          <i className="bi bi-save" aria-hidden="true" />
          {busy === `rubric-${rubric.slug}` ? 'Saving…' : 'Save passing score'}
        </Button>
      </div>
    </form>
  );
}

function ActivitySettingsForm({ busy, runMutation, setNotice }) {
  const [form, setForm] = useState({
    activityId: '', title: '', passingScore: '', xpReward: '',
    status: 'published', contentStatus: 'published',
  });
  const set = (key) => (value) => setForm((f) => ({ ...f, [key]: value }));
  return (
    <form className="tw-grid tw-gap-3" aria-label="Activity settings"
      onSubmit={(e) => {
        e.preventDefault();
        if (!form.activityId.trim()) {
          setNotice({ tone: 'error', message: 'Enter an activity ID to patch its settings.' });
          return;
        }
        runMutation(`activity-${form.activityId}`,
          () => updateAdminActivity(form.activityId.trim(), form),
          `Activity ${form.activityId.trim()} saved.`);
      }}>
      <div className="tw-grid tw-gap-3 sm:tw-grid-cols-2 lg:tw-grid-cols-3">
        <Field label="Activity ID" htmlFor="activity-settings-id">
          <TextInput id="activity-settings-id" value={form.activityId} required
            onChange={(e) => set('activityId')(e.target.value)} />
        </Field>
        <Field label="Title (optional)" htmlFor="activity-settings-title">
          <TextInput id="activity-settings-title" value={form.title}
            onChange={(e) => set('title')(e.target.value)} />
        </Field>
        <Field label="Passing score %" htmlFor="activity-settings-passing">
          <TextInput id="activity-settings-passing" type="number" min="0" max="100"
            value={form.passingScore} onChange={(e) => set('passingScore')(e.target.value)} />
        </Field>
        <Field label="XP reward" htmlFor="activity-settings-xp">
          <TextInput id="activity-settings-xp" type="number" min="0"
            value={form.xpReward} onChange={(e) => set('xpReward')(e.target.value)} />
        </Field>
        <StatusSelect id="activity-settings-status" label="Status" value={form.status}
          options={STATUS_OPTIONS} onChange={set('status')} />
        <StatusSelect id="activity-settings-content-status" label="Content status"
          value={form.contentStatus} options={CONTENT_STATUS_OPTIONS}
          onChange={set('contentStatus')} />
      </div>
      <div>
        <Button type="submit" variant="ghost" disabled={Boolean(busy)}>
          <i className="bi bi-save" aria-hidden="true" />
          {busy.startsWith('activity-') ? 'Saving…' : 'Save activity settings'}
        </Button>
      </div>
    </form>
  );
}

// --- Increment 6: content completeness + verification review queue ---------
const COMPLETENESS_COLUMNS = [
  ['topics', 'Topics'], ['lessons', 'Lessons'], ['questions', 'Questions'],
  ['assignments', 'Assignments'], ['simulations', 'Simulations'], ['boss', 'Boss'],
];
const REVIEW_STATUS_OPTIONS = ['draft', 'verified', 'published', 'archived', 'all'];

const countCell = (counts) => {
  if (!counts || counts.total == null) return '—';
  const parts = [];
  if (counts.draft != null) parts.push(`${counts.draft} draft`);
  if (counts.verified != null) parts.push(`${counts.verified} verified`);
  if (counts.published != null) parts.push(`${counts.published} published`);
  return parts.length ? `${counts.total} (${parts.join(' · ')})` : String(counts.total);
};

function CompletenessTable({ modules, totals }) {
  if (!modules.length) {
    return (
      <EmptyState icon="bi-clipboard-data" title="No completeness data returned"
        message="Per-module content counts will appear here once the API publishes them." />
    );
  }
  const rows = totals ? [...modules, totals] : modules;
  return (
    <ScrollRegion label="Content completeness by module (scrollable table)">
      <table className="tw-w-full tw-text-sm tw-min-w-[760px]">
        <caption className="tw-text-left tw-text-xs tw-text-muted tw-pb-2">
          Content per module: total with draft / verified / published breakdown.
          % verified counts verified + published items.
        </caption>
        <thead>
          <tr className="tw-text-left tw-text-muted tw-border-b tw-border-solid tw-border-outlineVariant">
            <th scope="col" className="tw-py-2 tw-pr-3 tw-font-semibold">Module</th>
            {COMPLETENESS_COLUMNS.map(([, label]) => (
              <th key={label} scope="col" className="tw-py-2 tw-pr-3 tw-font-semibold">{label}</th>
            ))}
            <th scope="col" className="tw-py-2 tw-font-semibold tw-min-w-[140px]">% verified</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((module) => (
            <tr key={module.id}
              className={`tw-border-b tw-border-solid tw-border-outlineVariant/60 ${module.id === 'totals' ? 'tw-font-semibold' : ''}`}>
              <th scope="row" className="tw-py-3 tw-pr-3 tw-text-left tw-font-semibold">
                {module.code ? `${module.code} · ` : ''}{module.title}
              </th>
              {COMPLETENESS_COLUMNS.map(([key]) => (
                <td key={key} className="tw-py-3 tw-pr-3 tw-text-muted">{countCell(module.counts[key])}</td>
              ))}
              <td className="tw-py-3">
                {module.percentVerified == null
                  ? <span className="tw-text-muted">—</span>
                  : <ProgressBar percent={module.percentVerified} label="Verified" ariaLabel={`${module.title} percent verified`} />}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </ScrollRegion>
  );
}

function ReviewQueueItem({ item, busy, disabled, onAction }) {
  const [note, setNote] = useState('');
  const key = `${item.kind}-${item.id}`;
  // Backend state machine: draft -verify-> verified -publish-> published;
  // published -unpublish-> verified; verified/published/archived -reject-> draft.
  const allowed = {
    draft: ['verify'],
    verified: ['publish', 'reject'],
    published: ['unpublish', 'reject'],
    archived: ['reject'],
  }[item.contentStatus] || ['verify', 'reject', 'publish'];
  const allActions = [
    ['verify', 'Verify', 'bi-patch-check'],
    ['publish', 'Publish', 'bi-globe'],
    ['unpublish', 'Unpublish', 'bi-eye-slash'],
    ['reject', 'Reject', 'bi-x-circle'],
  ];
  const actions = allActions.filter(([action]) => allowed.includes(action));
  return (
    <div className="tw-rounded-lasak tw-border tw-border-solid tw-border-outlineVariant tw-bg-containerLow tw-p-4 tw-grid tw-gap-3">
      <p className="tw-flex tw-flex-wrap tw-items-center tw-gap-2">
        <span className="tw-font-semibold tw-flex-1 tw-min-w-[180px]">{item.title}</span>
        <Chip icon="bi-collection">{item.kind}</Chip>
        {(item.moduleCode || item.moduleTitle) && (
          <Chip icon="bi-diagram-3">{[item.moduleCode, item.moduleTitle].filter(Boolean).join(' · ')}</Chip>
        )}
        <StatusChip status={item.status} />
        {item.contentStatus && item.contentStatus !== item.status && (
          <Chip icon="bi-file-earmark-text">{String(item.contentStatus).replace(/_/g, ' ')}</Chip>
        )}
      </p>
      {item.note && <p className="tw-text-xs tw-text-muted">Last review note: {item.note}</p>}
      <Field label={`Review note for “${item.title}” (optional)`} htmlFor={`review-note-${key}`}>
        <TextInput id={`review-note-${key}`} value={note}
          onChange={(e) => setNote(e.target.value)}
          placeholder="Why this decision? Shown in the audit trail." />
      </Field>
      <div className="tw-flex tw-flex-wrap tw-gap-2">
        {actions.map(([action, label, icon]) => (
          <Button key={action} variant={action === 'verify' ? 'primary' : 'ghost'}
            disabled={disabled || Boolean(busy)}
            aria-label={`${label} ${item.kind} “${item.title}”`}
            onClick={() => onAction(item, action, note.trim())}>
            <i className={`bi ${icon}`} aria-hidden="true" />
            {busy === `${key}-${action}` ? 'Saving…' : label}
          </Button>
        ))}
      </div>
    </div>
  );
}

function ContentVerification({ setNotice }) {
  const [completeness, setCompleteness] = useState(null);
  const [queue, setQueue] = useState(null);
  const [errors, setErrors] = useState({});
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState('');
  const [kindFilter, setKindFilter] = useState('');
  const [statusFilter, setStatusFilter] = useState('draft');
  const [queueSearch, setQueueSearch] = useState('');
  const [queuePage, setQueuePage] = useState(1);
  const [moduleFilter, setModuleFilter] = useState('');

  const load = useCallback(async (kind = kindFilter, status = statusFilter) => {
    setLoading(true);
    const [completenessResult, queueResult] = await Promise.allSettled([
      getAdminContentCompleteness(),
      getAdminContentReviewQueue({ kind, status }),
    ]);
    if (completenessResult.status === 'fulfilled') setCompleteness(completenessResult.value);
    if (queueResult.status === 'fulfilled') setQueue(queueResult.value);
    setErrors({
      completeness: completenessResult.status === 'rejected' ? completenessResult.reason : null,
      queue: queueResult.status === 'rejected' ? queueResult.reason : null,
    });
    setLoading(false);
  }, [kindFilter, statusFilter]);

  useEffect(() => { load('', 'draft'); }, []); // eslint-disable-line react-hooks/exhaustive-deps

  const simulated = Boolean(completeness?.simulated || queue?.simulated);
  const filteredModules = useMemo(() => {
    const modules = completeness?.modules || [];
    const q = moduleFilter.trim().toLowerCase();
    return q
      ? modules.filter((m) => `${m.code || ''} ${m.title}`.toLowerCase().includes(q))
      : modules;
  }, [completeness, moduleFilter]);
  const filteredQueueItems = useMemo(() => {
    const items = queue?.items || [];
    const q = queueSearch.trim().toLowerCase();
    return q
      ? items.filter((item) => `${item.title} ${item.kind} ${item.moduleCode || ''} ${item.moduleTitle || ''}`
        .toLowerCase().includes(q))
      : items;
  }, [queue, queueSearch]);
  const queuePagination = paginate(filteredQueueItems, queuePage, 10);

  const applyFilters = (kind, status) => {
    setKindFilter(kind);
    setStatusFilter(status);
    setQueuePage(1);
    load(kind, status);
  };

  const handleAction = async (item, action, note) => {
    if (simulated) {
      setNotice({
        tone: 'error',
        message: 'Demo preview: nothing was saved. Sign in as an admin with live data to verify content.',
      });
      return;
    }
    if (action === 'reject' && !note) {
      setNotice({ tone: 'error', message: 'A review note is required when rejecting content — add one above the buttons.' });
      return;
    }
    if (action === 'reject' && !window.confirm(`Reject ${item.kind} “${item.title}”? It will go back to draft for revision.`)) return;
    setBusy(`${item.kind}-${item.id}-${action}`);
    setNotice(null);
    try {
      const result = await verifyAdminContent(item.kind, item.id, { action, note });
      setNotice({
        tone: 'success',
        message: result.message || `${item.kind} “${item.title}” ${{ verify: 'verified', reject: 'rejected (back to draft)', publish: 'published', unpublish: 'unpublished (back to verified)' }[action] || action}.`,
      });
      await load();
    } catch (error) {
      setNotice({ tone: 'error', message: `Could not ${action} content: ${error?.message || 'something went wrong.'}` });
    } finally {
      setBusy('');
    }
  };

  const sectionError = (error, label) => (
    <div role="alert" className="tw-grid tw-gap-3 tw-justify-items-start">
      <Notice tone="error">
        {label} could not be loaded{error?.status ? ` (${error.status})` : ''}: {error?.message || 'something went wrong.'}
      </Notice>
      <Button variant="ghost" onClick={() => load()}>
        <i className="bi bi-arrow-clockwise" aria-hidden="true" /> Try again
      </Button>
    </div>
  );

  return (
    <>
      <GlassCard aria-label="Content completeness">
        <div className="tw-flex tw-flex-wrap tw-items-center tw-gap-3 tw-mb-1">
          <h2 className="tw-font-display tw-text-xl tw-font-bold tw-flex-1">Content completeness</h2>
          {completeness && (
            <DataSourceBadge simulated={Boolean(completeness.simulated)}
              fallbackReason={completeness.fallbackReason} />
          )}
          <Button variant="ghost" disabled={loading} onClick={() => load()}>
            <i className={`bi bi-arrow-clockwise ${loading ? 'tw-animate-spin' : ''}`} aria-hidden="true" />
            {loading ? 'Refreshing…' : 'Refresh'}
          </Button>
        </div>
        <p className="tw-text-sm tw-text-muted tw-mb-4">
          How much of each module is drafted, verified, and published. Seeded content
          stays draft until a trainer verifies it here.
        </p>
        <div className="tw-max-w-sm tw-mb-4">
          <Field label="Filter modules" htmlFor="completeness-module-filter">
            <TextInput id="completeness-module-filter" type="search" value={moduleFilter}
              onChange={(e) => setModuleFilter(e.target.value)}
              placeholder="Module code or title…" />
          </Field>
        </div>
        {loading && !completeness
          ? <LoadingSkeleton rows={2} label="Loading content completeness" />
          : errors.completeness
            ? sectionError(errors.completeness, 'Completeness')
            : filteredModules.length === 0 && (completeness?.modules?.length || 0) > 0
              ? (
                <EmptyState icon="bi-search" title="No modules match"
                  message={`No module matches “${moduleFilter}”. Clear the filter to see all modules.`} />
              )
              : (
                <CompletenessTable modules={filteredModules}
                  totals={moduleFilter ? null : completeness?.totals} />
              )}
      </GlassCard>

      <GlassCard aria-label="Content review queue">
        <div className="tw-flex tw-flex-wrap tw-items-center tw-gap-3 tw-mb-1">
          <h2 className="tw-font-display tw-text-xl tw-font-bold tw-flex-1">
            Review queue{queue ? ` (${queue.total})` : ''}
          </h2>
          {queue && (
            <DataSourceBadge simulated={Boolean(queue.simulated)} fallbackReason={queue.fallbackReason} />
          )}
        </div>
        <p className="tw-text-sm tw-text-muted tw-mb-4">
          Verify, reject, or publish content items. Decisions are saved through the API
          {simulated ? ' — in this demo preview they are blocked, never faked.' : '.'}
        </p>
        <div className="tw-grid tw-gap-3 sm:tw-grid-cols-2 lg:tw-grid-cols-3 tw-mb-4">
          <Field label="Search queue" htmlFor="review-queue-search">
            <TextInput id="review-queue-search" type="search" value={queueSearch}
              onChange={(e) => { setQueueSearch(e.target.value); setQueuePage(1); }}
              placeholder="Title, kind, module…" />
          </Field>
          <Field label="Kind" htmlFor="review-kind-filter">
            <Select id="review-kind-filter" value={kindFilter}
              onChange={(e) => applyFilters(e.target.value, statusFilter)}>
              <option value="">All kinds</option>
              {CONTENT_KINDS.map((kind) => <option key={kind} value={kind}>{kind}</option>)}
            </Select>
          </Field>
          <Field label="Status" htmlFor="review-status-filter">
            <Select id="review-status-filter" value={statusFilter}
              onChange={(e) => applyFilters(kindFilter, e.target.value)}>
              {REVIEW_STATUS_OPTIONS.map((status) => (
                <option key={status} value={status}>
                  {status === 'all' ? 'All statuses' : status.replace(/_/g, ' ')}
                </option>
              ))}
            </Select>
          </Field>
        </div>
        {loading && !queue
          ? <LoadingSkeleton rows={2} label="Loading review queue" />
          : errors.queue
            ? sectionError(errors.queue, 'Review queue')
            : filteredQueueItems.length === 0
              ? (
                <EmptyState icon="bi-patch-check" title="Nothing awaiting review"
                  message="No content matches these filters. Try clearing the search, kind or status filters." />
              )
              : (
                <>
                  <div className="tw-grid tw-gap-3">
                    {queuePagination.pageItems.map((item) => (
                      <ReviewQueueItem key={`${item.kind}-${item.id}`} item={item}
                        busy={busy} disabled={loading} onAction={handleAction} />
                    ))}
                  </div>
                  <Pagination page={queuePagination.page} pageCount={queuePagination.pageCount}
                    total={filteredQueueItems.length} pageSize={10}
                    onPage={setQueuePage} label="Review queue pages" />
                </>
              )}
      </GlassCard>
    </>
  );
}

const CONTENT_SUBTABS = [
  { key: 'overview', label: 'Completeness & review', icon: 'bi-clipboard-data' },
  { key: 'lessons', label: 'Lessons', icon: 'bi-journal-text' },
  { key: 'questions', label: 'Questions', icon: 'bi-question-circle' },
  { key: 'settings', label: 'Rubrics & activities', icon: 'bi-sliders' },
];
const PAGE_SIZE = 10;

export default function AdminContent({ data, busy, runMutation, reload, setNotice }) {
  // Sub-tabs keep this tab short: completeness/review, lessons, questions and
  // rubric/activity settings render one section at a time (overview first,
  // matching the previous landing view).
  const [subTab, setSubTab] = useState('overview');
  const [lessonFilter, setLessonFilter] = useState('');
  const [lessonStatus, setLessonStatus] = useState('');
  const [lessonPage, setLessonPage] = useState(1);
  const [questionFilter, setQuestionFilter] = useState('');
  const [questionStatus, setQuestionStatus] = useState('');
  const [questionPage, setQuestionPage] = useState(1);
  const [editingLessonId, setEditingLessonId] = useState(null);
  const [editingQuestionId, setEditingQuestionId] = useState(null);
  const [creatingLesson, setCreatingLesson] = useState(false);
  const [creatingQuestion, setCreatingQuestion] = useState(false);

  const lessons = (data.lessons || []).filter((lesson) => (
    (!lessonFilter || `${lesson.title} ${lesson.topicId || ''} ${lesson.kind} ${lesson.status} ${lesson.contentStatus}`
      .toLowerCase().includes(lessonFilter.toLowerCase()))
    && (!lessonStatus || lesson.status === lessonStatus || lesson.contentStatus === lessonStatus)
  ));
  const questions = (data.questions || []).filter((question) => (
    (!questionFilter || `${question.prompt} ${question.activityId || ''} ${question.type} ${question.status} ${question.contentStatus}`
      .toLowerCase().includes(questionFilter.toLowerCase()))
    && (!questionStatus || question.status === questionStatus || question.contentStatus === questionStatus)
  ));
  const lessonPagination = paginate(lessons, lessonPage, PAGE_SIZE);
  const questionPagination = paginate(questions, questionPage, PAGE_SIZE);

  const confirmDelete = (label, action, success) => {
    if (!window.confirm(`Delete ${label}? This cannot be undone.`)) return;
    runMutation(`delete-${label}`, action, success, () => reload('content'));
  };

  return (
    <div className="tw-grid tw-gap-4">
      <div role="tablist" aria-label="Content sections" onKeyDown={handleTabListKeyDown}
        className="lasak-nav-scroll tw-flex tw-flex-nowrap tw-gap-2">
        {CONTENT_SUBTABS.map((item) => (
          <button key={item.key} type="button" role="tab"
            id={`admin-content-tab-${item.key}`}
            aria-controls={`admin-content-panel-${item.key}`}
            aria-selected={subTab === item.key}
            tabIndex={subTab === item.key ? 0 : -1}
            onClick={() => setSubTab(item.key)}
            className={`tw-min-h-[44px] tw-shrink-0 tw-whitespace-nowrap tw-px-4 tw-rounded-full tw-border tw-border-solid tw-text-sm tw-font-semibold ${subTab === item.key ? 'tw-bg-primaryContainer tw-text-white tw-border-primary' : 'tw-border-outlineVariant tw-text-muted hover:tw-text-ink hover:tw-border-primary'}`}>
            <i className={`bi ${item.icon} tw-mr-1.5`} aria-hidden="true" />{item.label}
            {item.key === 'lessons' && data.lessons ? ` (${data.lessons.length})` : ''}
            {item.key === 'questions' && data.questions ? ` (${data.questions.length})` : ''}
          </button>
        ))}
      </div>

      {subTab === 'overview' && (
        <div role="tabpanel" id="admin-content-panel-overview"
          aria-labelledby="admin-content-tab-overview" className="tw-grid tw-gap-4">
          <ContentVerification setNotice={setNotice} />
        </div>
      )}

      {subTab === 'lessons' && (
      <div role="tabpanel" id="admin-content-panel-lessons" aria-labelledby="admin-content-tab-lessons">
      <GlassCard aria-label="Lessons editor">
        <div className="tw-flex tw-flex-wrap tw-items-center tw-gap-3 tw-mb-4">
          <h2 className="tw-font-display tw-text-xl tw-font-bold tw-flex-1">
            Lessons ({data.lessons?.length || 0})
          </h2>
          <div className="tw-min-w-[200px] tw-flex-1 sm:tw-flex-none">
            <Field label="Search lessons" htmlFor="lesson-filter">
              <TextInput id="lesson-filter" type="search" value={lessonFilter}
                onChange={(e) => { setLessonFilter(e.target.value); setLessonPage(1); }}
                placeholder="Title, topic, kind…" />
            </Field>
          </div>
          <div className="tw-min-w-[160px]">
            <Field label="Status" htmlFor="lesson-status-filter">
              <Select id="lesson-status-filter" value={lessonStatus}
                onChange={(e) => { setLessonStatus(e.target.value); setLessonPage(1); }}>
                <option value="">All statuses</option>
                {[...new Set([...STATUS_OPTIONS, ...CONTENT_STATUS_OPTIONS])].map((status) => (
                  <option key={status} value={status}>{status.replace(/_/g, ' ')}</option>
                ))}
              </Select>
            </Field>
          </div>
          <Button variant="ghost" onClick={() => setCreatingLesson((v) => !v)}>
            <i className="bi bi-plus-circle" aria-hidden="true" /> New lesson
          </Button>
        </div>
        {creatingLesson && (
          <div className="tw-rounded-lasak tw-border tw-border-solid tw-border-primary tw-bg-containerLow tw-p-4 tw-mb-4">
            <h3 className="tw-font-display tw-font-bold tw-mb-3">Create lesson</h3>
            <LessonForm initial={emptyLesson} busy={busy} busyKey="create-lesson"
              submitLabel="Create lesson" onCancel={() => setCreatingLesson(false)}
              onSubmit={(form) => runMutation('create-lesson',
                () => createAdminLesson(form),
                `Lesson “${form.title}” created.`,
                async () => { setCreatingLesson(false); await reload('content'); })} />
          </div>
        )}
        {lessons.length === 0 ? (
          <EmptyState icon="bi-journal-text" title="No lessons found"
            message={(data.lessons?.length || 0) > 0
              ? 'No lessons match the current search/status filters. Clear them to see everything.'
              : 'Lessons returned by the API will appear here; create the first one above.'} />
        ) : (
          <div className="tw-grid tw-gap-3">
            {lessonPagination.pageItems.map((lesson) => (
              <div key={lesson.id}
                className="tw-rounded-lasak tw-border tw-border-solid tw-border-outlineVariant tw-bg-containerLow tw-p-4">
                <p className="tw-flex tw-flex-wrap tw-items-center tw-gap-2">
                  <span className="tw-font-semibold tw-flex-1">{lesson.title}</span>
                  <Chip icon="bi-journal-text">{lesson.kind}</Chip>
                  {lesson.topicId != null && <Chip icon="bi-collection">Topic {lesson.topicId}</Chip>}
                  <StatusChip status={lesson.status} />
                  <Chip icon="bi-file-earmark-text">{String(lesson.contentStatus).replace(/_/g, ' ')}</Chip>
                </p>
                {editingLessonId === lesson.id ? (
                  <div className="tw-mt-3">
                    <LessonForm initial={lesson} busy={busy} busyKey={`lesson-${lesson.id}`}
                      submitLabel="Save lesson" onCancel={() => setEditingLessonId(null)}
                      onSubmit={(form) => runMutation(`lesson-${lesson.id}`,
                        () => updateAdminLesson(lesson.id, form),
                        `Lesson “${form.title}” saved.`,
                        async () => { setEditingLessonId(null); await reload('content'); })} />
                  </div>
                ) : (
                  <div className="tw-flex tw-flex-wrap tw-gap-2 tw-mt-3">
                    <Button variant="ghost" disabled={Boolean(busy)}
                      onClick={() => setEditingLessonId(lesson.id)}>
                      <i className="bi bi-pencil" aria-hidden="true" /> Edit
                    </Button>
                    <Button variant="ghost" disabled={Boolean(busy)}
                      onClick={() => confirmDelete(`lesson “${lesson.title}”`,
                        () => deleteAdminLesson(lesson.id),
                        `Lesson “${lesson.title}” deleted.`)}>
                      <i className="bi bi-trash" aria-hidden="true" /> Delete
                    </Button>
                  </div>
                )}
              </div>
            ))}
          </div>
        )}
        <Pagination page={lessonPagination.page} pageCount={lessonPagination.pageCount}
          total={lessons.length} pageSize={PAGE_SIZE} onPage={setLessonPage}
          label="Lessons pages" />
      </GlassCard>
      </div>
      )}

      {subTab === 'questions' && (
      <div role="tabpanel" id="admin-content-panel-questions" aria-labelledby="admin-content-tab-questions">
      <GlassCard aria-label="Questions editor">
        <div className="tw-flex tw-flex-wrap tw-items-center tw-gap-3 tw-mb-4">
          <h2 className="tw-font-display tw-text-xl tw-font-bold tw-flex-1">
            Questions ({data.questions?.length || 0})
          </h2>
          <div className="tw-min-w-[200px] tw-flex-1 sm:tw-flex-none">
            <Field label="Search questions" htmlFor="question-filter">
              <TextInput id="question-filter" type="search" value={questionFilter}
                onChange={(e) => { setQuestionFilter(e.target.value); setQuestionPage(1); }}
                placeholder="Prompt, activity, type…" />
            </Field>
          </div>
          <div className="tw-min-w-[160px]">
            <Field label="Status" htmlFor="question-status-filter">
              <Select id="question-status-filter" value={questionStatus}
                onChange={(e) => { setQuestionStatus(e.target.value); setQuestionPage(1); }}>
                <option value="">All statuses</option>
                {[...new Set([...STATUS_OPTIONS, ...CONTENT_STATUS_OPTIONS])].map((status) => (
                  <option key={status} value={status}>{status.replace(/_/g, ' ')}</option>
                ))}
              </Select>
            </Field>
          </div>
          <Button variant="ghost" onClick={() => setCreatingQuestion((v) => !v)}>
            <i className="bi bi-plus-circle" aria-hidden="true" /> New question
          </Button>
        </div>
        {creatingQuestion && (
          <div className="tw-rounded-lasak tw-border tw-border-solid tw-border-primary tw-bg-containerLow tw-p-4 tw-mb-4">
            <h3 className="tw-font-display tw-font-bold tw-mb-3">Create question</h3>
            <QuestionForm initial={emptyQuestion} busy={busy} busyKey="create-question"
              submitLabel="Create question" onCancel={() => setCreatingQuestion(false)}
              onSubmit={(form) => runMutation('create-question',
                () => createAdminQuestion(form),
                'Question created.',
                async () => { setCreatingQuestion(false); await reload('content'); })} />
          </div>
        )}
        {questions.length === 0 ? (
          <EmptyState icon="bi-question-circle" title="No questions found"
            message={(data.questions?.length || 0) > 0
              ? 'No questions match the current search/status filters. Clear them to see everything.'
              : 'Questions returned by the API will appear here; create the first one above.'} />
        ) : (
          <div className="tw-grid tw-gap-3">
            {questionPagination.pageItems.map((question) => (
              <div key={question.id}
                className="tw-rounded-lasak tw-border tw-border-solid tw-border-outlineVariant tw-bg-containerLow tw-p-4">
                <p className="tw-flex tw-flex-wrap tw-items-center tw-gap-2">
                  <span className="tw-font-semibold tw-flex-1">{question.prompt || '(no prompt)'}</span>
                  <Chip icon="bi-question-circle">{question.type}</Chip>
                  <Chip icon="bi-stars">{question.points} pt</Chip>
                  <StatusChip status={question.status} />
                  <Chip icon="bi-file-earmark-text">{String(question.contentStatus).replace(/_/g, ' ')}</Chip>
                </p>
                {question.options?.length > 0 && (
                  <ul className="tw-grid tw-gap-0.5 tw-mt-2">
                    {question.options.map((option) => (
                      <li key={option.id} className="tw-text-xs tw-text-muted">
                        <span className="tw-font-mono tw-font-semibold">{option.id}</span> — {option.label}
                        {String(question.correctAnswer) === String(option.id) ? ' ✓ correct' : ''}
                      </li>
                    ))}
                  </ul>
                )}
                {editingQuestionId === question.id ? (
                  <div className="tw-mt-3">
                    <QuestionForm
                      initial={{ ...question, optionsText: optionsToText(question.options) }}
                      busy={busy} busyKey={`question-${question.id}`}
                      submitLabel="Save question" onCancel={() => setEditingQuestionId(null)}
                      onSubmit={(form) => runMutation(`question-${question.id}`,
                        () => updateAdminQuestion(question.id, form),
                        'Question saved.',
                        async () => { setEditingQuestionId(null); await reload('content'); })} />
                  </div>
                ) : (
                  <div className="tw-flex tw-flex-wrap tw-gap-2 tw-mt-3">
                    <Button variant="ghost" disabled={Boolean(busy)}
                      onClick={() => setEditingQuestionId(question.id)}>
                      <i className="bi bi-pencil" aria-hidden="true" /> Edit
                    </Button>
                    <Button variant="ghost" disabled={Boolean(busy)}
                      onClick={() => confirmDelete(`question “${(question.prompt || question.id).slice(0, 60)}”`,
                        () => deleteAdminQuestion(question.id),
                        'Question deleted.')}>
                      <i className="bi bi-trash" aria-hidden="true" /> Delete
                    </Button>
                  </div>
                )}
              </div>
            ))}
          </div>
        )}
        <Pagination page={questionPagination.page} pageCount={questionPagination.pageCount}
          total={questions.length} pageSize={PAGE_SIZE} onPage={setQuestionPage}
          label="Questions pages" />
      </GlassCard>
      </div>
      )}

      {subTab === 'settings' && (
      <div role="tabpanel" id="admin-content-panel-settings"
        aria-labelledby="admin-content-tab-settings" className="tw-grid tw-gap-4">
      <GlassCard aria-label="Simulation rubrics">
        <h2 className="tw-font-display tw-text-xl tw-font-bold tw-mb-1">Simulation rubrics</h2>
        <p className="tw-text-sm tw-text-muted tw-mb-4">
          Passing score per simulation. Criteria weights are shown when the API returns them.
        </p>
        {!data.rubrics?.length ? (
          <EmptyState icon="bi-clipboard-check" title="No rubrics returned"
            message="Rubrics will appear here once the API publishes them." />
        ) : (
          <div className="tw-grid tw-gap-4 md:tw-grid-cols-2 xl:tw-grid-cols-3 tw-items-start">
            {data.rubrics.map((rubric) => (
              <RubricEditor key={rubric.slug} rubric={rubric} busy={busy}
                onSave={(item, passingScore) => {
                  if (passingScore === '' || Number(passingScore) < 0 || Number(passingScore) > 100) {
                    setNotice({ tone: 'error', message: `Passing score for ${item.title} must be between 0 and 100.` });
                    return;
                  }
                  runMutation(`rubric-${item.slug}`,
                    () => updateAdminRubric(item.slug, { passingScore }),
                    `${item.title} passing score saved (${passingScore}%).`,
                    () => reload('content'));
                }} />
            ))}
          </div>
        )}
      </GlassCard>

      <GlassCard aria-label="Activity settings">
        <h2 className="tw-font-display tw-text-xl tw-font-bold tw-mb-1">Activity settings</h2>
        <p className="tw-text-sm tw-text-muted tw-mb-4">
          Patch a practice/challenge activity by ID (passing score, XP, status).
        </p>
        <ActivitySettingsForm busy={busy} runMutation={runMutation} setNotice={setNotice} />
      </GlassCard>
      </div>
      )}
    </div>
  );
}
