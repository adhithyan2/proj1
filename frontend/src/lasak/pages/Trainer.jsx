import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import AppShell from '../components/AppShell';
import {
  Button, Chip, DataSourceBadge, EmptyState, Field, GlassCard, LoadingSkeleton,
  Notice, Pagination, ProgressBar, ScrollRegion, Select, StatusChip, TextArea,
  TextInput,
} from '../components/primitives';
import { VideoEditForm } from '../components/VideoPlayer';
import {
  TRAINER_ACTIONS, TRAINER_EDITABLE_KEYS, TRAINER_STATUSES, TRAINER_TYPES,
  createTrainerAssignment, deleteTrainerAssignment, exportTrainerPack,
  getLessonVideo, getStoredRole, getTrainerAssignments,
  getTrainerItemVersions, getTrainerProgress, getTrainerQueue, importTrainerPack,
  isAdminRole, isTrainerRole, trainerItemAction, updateTrainerItem,
} from '../services/lasakApi';

// Trainer verification workspace (Increment 8): per-module verification
// progress, a filterable bulk review queue, side-by-side draft vs published
// detail with inline editing, verify/publish/reject/unpublish with a note,
// version history, content-pack export/import (dry-run first), and trainer
// module assignments. Demo fallback (no auth token) is labelled simulated
// and every mutation is disabled there with an explanation — success is
// never faked. Live errors (including 403 for non-trainers) are shown.

const PER_PAGE = 20;
const FIELD_LABELS = {
  title: 'Title', prompt: 'Prompt', body: 'Body', bodyMd: 'Body (markdown)',
  content: 'Content', instructions: 'Instructions', description: 'Description',
  concept: 'Concept', example: 'Worked example', explanation: 'Explanation',
  keyPoints: 'Key points (one per line)', passingScore: 'Passing score (%)',
  xpReward: 'XP reward', maxAttempts: 'Max attempts', points: 'Points',
  difficulty: 'Difficulty', skillCode: 'Skill code', videoUrl: 'Video URL',
};
const LONG_FIELDS = new Set(['body', 'bodyMd', 'content', 'instructions', 'description', 'concept', 'example', 'explanation', 'prompt', 'keyPoints']);
const ACTION_META = {
  verify: { label: 'Verify', icon: 'bi-patch-check' },
  publish: { label: 'Publish', icon: 'bi-globe' },
  reject: { label: 'Reject', icon: 'bi-x-circle' },
  unpublish: { label: 'Unpublish', icon: 'bi-eye-slash' },
};

const itemKey = (item) => `${item.type}:${item.id}`;
const formatWhen = (when) => {
  if (!when) return '';
  const date = new Date(when);
  return Number.isNaN(date.getTime()) ? String(when)
    : date.toLocaleDateString(undefined, { day: 'numeric', month: 'short', year: 'numeric' });
};

function ProgressDashboard({ progress, loading, error, onRetry }) {
  if (loading) return <LoadingSkeleton rows={1} label="Loading verification progress" />;
  if (error) {
    return (
      <div className="tw-grid tw-gap-3 tw-justify-items-start" role="alert">
        <Notice>Could not load verification progress: {error.message}</Notice>
        <Button variant="ghost" onClick={onRetry}>
          <i className="bi bi-arrow-clockwise" aria-hidden="true" /> Try again
        </Button>
      </div>
    );
  }
  const modules = progress?.modules || [];
  if (modules.length === 0) {
    return (
      <EmptyState icon="bi-clipboard-data" title="No verification progress yet"
        message="Per-module verification progress appears here once content exists to verify." />
    );
  }
  const totals = progress.totals || {
    total: modules.reduce((sum, m) => sum + (m.total || 0), 0),
    remaining: modules.reduce((sum, m) => sum + (m.remaining || 0), 0),
  };
  const overallPercent = totals.total > 0
    ? Math.round(((totals.total - (totals.remaining || 0)) / totals.total) * 100)
    : null;
  return (
    <div className="tw-grid tw-gap-4">
      <div className="tw-flex tw-flex-wrap tw-gap-2" aria-label="Overall verification summary">
        {overallPercent != null && (
          <Chip icon="bi-patch-check">{overallPercent}% verified or published overall</Chip>
        )}
        {totals.remaining != null && (
          <Chip icon="bi-hourglass-split" tone="tw-text-gold tw-border-gold">
            {totals.remaining} item{totals.remaining === 1 ? '' : 's'} remaining
          </Chip>
        )}
        {totals.total != null && <Chip icon="bi-collection">{totals.total} content items</Chip>}
      </div>
      <ul className="tw-grid tw-gap-3 md:tw-grid-cols-2" aria-label="Verification progress by module">
        {modules.map((m) => (
          <li key={m.id} className="tw-rounded-lasak tw-border tw-border-solid tw-border-outlineVariant tw-bg-containerLow tw-p-4">
            <p className="tw-flex tw-flex-wrap tw-items-baseline tw-gap-2 tw-mb-2">
              {m.code && <span className="tw-font-mono tw-text-xs tw-text-secondary">{m.code}</span>}
              <span className="tw-font-semibold tw-flex-1 tw-min-w-[160px]">{m.title}</span>
              {m.remaining != null && (
                <span className="tw-text-xs tw-text-muted">
                  <span className="tw-font-mono tw-tabular-nums">{m.remaining}</span> remaining
                </span>
              )}
            </p>
            {m.percentVerified != null ? (
              <ProgressBar percent={m.percentVerified}
                label={`${m.percentVerified}% verified`}
                ariaLabel={`${m.title}: ${m.percentVerified}% verified`}
                tone={m.percentVerified >= 100 ? 'tw-bg-success' : m.percentVerified >= 50 ? 'tw-bg-primary' : 'tw-bg-secondary'} />
            ) : (
              <p className="tw-text-sm tw-text-muted">Verification percentage not reported for this module.</p>
            )}
            <p className="tw-text-xs tw-text-muted tw-mt-2">
              {[
                m.total != null ? `${m.total} total` : null,
                m.draft != null ? `${m.draft} draft` : null,
                m.verified != null ? `${m.verified} verified` : null,
                m.published != null ? `${m.published} published` : null,
              ].filter(Boolean).join(' · ') || 'Counts not reported.'}
            </p>
          </li>
        ))}
      </ul>
    </div>
  );
}

function FieldBlock({ label, value, changed }) {
  return (
    <div className="tw-grid tw-gap-1">
      <p className="tw-text-xs tw-font-semibold tw-text-muted">
        {label}
        {changed && (
          <span className="tw-ml-2 tw-text-gold">
            <i className="bi bi-pencil" aria-hidden="true" /> changed in draft
          </span>
        )}
      </p>
      {value ? (
        <p className="tw-text-sm tw-whitespace-pre-wrap tw-break-words">{value}</p>
      ) : (
        <p className="tw-text-sm tw-text-muted tw-italic">— empty —</p>
      )}
    </div>
  );
}

function ItemDetail({
  item, simulated, busy, onAction, onSaveEdit, onVideoSaved,
}) {
  const [note, setNote] = useState('');
  const [edits, setEdits] = useState(item.draft || {});
  const [versionsState, setVersionsState] = useState({
    status: 'loading', versions: item.versions || [], error: null,
  });
  const [videoInitial, setVideoInitial] = useState(item.video || {});

  useEffect(() => {
    setNote('');
    setEdits(item.draft || {});
    let cancelled = false;
    setVersionsState({ status: 'loading', versions: item.versions || [], error: null });
    getTrainerItemVersions(item.type, item.id)
      .then((data) => {
        if (!cancelled) {
          setVersionsState({
            status: 'ready',
            versions: data.versions.length ? data.versions : (item.versions || []),
            error: null,
          });
        }
      })
      .catch((error) => {
        if (!cancelled) {
          setVersionsState({ status: 'error', versions: item.versions || [], error });
        }
      });
    setVideoInitial(item.video || {});
    if (item.type === 'lesson' && !simulated) {
      getLessonVideo(item.id)
        .then((data) => {
          if (!cancelled && !data.simulated) setVideoInitial(data.video);
        })
        .catch(() => { /* keep queue-item video fields */ });
    }
    return () => { cancelled = true; };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [item.type, item.id]);

  const fieldKeys = useMemo(() => {
    const keys = new Set([
      ...Object.keys(item.draft || {}),
      ...Object.keys(item.published || {}),
    ]);
    return [...keys];
  }, [item]);

  const demoNote = simulated
    ? 'Simulated demo preview — changes are not saved. Sign in as a trainer with live data to edit or verify.'
    : '';

  return (
    <div className="tw-grid tw-gap-5" aria-label={`Detail for ${item.title}`}>
      <div className="tw-flex tw-flex-wrap tw-items-center tw-gap-2">
        <h3 className="tw-font-display tw-text-lg tw-font-bold tw-flex-1 tw-min-w-[200px]">{item.title}</h3>
        <Chip icon="bi-tag">{item.type}</Chip>
        <StatusChip status={item.status} />
        {item.moduleCode && <Chip icon="bi-collection">{item.moduleCode}</Chip>}
      </div>
      <p className="tw-text-sm tw-text-muted">
        {[item.moduleTitle, item.topicTitle, item.assignedTo ? `Assigned to ${item.assignedTo}` : null,
          item.updatedAt ? `Updated ${formatWhen(item.updatedAt)}` : null]
          .filter(Boolean).join(' · ')}
      </p>
      {simulated && <Notice tone="info">{demoNote}</Notice>}

      <div className="tw-grid tw-gap-4 lg:tw-grid-cols-2">
        <section aria-label="Draft version"
          className="tw-rounded-lasak tw-border tw-border-solid tw-border-primary tw-bg-containerLow tw-p-4 tw-grid tw-gap-3 tw-content-start">
          <h4 className="tw-font-display tw-font-bold">
            <i className="bi bi-pencil-square tw-mr-1.5" aria-hidden="true" />Draft
          </h4>
          {fieldKeys.length === 0
            ? <p className="tw-text-sm tw-text-muted">No draft fields reported for this item.</p>
            : fieldKeys.map((key) => (
              <FieldBlock key={key} label={FIELD_LABELS[key] || key}
                value={item.draft?.[key]}
                changed={Boolean(item.published) && item.draft?.[key] !== item.published?.[key]} />
            ))}
        </section>
        <section aria-label="Published version"
          className="tw-rounded-lasak tw-border tw-border-solid tw-border-outlineVariant tw-bg-containerLow tw-p-4 tw-grid tw-gap-3 tw-content-start">
          <h4 className="tw-font-display tw-font-bold">
            <i className="bi bi-globe tw-mr-1.5" aria-hidden="true" />Published
          </h4>
          {!item.published
            ? (
              <p className="tw-text-sm tw-text-muted">
                Nothing published yet — learners cannot see this item until it is verified and published.
              </p>
            )
            : fieldKeys.map((key) => (
              <FieldBlock key={key} label={FIELD_LABELS[key] || key} value={item.published?.[key]} />
            ))}
        </section>
      </div>

      <form className="tw-grid tw-gap-3" aria-label="Edit draft fields"
        onSubmit={(e) => { e.preventDefault(); onSaveEdit(item, edits); }}>
        <h4 className="tw-font-display tw-font-bold">Edit draft</h4>
        {fieldKeys.filter((key) => TRAINER_EDITABLE_KEYS.includes(key)).length === 0 && (
          <p className="tw-text-sm tw-text-muted">No editable fields were reported for this item.</p>
        )}
        {fieldKeys.filter((key) => TRAINER_EDITABLE_KEYS.includes(key)).map((key) => {
          const id = `trainer-edit-${item.type}-${item.id}-${key}`;
          return (
            <Field key={key} label={FIELD_LABELS[key] || key} htmlFor={id}>
              {LONG_FIELDS.has(key) ? (
                <TextArea id={id} rows={key === 'title' ? 2 : 5} value={edits[key] ?? ''}
                  disabled={simulated || Boolean(busy)}
                  onChange={(e) => setEdits((current) => ({ ...current, [key]: e.target.value }))} />
              ) : (
                <TextInput id={id} value={edits[key] ?? ''}
                  disabled={simulated || Boolean(busy)}
                  onChange={(e) => setEdits((current) => ({ ...current, [key]: e.target.value }))} />
              )}
            </Field>
          );
        })}
        {fieldKeys.some((key) => TRAINER_EDITABLE_KEYS.includes(key)) && (
          <div>
            <Button type="submit" disabled={simulated || Boolean(busy)}
              aria-describedby={simulated ? 'trainer-demo-note' : undefined}>
              <i className={`bi ${busy === 'edit' ? 'bi-arrow-repeat tw-animate-spin' : 'bi-save'}`} aria-hidden="true" />
              {busy === 'edit' ? 'Saving…' : 'Save draft edits'}
            </Button>
          </div>
        )}
      </form>

      {item.type === 'lesson' && (
        <VideoEditForm lessonId={item.id} initial={videoInitial}
          disabled={simulated} disabledReason={demoNote}
          onSaved={(video) => onVideoSaved(item, video)} />
      )}

      <div className="tw-grid tw-gap-3">
        <h4 className="tw-font-display tw-font-bold">Verification decision</h4>
        <Field label="Note (required to reject)" htmlFor={`trainer-note-${item.type}-${item.id}`}
          hint="Recorded with the decision in the version history.">
          <TextArea id={`trainer-note-${item.type}-${item.id}`} rows={2} value={note}
            disabled={simulated || Boolean(busy)}
            onChange={(e) => setNote(e.target.value)}
            placeholder="What did you check, or what needs fixing?" />
        </Field>
        <div className="tw-flex tw-flex-wrap tw-gap-2" role="group" aria-label="Verification actions">
          {TRAINER_ACTIONS.map((action) => {
            const notAllowed = Array.isArray(item.allowedActions)
              && !item.allowedActions.includes(action);
            return (
            <Button key={action}
              variant={action === 'publish' ? 'primary' : 'ghost'}
              disabled={simulated || Boolean(busy) || notAllowed || (action === 'reject' && !note.trim())}
              title={notAllowed ? `${ACTION_META[action].label} is not available while this item is ${item.status}.` : undefined}
              aria-describedby={simulated ? 'trainer-demo-note' : undefined}
              aria-label={`${ACTION_META[action].label} ${item.title}${action === 'reject' && !note.trim() ? ' (add a note first)' : ''}`}
              onClick={() => onAction(item, action, note)}>
              <i className={`bi ${busy === action ? 'bi-arrow-repeat tw-animate-spin' : ACTION_META[action].icon}`} aria-hidden="true" />
              {busy === action ? 'Working…' : ACTION_META[action].label}
            </Button>
            );
          })}
        </div>
        {!simulated && !note.trim() && (
          <p className="tw-text-xs tw-text-muted">Reject needs a note so the author knows what to fix.</p>
        )}
      </div>

      <div className="tw-grid tw-gap-2">
        <h4 className="tw-font-display tw-font-bold">Version history</h4>
        {versionsState.status === 'loading' && versionsState.versions.length === 0 && (
          <p className="tw-text-sm tw-text-muted" role="status">Loading version history…</p>
        )}
        {versionsState.status === 'error' && versionsState.versions.length === 0 && (
          <Notice>Could not load version history: {versionsState.error?.message}</Notice>
        )}
        {versionsState.status !== 'loading' && versionsState.versions.length === 0
          && versionsState.status !== 'error' && (
          <p className="tw-text-sm tw-text-muted">No versions recorded yet for this item.</p>
        )}
        {versionsState.versions.length > 0 && (
          <ol className="tw-grid tw-gap-2" aria-label="Version history">
            {versionsState.versions.map((version) => (
              <li key={version.id}
                className="tw-rounded-lasak tw-border tw-border-solid tw-border-outlineVariant tw-bg-containerLow tw-px-3 tw-py-2 tw-text-sm">
                <span className="tw-font-semibold">
                  {version.version != null ? `v${version.version} · ` : ''}{version.action}
                </span>
                {version.actor && <span className="tw-text-muted"> by {version.actor}</span>}
                {version.createdAt && <span className="tw-text-muted"> · {formatWhen(version.createdAt)}</span>}
                {version.note && <span className="tw-block tw-text-muted tw-mt-0.5">{version.note}</span>}
              </li>
            ))}
          </ol>
        )}
      </div>
      {simulated && <span id="trainer-demo-note" className="tw-sr-only">{demoNote}</span>}
    </div>
  );
}

function ExportImportPanel({ modules, simulated, onImported }) {
  const [moduleId, setModuleId] = useState('');
  const [busy, setBusy] = useState(null);
  const [notice, setNotice] = useState(null);
  const [pack, setPack] = useState(null);
  const [packName, setPackName] = useState('');
  const [dryRunResult, setDryRunResult] = useState(null);
  const fileRef = useRef(null);

  const download = async (format) => {
    if (busy || simulated) return;
    setBusy(`export-${format}`);
    setNotice(null);
    try {
      const { blob, filename } = await exportTrainerPack({ moduleId, format });
      const url = URL.createObjectURL(blob);
      const anchor = document.createElement('a');
      anchor.href = url;
      anchor.download = filename || `lasak-content-pack${moduleId ? `-${moduleId}` : ''}.${format}`;
      document.body.appendChild(anchor);
      anchor.click();
      anchor.remove();
      URL.revokeObjectURL(url);
      setNotice({ tone: 'success', message: `Content pack exported as ${format.toUpperCase()}.` });
    } catch (error) {
      setNotice({ tone: 'error', message: `Export failed: ${error?.message || 'something went wrong.'}` });
    } finally {
      setBusy(null);
    }
  };

  const handleFile = async (event) => {
    const file = event.target.files?.[0];
    setDryRunResult(null);
    setPack(null);
    setPackName('');
    if (!file) return;
    try {
      const text = await file.text();
      const parsed = JSON.parse(text);
      if (!parsed || typeof parsed !== 'object') throw new Error('the file does not contain a JSON object');
      setPack(parsed);
      setPackName(file.name);
      setNotice({
        tone: 'info',
        message: simulated
          ? `Read ${file.name} locally (${Object.keys(parsed).length} top-level keys). Simulated demo preview — dry-run and import are disabled, nothing was sent.`
          : `Read ${file.name}. Run a dry-run preview before applying the import.`,
      });
    } catch (error) {
      setNotice({ tone: 'error', message: `Could not read that import file: ${error.message}. Choose a JSON content pack exported from LASAK.` });
    }
  };

  const runImport = async (dryRun) => {
    if (!pack || busy || simulated) return;
    setBusy(dryRun ? 'dry-run' : 'apply');
    setNotice(null);
    try {
      const result = await importTrainerPack(pack, { dryRun });
      if (dryRun) {
        setDryRunResult(result);
        setNotice({
          tone: result.errors.length ? 'error' : 'success',
          message: result.errors.length
            ? 'Dry-run found problems — fix them before applying.'
            : 'Dry-run preview ready. Review it, then apply the import.',
        });
      } else {
        setDryRunResult(result);
        setNotice({
          tone: result.errors.length ? 'error' : 'success',
          message: result.message || (result.errors.length
            ? 'Import applied with errors — see the details below.'
            : 'Import applied.'),
        });
        onImported?.();
      }
    } catch (error) {
      setNotice({ tone: 'error', message: `${dryRun ? 'Dry-run' : 'Import'} failed: ${error?.message || 'something went wrong.'}` });
    } finally {
      setBusy(null);
    }
  };

  const resultSummary = dryRunResult && [
    dryRunResult.created != null ? `${dryRunResult.created} to create` : null,
    dryRunResult.updated != null ? `${dryRunResult.updated} to update` : null,
    dryRunResult.skipped != null ? `${dryRunResult.skipped} skipped` : null,
  ].filter(Boolean).join(' · ');

  return (
    <div className="tw-grid tw-gap-5 lg:tw-grid-cols-2">
      <section aria-label="Export content pack" className="tw-grid tw-gap-3 tw-content-start">
        <h3 className="tw-font-display tw-font-bold">Export content pack</h3>
        <Field label="Module" htmlFor="trainer-export-module"
          hint="Leave as all modules for a full pack.">
          <Select id="trainer-export-module" value={moduleId} disabled={simulated}
            onChange={(e) => setModuleId(e.target.value)}>
            <option value="">All modules</option>
            {modules.map((m) => (
              <option key={m.id} value={m.moduleId ?? m.id}>
                {m.code ? `${m.code} · ` : ''}{m.title}
              </option>
            ))}
          </Select>
        </Field>
        <div className="tw-flex tw-flex-wrap tw-gap-2">
          <Button variant="ghost" disabled={simulated || Boolean(busy)} onClick={() => download('json')}>
            <i className="bi bi-filetype-json" aria-hidden="true" />
            {busy === 'export-json' ? 'Exporting…' : 'Download JSON'}
          </Button>
          <Button variant="ghost" disabled={simulated || Boolean(busy)} onClick={() => download('csv')}>
            <i className="bi bi-filetype-csv" aria-hidden="true" />
            {busy === 'export-csv' ? 'Exporting…' : 'Download CSV'}
          </Button>
        </div>
        {simulated && (
          <p className="tw-text-sm tw-text-muted">
            <i className="bi bi-flask tw-mr-1.5" aria-hidden="true" />
            Simulated demo preview — export is disabled so fixture data is never
            downloaded as if it were a real content pack.
          </p>
        )}
      </section>

      <section aria-label="Import content pack" className="tw-grid tw-gap-3 tw-content-start">
        <h3 className="tw-font-display tw-font-bold">Import content pack</h3>
        <Field label="Content pack file (JSON)" htmlFor="trainer-import-file"
          hint="Always dry-run first: the preview shows what would change before anything is applied.">
          <input ref={fileRef} id="trainer-import-file" type="file" accept=".json,application/json"
            onChange={handleFile}
            className="tw-w-full tw-min-h-[44px] tw-px-3 tw-py-2 tw-rounded-lasak tw-border tw-border-solid tw-border-outlineVariant tw-bg-containerLow tw-text-ink tw-text-sm" />
        </Field>
        {packName && <p className="tw-text-sm tw-text-muted">Selected: {packName}</p>}
        <div className="tw-flex tw-flex-wrap tw-gap-2">
          <Button variant="ghost" disabled={!pack || simulated || Boolean(busy)}
            onClick={() => runImport(true)}>
            <i className={`bi ${busy === 'dry-run' ? 'bi-arrow-repeat tw-animate-spin' : 'bi-eye'}`} aria-hidden="true" />
            {busy === 'dry-run' ? 'Checking…' : 'Dry-run preview'}
          </Button>
          <Button disabled={!pack || !dryRunResult?.dryRun || dryRunResult.errors.length > 0 || simulated || Boolean(busy)}
            aria-label="Apply import after dry-run preview"
            onClick={() => runImport(false)}>
            <i className={`bi ${busy === 'apply' ? 'bi-arrow-repeat tw-animate-spin' : 'bi-upload'}`} aria-hidden="true" />
            {busy === 'apply' ? 'Importing…' : 'Apply import'}
          </Button>
        </div>
        {!simulated && pack && !dryRunResult && (
          <p className="tw-text-xs tw-text-muted">Apply unlocks after a clean dry-run preview of this file.</p>
        )}
        {dryRunResult && (
          <div className="tw-rounded-lasak tw-border tw-border-solid tw-border-outlineVariant tw-bg-containerLow tw-p-3 tw-grid tw-gap-2"
            role="status" aria-label={dryRunResult.dryRun ? 'Dry-run preview result' : 'Import result'}>
            <p className="tw-text-sm tw-font-semibold">
              {dryRunResult.dryRun ? 'Dry-run preview' : 'Import result'}
              {resultSummary ? ` — ${resultSummary}` : ''}
            </p>
            {dryRunResult.message && <p className="tw-text-sm tw-text-muted">{dryRunResult.message}</p>}
            {dryRunResult.warnings.length > 0 && (
              <ul className="tw-grid tw-gap-1 tw-text-sm tw-text-gold" aria-label="Import warnings">
                {dryRunResult.warnings.map((warning, i) => <li key={i}>{warning}</li>)}
              </ul>
            )}
            {dryRunResult.errors.length > 0 && (
              <ul className="tw-grid tw-gap-1 tw-text-sm tw-text-error" aria-label="Import errors">
                {dryRunResult.errors.map((error, i) => <li key={i}>{error}</li>)}
              </ul>
            )}
          </div>
        )}
      </section>
      {notice && <div className="lg:tw-col-span-2"><Notice tone={notice.tone}>{notice.message}</Notice></div>}
    </div>
  );
}

function AssignmentsPanel({ modules, simulated, isAdmin }) {
  const [state, setState] = useState({ status: 'loading', assignments: [], error: null });
  const [form, setForm] = useState({ trainerId: '', moduleId: '' });
  const [busy, setBusy] = useState(null);
  const [notice, setNotice] = useState(null);

  const load = useCallback(() => {
    setState((current) => ({ ...current, status: 'loading', error: null }));
    getTrainerAssignments()
      .then((data) => setState({ status: 'ready', assignments: data.assignments, error: null }))
      .catch((error) => setState({ status: 'error', assignments: [], error }));
  }, []);

  useEffect(() => { load(); }, [load]);

  const assign = async (event) => {
    event.preventDefault();
    if (busy || simulated) return;
    setBusy('assign');
    setNotice(null);
    try {
      await createTrainerAssignment(form);
      setForm({ trainerId: '', moduleId: '' });
      setNotice({ tone: 'success', message: 'Trainer assigned to the module.' });
      load();
    } catch (error) {
      setNotice({ tone: 'error', message: `Could not assign trainer: ${error?.message || 'something went wrong.'}` });
    } finally {
      setBusy(null);
    }
  };

  const remove = async (assignment) => {
    if (busy || simulated) return;
    setBusy(`remove-${assignment.id}`);
    setNotice(null);
    try {
      await deleteTrainerAssignment(assignment.id);
      setNotice({ tone: 'success', message: 'Trainer assignment removed.' });
      load();
    } catch (error) {
      setNotice({ tone: 'error', message: `Could not remove assignment: ${error?.message || 'something went wrong.'}` });
    } finally {
      setBusy(null);
    }
  };

  return (
    <div className="tw-grid tw-gap-4">
      {state.status === 'loading' && <LoadingSkeleton rows={1} label="Loading trainer assignments" />}
      {state.status === 'error' && (
        <div className="tw-grid tw-gap-3 tw-justify-items-start" role="alert">
          <Notice>Could not load trainer assignments: {state.error?.message}</Notice>
          <Button variant="ghost" onClick={load}>
            <i className="bi bi-arrow-clockwise" aria-hidden="true" /> Try again
          </Button>
        </div>
      )}
      {state.status === 'ready' && state.assignments.length === 0 && (
        <EmptyState icon="bi-person-badge" title="No trainer assignments yet"
          message={isAdmin
            ? 'Assign a trainer to a module below so they own its verification queue.'
            : 'An admin has not assigned trainers to modules yet.'} />
      )}
      {state.assignments.length > 0 && (
        <ScrollRegion label="Trainer module assignments">
          <table className="tw-w-full tw-min-w-[560px] tw-text-sm">
            <thead>
              <tr className="tw-text-left tw-text-muted">
                <th scope="col" className="tw-py-2 tw-pr-3">Trainer</th>
                <th scope="col" className="tw-py-2 tw-pr-3">Module</th>
                {isAdmin && <th scope="col" className="tw-py-2">Action</th>}
              </tr>
            </thead>
            <tbody>
              {state.assignments.map((assignment) => (
                <tr key={assignment.id} className="tw-border-t tw-border-solid tw-border-outlineVariant">
                  <td className="tw-py-2.5 tw-pr-3">
                    <span className="tw-font-semibold">{assignment.trainerName || `Trainer ${assignment.trainerId ?? ''}`}</span>
                    {assignment.trainerEmail && (
                      <span className="tw-block tw-text-xs tw-text-muted">{assignment.trainerEmail}</span>
                    )}
                  </td>
                  <td className="tw-py-2.5 tw-pr-3">
                    {assignment.moduleCode && (
                      <span className="tw-font-mono tw-text-xs tw-text-secondary tw-mr-2">{assignment.moduleCode}</span>
                    )}
                    {assignment.moduleTitle || `Module ${assignment.moduleId ?? ''}`}
                  </td>
                  {isAdmin && (
                    <td className="tw-py-2.5">
                      <Button variant="ghost" disabled={simulated || Boolean(busy)}
                        aria-label={`Remove ${assignment.trainerName || 'trainer'} from ${assignment.moduleTitle || 'module'}`}
                        onClick={() => remove(assignment)}>
                        <i className="bi bi-person-dash" aria-hidden="true" />
                        {busy === `remove-${assignment.id}` ? 'Removing…' : 'Remove'}
                      </Button>
                    </td>
                  )}
                </tr>
              ))}
            </tbody>
          </table>
        </ScrollRegion>
      )}

      {isAdmin ? (
        <form className="tw-grid tw-gap-3 sm:tw-grid-cols-[1fr_1fr_auto] sm:tw-items-end"
          aria-label="Assign a trainer to a module" onSubmit={assign}>
          <Field label="Trainer user ID" htmlFor="trainer-assign-user"
            hint="The staff/trainer account ID from Admin → Staff.">
            <TextInput id="trainer-assign-user" value={form.trainerId} required
              disabled={simulated || Boolean(busy)}
              onChange={(e) => setForm((current) => ({ ...current, trainerId: e.target.value }))}
              placeholder="e.g. 12" />
          </Field>
          <Field label="Module" htmlFor="trainer-assign-module">
            <Select id="trainer-assign-module" value={form.moduleId} required
              disabled={simulated || Boolean(busy)}
              onChange={(e) => setForm((current) => ({ ...current, moduleId: e.target.value }))}>
              <option value="">Choose a module…</option>
              {modules.map((m) => (
                <option key={m.id} value={m.moduleId ?? m.id}>
                  {m.code ? `${m.code} · ` : ''}{m.title}
                </option>
              ))}
            </Select>
          </Field>
          <Button type="submit" disabled={simulated || Boolean(busy) || !form.trainerId || !form.moduleId}>
            <i className="bi bi-person-plus" aria-hidden="true" />
            {busy === 'assign' ? 'Assigning…' : 'Assign trainer'}
          </Button>
        </form>
      ) : (
        <p className="tw-text-sm tw-text-muted">
          Assignments are managed by an admin; your assigned modules shape the
          “Assigned to me” queue filter above.
        </p>
      )}
      {simulated && (
        <p className="tw-text-sm tw-text-muted">
          <i className="bi bi-flask tw-mr-1.5" aria-hidden="true" />
          Simulated demo preview — assignment changes are not saved.
        </p>
      )}
      {notice && <Notice tone={notice.tone}>{notice.message}</Notice>}
    </div>
  );
}

export default function Trainer() {
  const role = getStoredRole();
  const denied = Boolean(role) && !isTrainerRole(role);
  const isAdmin = isAdminRole(role) || !role;

  const [progressState, setProgressState] = useState({
    status: 'loading', data: null, error: null, simulated: false, fallbackReason: null,
  });
  const [filters, setFilters] = useState({ moduleId: '', status: '', type: '', q: '', mine: false });
  const [appliedFilters, setAppliedFilters] = useState(filters);
  const [page, setPage] = useState(1);
  const [queueState, setQueueState] = useState({
    status: 'loading', items: [], total: 0, error: null, simulated: false, fallbackReason: null,
  });
  const [selectedKey, setSelectedKey] = useState(null);
  const [checkedKeys, setCheckedKeys] = useState(new Set());
  const [busy, setBusy] = useState(null);
  const [notice, setNotice] = useState(null);
  const detailRef = useRef(null);

  const simulated = progressState.simulated || queueState.simulated;
  const modules = progressState.data?.modules || [];
  const selected = queueState.items.find((item) => itemKey(item) === selectedKey) || null;
  const pageCount = Math.max(1, Math.ceil(queueState.total / PER_PAGE));

  const loadProgress = useCallback(() => {
    setProgressState((current) => ({ ...current, status: 'loading', error: null }));
    getTrainerProgress()
      .then((data) => setProgressState({
        status: 'ready', data, error: null,
        simulated: Boolean(data.simulated), fallbackReason: data.fallbackReason || null,
      }))
      .catch((error) => setProgressState({
        status: 'error', data: null, error, simulated: false, fallbackReason: null,
      }));
  }, []);

  const loadQueue = useCallback(() => {
    setQueueState((current) => ({ ...current, status: 'loading', error: null }));
    getTrainerQueue({ ...appliedFilters, page, perPage: PER_PAGE })
      .then((data) => {
        setQueueState({
          status: 'ready', items: data.items, total: data.total, error: null,
          simulated: Boolean(data.simulated), fallbackReason: data.fallbackReason || null,
        });
        setCheckedKeys(new Set());
      })
      .catch((error) => setQueueState({
        status: 'error', items: [], total: 0, error, simulated: false, fallbackReason: null,
      }));
  }, [appliedFilters, page]);

  useEffect(() => { if (!denied) loadProgress(); }, [denied, loadProgress]);
  useEffect(() => { if (!denied) loadQueue(); }, [denied, loadQueue]);

  const refreshAll = useCallback(() => { loadProgress(); loadQueue(); }, [loadProgress, loadQueue]);

  const applyFilters = (event) => {
    event.preventDefault();
    setPage(1);
    setSelectedKey(null);
    setAppliedFilters({ ...filters, q: filters.q.trim() });
  };
  const clearFilters = () => {
    const cleared = { moduleId: '', status: '', type: '', q: '', mine: false };
    setFilters(cleared);
    setAppliedFilters(cleared);
    setPage(1);
    setSelectedKey(null);
  };

  const replaceItem = (updated) => {
    if (!updated) return;
    setQueueState((current) => ({
      ...current,
      items: current.items.map((item) => (itemKey(item) === itemKey(updated) ? updated : item)),
    }));
  };

  const handleAction = async (item, action, note) => {
    if (busy || simulated) return;
    setBusy(action);
    setNotice(null);
    try {
      const result = await trainerItemAction(item.type, item.id, { action, note });
      replaceItem(result.item);
      setNotice({
        tone: 'success',
        message: result.message || `${item.title} ${action === 'verify' ? 'verified' : action === 'publish' ? 'published' : action === 'reject' ? 'rejected' : 'unpublished'}.`,
      });
      refreshAll();
    } catch (error) {
      setNotice({ tone: 'error', message: `Could not ${action} this item: ${error?.message || 'something went wrong.'}` });
    } finally {
      setBusy(null);
    }
  };

  const handleSaveEdit = async (item, edits) => {
    if (busy || simulated) return;
    setBusy('edit');
    setNotice(null);
    try {
      const result = await updateTrainerItem(item.type, item.id, edits);
      replaceItem(result.item || { ...item, draft: edits, title: edits.title || item.title });
      setNotice({ tone: 'success', message: result.message || 'Draft edits saved.' });
      loadQueue();
    } catch (error) {
      setNotice({ tone: 'error', message: `Could not save edits: ${error?.message || 'something went wrong.'}` });
    } finally {
      setBusy(null);
    }
  };

  const handleBulk = async (action) => {
    const checked = queueState.items.filter((item) => checkedKeys.has(itemKey(item)));
    const targets = checked.filter((item) => !Array.isArray(item.allowedActions)
      || item.allowedActions.includes(action));
    const skipped = checked.length - targets.length;
    if (!checked.length || busy || simulated) return;
    if (!targets.length) {
      setNotice({
        tone: 'error',
        message: `None of the ${checked.length} selected items can be ${action === 'verify' ? 'verified' : 'published'} from their current status.`,
      });
      return;
    }
    setBusy(`bulk-${action}`);
    setNotice(null);
    let succeeded = 0;
    const failures = [];
    // Sequential on purpose: each decision is its own API call, and partial
    // failure must be reported exactly, never hidden behind a blanket success.
    for (const item of targets) {
      try {
        // eslint-disable-next-line no-await-in-loop
        await trainerItemAction(item.type, item.id, { action, note: '' });
        succeeded += 1;
      } catch (error) {
        failures.push(`${item.title}: ${error?.message || 'failed'}`);
      }
    }
    setBusy(null);
    setNotice({
      tone: failures.length ? 'error' : 'success',
      message: `${ACTION_META[action].label} applied to ${succeeded} of ${targets.length} eligible item${targets.length === 1 ? '' : 's'}.`
        + (skipped ? ` ${skipped} skipped (not eligible from current status).` : '')
        + (failures.length ? ` Failed — ${failures.join('; ')}` : ''),
    });
    refreshAll();
  };

  const toggleChecked = (item) => {
    setCheckedKeys((current) => {
      const next = new Set(current);
      const key = itemKey(item);
      if (next.has(key)) next.delete(key); else next.add(key);
      return next;
    });
  };
  const allChecked = queueState.items.length > 0
    && queueState.items.every((item) => checkedKeys.has(itemKey(item)));
  const toggleAll = () => {
    setCheckedKeys(allChecked ? new Set() : new Set(queueState.items.map(itemKey)));
  };

  const selectItem = (item) => {
    setSelectedKey(itemKey(item));
    // On narrow screens the detail sits below the queue; bring it into view.
    requestAnimationFrame(() => {
      detailRef.current?.scrollIntoView({ behavior: 'smooth', block: 'start' });
    });
  };

  if (denied) {
    return (
      <AppShell>
        <GlassCard className="tw-text-center tw-py-10" role="alert">
          <i className="bi bi-shield-lock tw-text-3xl tw-text-error" aria-hidden="true" />
          <h1 className="tw-font-display tw-font-semibold tw-text-lg tw-mt-2">Trainer workspace</h1>
          <p className="tw-text-sm tw-text-muted tw-mt-1 tw-mb-4">
            Your account role ({role}) cannot use trainer verification tools. If you
            should have trainer access, ask an admin to update your role.
          </p>
          <Button to="/dashboard" variant="ghost">
            <i className="bi bi-arrow-left" aria-hidden="true" /> Back to Dashboard
          </Button>
        </GlassCard>
      </AppShell>
    );
  }

  return (
    <AppShell>
      <div className="tw-flex tw-flex-wrap tw-items-start tw-gap-3 tw-mb-6">
        <div className="tw-flex-1 tw-min-w-[220px]">
          <p className="tw-font-mono tw-text-xs tw-text-secondary">LASAK EDU · Content quality</p>
          <h1 className="tw-font-display tw-text-3xl sm:tw-text-4xl tw-font-bold tw-mt-1">
            Trainer Verification
          </h1>
          <p className="tw-text-muted tw-mt-2">
            Review draft content module by module: edit, verify, publish — or reject
            with a note. Learners only see published content.
          </p>
        </div>
        <DataSourceBadge simulated={simulated}
          fallbackReason={progressState.fallbackReason || queueState.fallbackReason} />
      </div>

      {simulated && (
        <div className="tw-mb-4">
          <Notice tone="info">
            Simulated demo preview — you are seeing fixture data because no live
            trainer session is available. Editing, verification, export/import and
            assignment changes are disabled and nothing is saved.
          </Notice>
        </div>
      )}
      {notice && <div className="tw-mb-4"><Notice tone={notice.tone}>{notice.message}</Notice></div>}

      <GlassCard aria-label="Verification progress" className="tw-mb-4">
        <h2 className="tw-font-display tw-text-xl tw-font-bold tw-mb-4">Verification Progress</h2>
        <ProgressDashboard progress={progressState.data}
          loading={progressState.status === 'loading'}
          error={progressState.error} onRetry={loadProgress} />
      </GlassCard>

      <GlassCard aria-label="Verification queue" className="tw-mb-4">
        <h2 className="tw-font-display tw-text-xl tw-font-bold tw-mb-4">Review Queue</h2>
        <form className="tw-grid tw-gap-3 sm:tw-grid-cols-2 lg:tw-grid-cols-4 tw-mb-4"
          aria-label="Filter the review queue" onSubmit={applyFilters}>
          <Field label="Module" htmlFor="trainer-filter-module">
            <Select id="trainer-filter-module" value={filters.moduleId}
              onChange={(e) => setFilters((f) => ({ ...f, moduleId: e.target.value }))}>
              <option value="">All modules</option>
              {modules.map((m) => (
                <option key={m.id} value={m.moduleId ?? m.id}>
                  {m.code ? `${m.code} · ` : ''}{m.title}
                </option>
              ))}
            </Select>
          </Field>
          <Field label="Status" htmlFor="trainer-filter-status">
            <Select id="trainer-filter-status" value={filters.status}
              onChange={(e) => setFilters((f) => ({ ...f, status: e.target.value }))}>
              <option value="">All statuses</option>
              {TRAINER_STATUSES.map((status) => (
                <option key={status} value={status}>{status.replace(/_/g, ' ')}</option>
              ))}
            </Select>
          </Field>
          <Field label="Type" htmlFor="trainer-filter-type">
            <Select id="trainer-filter-type" value={filters.type}
              onChange={(e) => setFilters((f) => ({ ...f, type: e.target.value }))}>
              <option value="">All types</option>
              {TRAINER_TYPES.map((type) => (
                <option key={type} value={type}>{type}</option>
              ))}
            </Select>
          </Field>
          <Field label="Search" htmlFor="trainer-filter-q">
            <TextInput id="trainer-filter-q" type="search" value={filters.q}
              onChange={(e) => setFilters((f) => ({ ...f, q: e.target.value }))}
              placeholder="Title or topic…" />
          </Field>
          <div className="tw-flex tw-flex-wrap tw-items-center tw-gap-3 sm:tw-col-span-2 lg:tw-col-span-4">
            <label htmlFor="trainer-filter-mine"
              className="tw-inline-flex tw-items-center tw-gap-2 tw-min-h-[44px] tw-text-sm tw-font-semibold">
              <input id="trainer-filter-mine" type="checkbox" checked={filters.mine}
                onChange={(e) => setFilters((f) => ({ ...f, mine: e.target.checked }))}
                className="tw-w-5 tw-h-5" />
              Assigned to me
            </label>
            <Button type="submit">
              <i className="bi bi-funnel" aria-hidden="true" /> Apply filters
            </Button>
            <Button variant="ghost" onClick={clearFilters}>Clear filters</Button>
          </div>
        </form>

        {checkedKeys.size > 0 && (
          <div className="tw-flex tw-flex-wrap tw-items-center tw-gap-2 tw-mb-3"
            role="group" aria-label="Bulk actions for selected items">
            <span className="tw-text-sm tw-font-semibold" role="status">
              {checkedKeys.size} selected
            </span>
            <Button variant="ghost" disabled={simulated || Boolean(busy)}
              onClick={() => handleBulk('verify')}>
              <i className="bi bi-patch-check" aria-hidden="true" />
              {busy === 'bulk-verify' ? 'Verifying…' : 'Verify selected'}
            </Button>
            <Button variant="ghost" disabled={simulated || Boolean(busy)}
              onClick={() => handleBulk('publish')}>
              <i className="bi bi-globe" aria-hidden="true" />
              {busy === 'bulk-publish' ? 'Publishing…' : 'Publish selected'}
            </Button>
            {simulated && (
              <span className="tw-text-xs tw-text-muted">Disabled in simulated demo preview.</span>
            )}
          </div>
        )}

        {queueState.status === 'loading' ? (
          <LoadingSkeleton rows={2} label="Loading review queue" />
        ) : queueState.status === 'error' ? (
          <div className="tw-grid tw-gap-3 tw-justify-items-start" role="alert">
            <Notice>Could not load the review queue: {queueState.error?.message}</Notice>
            <Button variant="ghost" onClick={loadQueue}>
              <i className="bi bi-arrow-clockwise" aria-hidden="true" /> Try again
            </Button>
          </div>
        ) : queueState.items.length === 0 ? (
          <EmptyState icon="bi-check2-all" title="Queue is clear"
            message="No content matches these filters. Try clearing them, or enjoy the verified curriculum." />
        ) : (
          <>
            <ScrollRegion label="Content items awaiting review">
              <table className="tw-w-full tw-min-w-[720px] tw-text-sm">
                <thead>
                  <tr className="tw-text-left tw-text-muted">
                    <th scope="col" className="tw-py-2 tw-pr-2">
                      <input type="checkbox" checked={allChecked} onChange={toggleAll}
                        aria-label="Select all items on this page" className="tw-w-5 tw-h-5" />
                    </th>
                    <th scope="col" className="tw-py-2 tw-pr-3">Item</th>
                    <th scope="col" className="tw-py-2 tw-pr-3">Type</th>
                    <th scope="col" className="tw-py-2 tw-pr-3">Status</th>
                    <th scope="col" className="tw-py-2 tw-pr-3">Module</th>
                    <th scope="col" className="tw-py-2 tw-pr-3">Assigned</th>
                    <th scope="col" className="tw-py-2">Review</th>
                  </tr>
                </thead>
                <tbody>
                  {queueState.items.map((item) => (
                    <tr key={itemKey(item)}
                      className={`tw-border-t tw-border-solid tw-border-outlineVariant ${selectedKey === itemKey(item) ? 'tw-bg-container' : ''}`}>
                      <td className="tw-py-2.5 tw-pr-2">
                        <input type="checkbox" checked={checkedKeys.has(itemKey(item))}
                          onChange={() => toggleChecked(item)}
                          aria-label={`Select ${item.title} for bulk actions`}
                          className="tw-w-5 tw-h-5" />
                      </td>
                      <td className="tw-py-2.5 tw-pr-3">
                        <span className="tw-font-semibold">{item.title}</span>
                        {item.topicTitle && (
                          <span className="tw-block tw-text-xs tw-text-muted">{item.topicTitle}</span>
                        )}
                      </td>
                      <td className="tw-py-2.5 tw-pr-3">{item.type}</td>
                      <td className="tw-py-2.5 tw-pr-3"><StatusChip status={item.status} /></td>
                      <td className="tw-py-2.5 tw-pr-3">
                        {item.moduleCode && (
                          <span className="tw-font-mono tw-text-xs tw-text-secondary tw-mr-1.5">{item.moduleCode}</span>
                        )}
                        {item.moduleTitle || '—'}
                      </td>
                      <td className="tw-py-2.5 tw-pr-3">
                        {item.assignedTo || '—'}
                        {item.assignedToMe && <span className="tw-block tw-text-xs tw-text-primary">You</span>}
                      </td>
                      <td className="tw-py-2.5">
                        <Button variant={selectedKey === itemKey(item) ? 'primary' : 'ghost'}
                          aria-label={`Review ${item.title}`}
                          aria-pressed={selectedKey === itemKey(item)}
                          onClick={() => selectItem(item)}>
                          <i className="bi bi-eye" aria-hidden="true" /> Review
                        </Button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </ScrollRegion>
            <Pagination page={page} pageCount={pageCount} total={queueState.total}
              pageSize={PER_PAGE} label="Review queue pages"
              onPage={(next) => { setPage(next); setSelectedKey(null); }} />
          </>
        )}
      </GlassCard>

      <div ref={detailRef} className="tw-scroll-mt-32">
        <GlassCard aria-label="Selected item detail" className="tw-mb-4">
          <h2 className="tw-font-display tw-text-xl tw-font-bold tw-mb-4">Item Detail</h2>
          {selected ? (
            <ItemDetail item={selected} simulated={simulated} busy={busy}
              onAction={handleAction} onSaveEdit={handleSaveEdit}
              onVideoSaved={(item, video) => {
                replaceItem({ ...item, video });
                setNotice({ tone: 'success', message: `Video saved for ${item.title}.` });
              }} />
          ) : (
            <EmptyState icon="bi-eye" title="No item selected"
              message="Choose Review on a queue item to compare its draft against the published version, edit fields, and record a verification decision." />
          )}
        </GlassCard>
      </div>

      <GlassCard aria-label="Content pack export and import" className="tw-mb-4">
        <h2 className="tw-font-display tw-text-xl tw-font-bold tw-mb-4">Content Packs</h2>
        <ExportImportPanel modules={modules} simulated={simulated} onImported={refreshAll} />
      </GlassCard>

      <GlassCard aria-label="Trainer module assignments">
        <h2 className="tw-font-display tw-text-xl tw-font-bold tw-mb-4">Trainer Assignments</h2>
        <AssignmentsPanel modules={modules} simulated={simulated} isAdmin={isAdmin} />
      </GlassCard>
    </AppShell>
  );
}
