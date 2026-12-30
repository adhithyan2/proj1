import React, { useEffect, useState } from 'react';
import AppShell from '../components/AppShell';
import {
  Button, Chip, DataSourceBadge, EmptyState, ErrorState, Field, GlassCard,
  LoadingSkeleton, Notice, ProgressBar, Select, StatCard, StatusChip, TextArea, TextInput,
} from '../components/primitives';
import { useLasakData } from '../hooks/useLasakData';
import {
  getCapstone, getStaffCapstoneQueue, getStoredRole, isStaffRole, reviewCapstone,
  saveCapstoneDeliverable, submitCapstone, uploadCapstoneDeliverableFile,
} from '../services/lasakApi';

// Increment 5: capstone workspace (15-deliverable checklist, per-deliverable
// text/url/file editor, submit, review status/feedback, portfolio case
// study) + staff capstone review queue. Reads may show the labelled demo
// preview; every save/upload/submit/review is real-API only.

const isDone = (status) => ['completed', 'complete', 'approved', 'submitted', 'done']
  .includes(String(status || '').toLowerCase());
const hasContent = (d) => Boolean((d.text || '').trim() || (d.url || '').trim() || d.fileName);

function DeliverableEditor({ deliverable, demo, locked, onSaved }) {
  const [text, setText] = useState(deliverable.text || '');
  const [url, setUrl] = useState(deliverable.url || '');
  const [file, setFile] = useState(null);
  const [busy, setBusy] = useState('');
  const [notice, setNotice] = useState(null);
  useEffect(() => { setText(deliverable.text || ''); setUrl(deliverable.url || ''); }, [deliverable]);

  const guard = () => {
    if (!demo) return false;
    setNotice({
      tone: 'error',
      message: 'Demo preview: nothing was saved. Sign in with live data to save your real capstone work.',
    });
    return true;
  };
  const run = async (key, action, success) => {
    if (busy || guard()) return;
    setBusy(key);
    setNotice(null);
    try {
      const result = await action();
      setNotice({ tone: 'success', message: success });
      onSaved(deliverable.kind, result);
    } catch (error) {
      setNotice({ tone: 'error', message: `Could not save: ${error?.message || 'something went wrong.'}` });
    } finally {
      setBusy('');
    }
  };
  const idPrefix = `capstone-${deliverable.kind}`;
  const disabled = locked || Boolean(busy);

  return (
    <div className="tw-grid tw-gap-3">
      {deliverable.description && <p className="tw-text-sm tw-text-muted">{deliverable.description}</p>}
      {deliverable.feedback && (
        <Notice tone="info">Staff feedback: {String(deliverable.feedback)}</Notice>
      )}
      <Field label="Write-up (markdown supported)" htmlFor={`${idPrefix}-text`}>
        <TextArea id={`${idPrefix}-text`} rows={6} value={text} disabled={disabled}
          onChange={(e) => setText(e.target.value)}
          placeholder="Write this deliverable here — what you did, why, and the evidence…" />
      </Field>
      <Field label="Link (optional)" htmlFor={`${idPrefix}-url`}
        hint="e.g. a published page, dashboard, drive doc or portfolio link.">
        <TextInput id={`${idPrefix}-url`} type="url" value={url} disabled={disabled}
          onChange={(e) => setUrl(e.target.value)} placeholder="https://…" />
      </Field>
      <div className="tw-flex tw-flex-wrap tw-items-end tw-gap-3">
        <Button disabled={disabled}
          onClick={() => run('save',
            () => saveCapstoneDeliverable(deliverable.kind, { text: text.trim(), url: url.trim() }),
            'Deliverable saved.')}>
          <i className={`bi ${busy === 'save' ? 'bi-arrow-repeat tw-animate-spin' : 'bi-save'}`} aria-hidden="true" />
          {busy === 'save' ? 'Saving…' : 'Save deliverable'}
        </Button>
        <Field label={`Attach a file${deliverable.fileName ? ` (current: ${deliverable.fileName})` : ''}`}
          htmlFor={`${idPrefix}-file`}>
          <input id={`${idPrefix}-file`} type="file" disabled={disabled}
            className="tw-text-sm tw-min-h-[44px]"
            onChange={(e) => setFile(e.target.files?.[0] || null)} />
        </Field>
        <Button variant="ghost" disabled={disabled || !file}
          onClick={() => run('upload',
            () => uploadCapstoneDeliverableFile(deliverable.kind, file),
            `File “${file?.name}” uploaded.`)}>
          <i className={`bi ${busy === 'upload' ? 'bi-arrow-repeat tw-animate-spin' : 'bi-upload'}`} aria-hidden="true" />
          {busy === 'upload' ? 'Uploading…' : 'Upload file'}
        </Button>
      </div>
      {locked && (
        <p className="tw-text-sm tw-text-muted">
          Editing is locked while your capstone is submitted / under review or approved.
          If staff request a revision, editing re-opens.
        </p>
      )}
      {notice && <Notice tone={notice.tone}>{notice.message}</Notice>}
    </div>
  );
}

export function CapstoneWorkspace() {
  const { status, data, error, retry } = useLasakData(getCapstone);
  const [overrides, setOverrides] = useState({});
  const [projectOverride, setProjectOverride] = useState(null);
  const [openKind, setOpenKind] = useState(null);
  const [submitting, setSubmitting] = useState(false);
  const [notice, setNotice] = useState(null);

  if (status === 'loading') return <AppShell><LoadingSkeleton rows={5} label="Loading capstone" /></AppShell>;
  if (status === 'error') return <AppShell><ErrorState message={error?.message} onRetry={retry} /></AppShell>;

  const demo = data.simulated;
  const project = projectOverride || data.project;
  const deliverables = data.deliverables.map((d) => ({ ...d, ...(overrides[d.kind] || {}) }));
  const doneCount = deliverables.filter((d) => isDone(d.status) || hasContent(d)).length;
  const progress = project.progressPercent != null && !Object.keys(overrides).length
    ? project.progressPercent
    : (deliverables.length ? Math.round((doneCount / deliverables.length) * 100) : 0);
  const projectStatus = String(project.status || '').toLowerCase();
  const locked = ['submitted', 'under_review', 'approved', 'completed'].includes(projectStatus);
  const portfolio = deliverables.find((d) => d.kind === 'portfolio_case_study')
    || (project.portfolioCaseStudy
      ? { kind: 'portfolio_case_study', title: 'Portfolio case study', text: project.portfolioCaseStudy, url: '', status: 'draft' }
      : null);

  const handleSaved = (kind, result) => {
    if (result?.deliverable) {
      setOverrides((current) => ({ ...current, [kind]: { ...current[kind], ...result.deliverable } }));
    }
    if (result?.project) setProjectOverride(result.project);
  };

  const handleSubmit = async () => {
    if (submitting) return;
    if (demo) {
      setNotice({
        tone: 'error',
        message: 'Demo preview: nothing was submitted. Sign in with live data to submit your real capstone for review.',
      });
      return;
    }
    const empty = deliverables.filter((d) => !hasContent(d) && !isDone(d.status));
    if (empty.length && !window.confirm(
      `${empty.length} deliverable(s) still look empty (${empty.map((d) => d.title).join(', ')}). Submit anyway?`,
    )) return;
    setSubmitting(true);
    setNotice(null);
    try {
      const result = await submitCapstone();
      if (result.project) setProjectOverride({ ...project, ...result.project, status: result.project.status || 'submitted' });
      else setProjectOverride({ ...project, status: 'submitted' });
      setNotice({ tone: 'success', message: 'Capstone submitted for staff review. You will be notified when it is reviewed.' });
    } catch (submitError) {
      setNotice({ tone: 'error', message: `Could not submit: ${submitError?.message || 'something went wrong.'}` });
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <AppShell>
      <div className="tw-flex tw-flex-wrap tw-items-start tw-gap-3 tw-mb-6">
        <div className="tw-flex-1 tw-min-w-[220px]">
          <h1 className="tw-font-display tw-text-3xl sm:tw-text-4xl tw-font-bold">Capstone</h1>
          <p className="tw-text-muted tw-mt-1">
            {project.title || 'Your final project: plan, run and evidence a complete digital marketing campaign.'}
          </p>
        </div>
        <DataSourceBadge simulated={demo} fallbackReason={data.fallbackReason} />
      </div>
      {demo && (
        <div className="tw-mb-4">
          <Notice tone="info">Simulated demo preview — sign in with live data to work on your real capstone. Nothing is saved here.</Notice>
        </div>
      )}
      {notice && <div className="tw-mb-4"><Notice tone={notice.tone}>{notice.message}</Notice></div>}

      <div className="tw-grid tw-gap-4 sm:tw-grid-cols-3 tw-mb-4">
        <StatCard icon="bi-kanban" label="Deliverables with content" value={`${doneCount} / ${deliverables.length}`} />
        <GlassCard className="tw-flex tw-items-center">
          <div className="tw-w-full"><ProgressBar percent={progress} label="Capstone progress" /></div>
        </GlassCard>
        <GlassCard className="tw-flex tw-flex-wrap tw-items-center tw-gap-2" aria-label="Capstone status">
          <span className="tw-text-sm tw-font-semibold">Status</span>
          <StatusChip status={project.status} />
          {project.marks != null && <Chip icon="bi-clipboard-check">{project.marks} marks</Chip>}
        </GlassCard>
      </div>

      {(project.feedback || projectStatus === 'revision_required' || projectStatus === 'revision') && (
        <div className="tw-mb-4">
          <Notice tone={projectStatus.includes('revision') ? 'error' : 'info'}>
            Staff feedback{project.marks != null ? ` (${project.marks} marks)` : ''}:{' '}
            {project.feedback || 'A revision was requested — update the deliverables below and resubmit.'}
          </Notice>
        </div>
      )}

      <div className="tw-grid tw-gap-4 lg:tw-grid-cols-[minmax(260px,360px)_1fr] tw-items-start">
        <GlassCard aria-label="Deliverable checklist">
          <h2 className="tw-font-display tw-text-xl tw-font-bold tw-mb-3">
            Deliverables ({deliverables.length})
          </h2>
          <ol className="tw-grid tw-gap-1">
            {deliverables.map((deliverable, i) => {
              const done = isDone(deliverable.status) || hasContent(deliverable);
              const active = (openKind || deliverables[0]?.kind) === deliverable.kind;
              return (
                <li key={deliverable.kind}>
                  <button type="button" onClick={() => setOpenKind(deliverable.kind)}
                    aria-current={active ? 'true' : undefined}
                    className={`tw-w-full tw-text-left tw-flex tw-items-center tw-gap-2.5 tw-rounded-lasak tw-px-3 tw-py-2.5 tw-min-h-[44px] tw-text-sm ${active ? 'tw-bg-primaryContainer tw-text-white' : 'hover:tw-bg-container'}`}>
                    <i className={`bi ${done ? 'bi-check-circle-fill tw-text-success' : 'bi-circle'} tw-shrink-0`} aria-hidden="true" />
                    <span className="tw-font-mono tw-text-xs tw-opacity-70">{String(i + 1).padStart(2, '0')}</span>
                    <span className="tw-flex-1 tw-font-semibold">{deliverable.title}</span>
                    <span className="tw-sr-only">{done ? '(has content)' : '(empty)'}</span>
                  </button>
                </li>
              );
            })}
          </ol>
          <div className="tw-mt-4 tw-grid tw-gap-2">
            <Button onClick={handleSubmit} disabled={submitting || locked}>
              <i className={`bi ${submitting ? 'bi-arrow-repeat tw-animate-spin' : 'bi-send-check'}`} aria-hidden="true" />
              {submitting ? 'Submitting…' : locked ? 'Submitted' : 'Submit capstone for review'}
            </Button>
            <p className="tw-text-xs tw-text-muted">
              Submitting sends all {deliverables.length} deliverables to staff. Save each
              deliverable first — unsaved edits are not submitted.
            </p>
          </div>
        </GlassCard>

        <div className="tw-grid tw-gap-4">
          {deliverables
            .filter((d) => d.kind === (openKind || deliverables[0]?.kind))
            .map((deliverable) => (
              <GlassCard key={deliverable.kind} aria-label={deliverable.title}>
                <p className="tw-flex tw-flex-wrap tw-items-center tw-gap-2 tw-mb-3">
                  <span className="tw-font-display tw-text-xl tw-font-bold tw-flex-1">{deliverable.title}</span>
                  <StatusChip status={deliverable.status} />
                  {deliverable.fileName && <Chip icon="bi-paperclip">{deliverable.fileName}</Chip>}
                </p>
                <DeliverableEditor deliverable={deliverable} demo={demo} locked={locked}
                  onSaved={handleSaved} />
              </GlassCard>
            ))}

          {portfolio && (
            <GlassCard aria-label="Portfolio case study">
              <h2 className="tw-font-display tw-text-xl tw-font-bold tw-mb-2">
                <i className="bi bi-briefcase tw-mr-2" aria-hidden="true" />Portfolio case study
              </h2>
              <p className="tw-text-sm tw-text-muted tw-mb-3">
                The public-facing story of your capstone — problem, strategy, execution and
                results. It is deliverable 15 in the checklist; keep it polished for employers.
              </p>
              {portfolio.text
                ? <p className="tw-text-sm tw-whitespace-pre-wrap">{portfolio.text}</p>
                : <EmptyState icon="bi-briefcase" title="No case study yet" message="Open “Portfolio case study” in the checklist and write your story." />}
              {portfolio.url && (
                <p className="tw-mt-3">
                  <a href={portfolio.url} target="_blank" rel="noreferrer"
                    className="tw-text-sm tw-font-semibold tw-text-primary">
                    <i className="bi bi-box-arrow-up-right tw-mr-1.5" aria-hidden="true" />Open published case study
                  </a>
                </p>
              )}
              <p className="tw-mt-3">
                <Button variant="ghost" onClick={() => setOpenKind('portfolio_case_study')}>
                  <i className="bi bi-pencil" aria-hidden="true" /> Edit case study
                </Button>
              </p>
            </GlassCard>
          )}
        </div>
      </div>
    </AppShell>
  );
}

// --- Staff capstone queue -------------------------------------------------------

function CapstoneReviewForm({ item, demo, onReviewed }) {
  const [decision, setDecision] = useState('approve');
  const [marks, setMarks] = useState('');
  const [feedback, setFeedback] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [notice, setNotice] = useState(null);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (submitting) return;
    if (demo) {
      setNotice({ tone: 'error', message: 'Demo preview: no review was saved. Sign in as staff with live data to review.' });
      return;
    }
    if (marks !== '' && (Number.isNaN(Number(marks)) || Number(marks) < 0 || Number(marks) > 100)) {
      setNotice({ tone: 'error', message: 'Marks must be between 0 and 100.' });
      return;
    }
    setSubmitting(true);
    setNotice(null);
    try {
      await reviewCapstone(item.studentId, { decision, feedback: feedback.trim(), marks });
      setNotice({ tone: 'success', message: 'Capstone review saved. The student can now see your decision.' });
      onReviewed(item.studentId);
    } catch (error) {
      setNotice({ tone: 'error', message: `Could not save the review: ${error?.message || 'something went wrong.'}` });
    } finally {
      setSubmitting(false);
    }
  };

  const idPrefix = `capstone-review-${item.studentId}`;
  return (
    <form onSubmit={handleSubmit} className="tw-grid tw-gap-4" aria-label={`Review capstone from ${item.studentName}`}>
      {notice && <Notice tone={notice.tone}>{notice.message}</Notice>}
      <div className="tw-grid tw-gap-4 sm:tw-grid-cols-2">
        <Field label="Decision" htmlFor={`${idPrefix}-decision`}>
          <Select id={`${idPrefix}-decision`} value={decision}
            onChange={(e) => setDecision(e.target.value)}>
            <option value="approve">Approve</option>
            <option value="revision">Request revision</option>
          </Select>
        </Field>
        <Field label="Marks (out of 100)" htmlFor={`${idPrefix}-marks`}>
          <TextInput id={`${idPrefix}-marks`} type="number" min="0" max="100" step="any"
            inputMode="decimal" value={marks} onChange={(e) => setMarks(e.target.value)}
            placeholder="e.g. 82" />
        </Field>
      </div>
      <Field label="Feedback for the student" htmlFor={`${idPrefix}-feedback`}>
        <TextArea id={`${idPrefix}-feedback`} rows={4} value={feedback}
          onChange={(e) => setFeedback(e.target.value)}
          placeholder="What was strong, and what must improve before approval?" />
      </Field>
      <div>
        <Button type="submit" disabled={submitting}>
          <i className={`bi ${submitting ? 'bi-arrow-repeat tw-animate-spin' : 'bi-check2-circle'}`} aria-hidden="true" />
          {submitting ? 'Saving review…' : 'Save capstone review'}
        </Button>
        {demo && (
          <p className="tw-text-sm tw-text-muted tw-mt-2">
            Demo preview — sign in with a staff account to review real capstones.
          </p>
        )}
      </div>
    </form>
  );
}

export function StaffCapstoneQueue() {
  const role = getStoredRole();
  const denied = Boolean(role) && !isStaffRole(role);
  const { status, data, error, retry } = useLasakData(getStaffCapstoneQueue);
  const [selectedId, setSelectedId] = useState(null);
  const [reviewedIds, setReviewedIds] = useState([]);

  if (denied) {
    return (
      <AppShell>
        <GlassCard className="tw-text-center tw-py-10" role="alert">
          <i className="bi bi-shield-lock tw-text-3xl tw-text-error" aria-hidden="true" />
          <h1 className="tw-font-display tw-text-2xl tw-font-bold tw-mt-2">Staff access only</h1>
          <p className="tw-text-sm tw-text-muted tw-mt-2 tw-mb-5">
            Your account has a student role, so the capstone review queue is not available.
          </p>
          <Button to="/capstone"><i className="bi bi-kanban" aria-hidden="true" /> Go to my capstone</Button>
        </GlassCard>
      </AppShell>
    );
  }
  if (status === 'loading') return <AppShell><LoadingSkeleton rows={4} label="Loading capstone queue" /></AppShell>;
  if (status === 'error') return <AppShell><ErrorState message={error?.message} onRetry={retry} /></AppShell>;

  const queue = data.queue.filter((item) => !reviewedIds.includes(item.studentId));
  const selected = queue.find((item) => String(item.studentId) === String(selectedId)) || queue[0] || null;

  return (
    <AppShell>
      <div className="tw-flex tw-flex-wrap tw-items-start tw-gap-3 tw-mb-6">
        <div className="tw-flex-1 tw-min-w-[220px]">
          <h1 className="tw-font-display tw-text-3xl sm:tw-text-4xl tw-font-bold">Capstone Review Queue</h1>
          <p className="tw-text-muted tw-mt-1">Submitted capstones waiting for staff review.</p>
        </div>
        <DataSourceBadge simulated={data.simulated} fallbackReason={data.fallbackReason} />
      </div>
      {data.simulated && (
        <div className="tw-mb-4">
          <Notice tone="info">Simulated demo preview — sign in as staff for the live queue. Reviews are not saved here.</Notice>
        </div>
      )}

      {queue.length === 0 ? (
        <GlassCard>
          <EmptyState icon="bi-kanban" title="Queue is clear"
            message="No capstones are waiting for review right now." />
        </GlassCard>
      ) : (
        <div className="tw-grid tw-gap-4 lg:tw-grid-cols-[minmax(240px,340px)_1fr] tw-items-start">
          <GlassCard aria-label="Capstone queue">
            <h2 className="tw-font-display tw-text-xl tw-font-bold tw-mb-3">Waiting ({queue.length})</h2>
            <ul className="tw-grid tw-gap-1">
              {queue.map((item) => (
                <li key={item.studentId}>
                  <button type="button" onClick={() => setSelectedId(item.studentId)}
                    aria-current={selected?.studentId === item.studentId ? 'true' : undefined}
                    className={`tw-w-full tw-text-left tw-rounded-lasak tw-px-3 tw-py-2.5 tw-min-h-[44px] ${selected?.studentId === item.studentId ? 'tw-bg-primaryContainer tw-text-white' : 'hover:tw-bg-container'}`}>
                    <span className="tw-block tw-text-sm tw-font-semibold">{item.studentName}</span>
                    <span className="tw-block tw-text-xs tw-opacity-80">
                      {item.status.replace(/_/g, ' ')}
                      {item.progressPercent != null ? ` · ${item.progressPercent}% complete` : ''}
                      {item.submittedAt ? ` · submitted ${String(item.submittedAt).slice(0, 10)}` : ''}
                    </span>
                  </button>
                </li>
              ))}
            </ul>
          </GlassCard>

          {selected && (
            <div className="tw-grid tw-gap-4">
              <GlassCard aria-label={`Capstone from ${selected.studentName}`}>
                <p className="tw-flex tw-flex-wrap tw-items-center tw-gap-2 tw-mb-3">
                  <span className="tw-font-display tw-text-xl tw-font-bold tw-flex-1">{selected.studentName}</span>
                  <StatusChip status={selected.status} />
                  {selected.marks != null && <Chip icon="bi-clipboard-check">{selected.marks} marks</Chip>}
                </p>
                {selected.progressPercent != null && (
                  <div className="tw-mb-4"><ProgressBar percent={selected.progressPercent} label="Completion" /></div>
                )}
                {selected.deliverables.length === 0 ? (
                  <EmptyState icon="bi-kanban" title="No deliverables returned"
                    message="The API returned this queue item without deliverable detail." />
                ) : (
                  <div className="tw-grid tw-gap-3">
                    {selected.deliverables.map((deliverable) => (
                      <div key={deliverable.kind}
                        className="tw-rounded-lasak tw-border tw-border-solid tw-border-outlineVariant tw-bg-containerLow tw-p-3">
                        <p className="tw-flex tw-flex-wrap tw-items-center tw-gap-2">
                          <span className="tw-text-sm tw-font-semibold tw-flex-1">{deliverable.title}</span>
                          <StatusChip status={deliverable.status} />
                          {deliverable.fileName && <Chip icon="bi-paperclip">{deliverable.fileName}</Chip>}
                        </p>
                        {deliverable.text && (
                          <p className="tw-text-sm tw-text-muted tw-mt-2 tw-whitespace-pre-wrap">{deliverable.text}</p>
                        )}
                        {deliverable.url && (
                          <p className="tw-mt-2">
                            <a href={deliverable.url} target="_blank" rel="noreferrer"
                              className="tw-text-sm tw-font-semibold tw-text-primary">
                              <i className="bi bi-box-arrow-up-right tw-mr-1.5" aria-hidden="true" />Open link
                            </a>
                          </p>
                        )}
                        {!deliverable.text && !deliverable.url && !deliverable.fileName && (
                          <p className="tw-text-sm tw-text-muted tw-mt-2">Empty deliverable.</p>
                        )}
                      </div>
                    ))}
                  </div>
                )}
              </GlassCard>
              <GlassCard aria-label="Review decision">
                <h2 className="tw-font-display tw-text-xl tw-font-bold tw-mb-3">Review decision</h2>
                <CapstoneReviewForm item={selected} demo={data.simulated}
                  onReviewed={(studentId) => setReviewedIds((ids) => [...ids, studentId])} />
              </GlassCard>
            </div>
          )}
        </div>
      )}
    </AppShell>
  );
}
