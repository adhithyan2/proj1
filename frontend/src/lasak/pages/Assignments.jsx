import React, { useState } from 'react';
import { Link, useParams, useSearchParams } from 'react-router-dom';
import AppShell from '../components/AppShell';
import {
  Button, Chip, DataSourceBadge, EmptyState, ErrorState, Field, GlassCard,
  LoadingSkeleton, Notice, StatusChip, TextArea, TextInput,
} from '../components/primitives';
import { useLasakData } from '../hooks/useLasakData';
import {
  SUBMISSION_FILE_EXTENSIONS, SUBMISSION_MAX_BYTES,
  getAssignment, getAssignments, submitAssignment,
} from '../services/lasakApi';

// Assignments list + detail. Demo list is labelled simulated; submitting in
// demo mode calls the real API and surfaces its error — never a fake success.
export function AssignmentsList() {
  const { status, data, error, retry } = useLasakData(getAssignments);
  if (status === 'loading') return <AppShell><LoadingSkeleton rows={4} label="Loading assignments" /></AppShell>;
  if (status === 'error') return <AppShell><ErrorState message={error?.message} onRetry={retry} /></AppShell>;

  return (
    <AppShell>
      <div className="tw-flex tw-flex-wrap tw-items-start tw-gap-3 tw-mb-6">
        <div className="tw-flex-1 tw-min-w-[220px]">
          <h1 className="tw-font-display tw-text-3xl sm:tw-text-4xl tw-font-bold">Assignments</h1>
          <p className="tw-text-muted tw-mt-1">Coursework to submit for staff review and feedback.</p>
        </div>
        <DataSourceBadge simulated={data.simulated} fallbackReason={data.fallbackReason} />
      </div>
      {data.assignments.length === 0 ? (
        <GlassCard>
          <EmptyState icon="bi-journal-check" title="No assignments yet"
            message="Assignments will appear here as your modules publish them. Keep learning on the World Map meanwhile." />
          <div className="tw-text-center tw-mt-2"><Button to="/map" variant="ghost">Open World Map</Button></div>
        </GlassCard>
      ) : (
        <div className="tw-grid tw-gap-4 md:tw-grid-cols-2">
          {data.assignments.map((assignment) => (
            <GlassCard key={assignment.id} aria-label={assignment.title} className="tw-grid tw-gap-3 tw-content-start">
              <div className="tw-flex tw-flex-wrap tw-items-center tw-gap-2">
                <h2 className="tw-font-display tw-text-lg tw-font-bold tw-flex-1 tw-min-w-[180px]">{assignment.title}</h2>
                <StatusChip status={assignment.submission?.status || assignment.status} />
              </div>
              <div className="tw-flex tw-flex-wrap tw-gap-2">
                {(assignment.moduleCode || assignment.moduleTitle) && (
                  <Chip icon="bi-collection">
                    {assignment.moduleCode ? `Module ${assignment.moduleCode}` : ''}
                    {assignment.moduleCode && assignment.moduleTitle ? ' · ' : ''}
                    {assignment.moduleTitle || ''}
                  </Chip>
                )}
                {assignment.dueLabel && <Chip icon="bi-calendar-event">{assignment.dueLabel}</Chip>}
                {assignment.xpReward > 0 && (
                  <Chip icon="bi-stars"><span className="tw-font-mono tw-tabular-nums">{assignment.xpReward}</span> XP</Chip>
                )}
                {assignment.submission?.marks != null && (
                  <Chip icon="bi-award">
                    <span className="tw-font-mono tw-tabular-nums">{assignment.submission.marks}</span>
                    {assignment.maxMarks != null && <>/<span className="tw-font-mono tw-tabular-nums">{assignment.maxMarks}</span></>} marks
                  </Chip>
                )}
              </div>
              {assignment.instructions && (
                <p className="tw-text-sm tw-text-muted">
                  {assignment.instructions.length > 220
                    ? `${assignment.instructions.slice(0, 220)}…`
                    : assignment.instructions}
                </p>
              )}
              <div>
                <Button to={`/assignments/${assignment.id}${data.simulated ? '?demo=1' : ''}`} variant="ghost">
                  {assignment.submission ? 'View submission' : 'Open assignment'}
                  <i className="bi bi-arrow-right" aria-hidden="true" />
                </Button>
              </div>
            </GlassCard>
          ))}
        </div>
      )}
    </AppShell>
  );
}

function validateSubmission({ text, url, file }) {
  if (!text.trim() && !url.trim() && !file) {
    return 'Add some text, a link, or a file before submitting.';
  }
  if (url.trim()) {
    try {
      const parsed = new URL(url.trim());
      if (!['http:', 'https:'].includes(parsed.protocol)) return 'The link must start with http:// or https://.';
    } catch {
      return 'That link does not look like a valid URL.';
    }
  }
  if (file) {
    const ext = file.name.split('.').pop()?.toLowerCase();
    if (!SUBMISSION_FILE_EXTENSIONS.includes(ext)) {
      return `File type .${ext || '?'} is not allowed. Use one of: ${SUBMISSION_FILE_EXTENSIONS.join(', ')}.`;
    }
    if (file.size > SUBMISSION_MAX_BYTES) {
      return `That file is ${(file.size / (1024 * 1024)).toFixed(1)} MB — the limit is 10 MB.`;
    }
  }
  return null;
}

export function AssignmentDetail() {
  const { assignmentId } = useParams();
  const [searchParams] = useSearchParams();
  const demoHint = searchParams.get('demo') === '1';
  const { status, data, error, retry } = useLasakData(
    () => getAssignment(assignmentId, { allowDemoFallback: demoHint }),
    [assignmentId, demoHint],
  );
  const [text, setText] = useState('');
  const [url, setUrl] = useState('');
  const [file, setFile] = useState(null);
  const [submitting, setSubmitting] = useState(false);
  const [notice, setNotice] = useState(null);
  const [localSubmission, setLocalSubmission] = useState(null);

  if (status === 'loading') return <AppShell><LoadingSkeleton rows={4} label="Loading assignment" /></AppShell>;
  if (status === 'error') return <AppShell><ErrorState message={error?.message} onRetry={retry} /></AppShell>;

  const assignment = data.assignment;
  const submission = localSubmission || assignment.submission;
  const needsRevision = submission?.status === 'revision_required';
  const canSubmit = !submission || needsRevision || submission.status === 'rejected';

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (submitting) return;
    const validationError = validateSubmission({ text, url, file });
    if (validationError) {
      setNotice({ tone: 'error', message: validationError });
      return;
    }
    setSubmitting(true);
    setNotice(null);
    try {
      const result = await submitAssignment(assignment.id, { text: text.trim(), url: url.trim(), file });
      setLocalSubmission(result.submission || { status: 'submitted', text: text.trim(), url: url.trim() || null, fileName: file?.name || null, marks: null, feedback: null });
      setText(''); setUrl(''); setFile(null);
      setNotice({ tone: 'success', message: 'Submission received. Staff will review it and leave feedback here.' });
    } catch (submitError) {
      setNotice({
        tone: 'error',
        message: data.simulated
          ? `Demo preview — submissions need the live API. Sign in with live data to submit. (${submitError?.message || 'API unavailable'})`
          : `Could not submit: ${submitError?.message || 'something went wrong.'} Your work is still in the form — try again.`,
      });
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <AppShell>
      <Button to="/assignments" variant="ghost" className="tw-mb-4">
        <i className="bi bi-arrow-left" aria-hidden="true" /> All assignments
      </Button>
      <div className="tw-flex tw-flex-wrap tw-items-start tw-gap-3 tw-mb-6">
        <div className="tw-flex-1 tw-min-w-[220px]">
          <p className="tw-font-mono tw-text-xs tw-text-secondary tw-uppercase">
            {assignment.moduleCode ? `Module ${assignment.moduleCode}` : 'Assignment'}
            {assignment.moduleTitle ? ` · ${assignment.moduleTitle}` : ''}
          </p>
          <h1 className="tw-font-display tw-text-3xl sm:tw-text-4xl tw-font-bold tw-mt-1">{assignment.title}</h1>
        </div>
        <DataSourceBadge simulated={data.simulated} fallbackReason={data.fallbackReason} />
      </div>

      <div className="tw-flex tw-flex-wrap tw-gap-2 tw-mb-4">
        <StatusChip status={submission?.status || assignment.status} />
        {assignment.dueLabel && <Chip icon="bi-calendar-event">{assignment.dueLabel}</Chip>}
        {assignment.maxMarks != null && (
          <Chip icon="bi-award">Out of <span className="tw-font-mono tw-tabular-nums">{assignment.maxMarks}</span> marks</Chip>
        )}
        {assignment.xpReward > 0 && (
          <Chip icon="bi-stars"><span className="tw-font-mono tw-tabular-nums">{assignment.xpReward}</span> XP</Chip>
        )}
      </div>

      {notice && <div className="tw-mb-4"><Notice tone={notice.tone}>{notice.message}</Notice></div>}

      <div className="tw-grid tw-gap-4 lg:tw-grid-cols-2 tw-items-start">
        <GlassCard aria-label="Assignment instructions">
          <h2 className="tw-font-display tw-text-xl tw-font-bold tw-mb-3">Instructions</h2>
          {assignment.instructions
            ? assignment.instructions.split(/\n{2,}/).map((paragraph, i) => (
              <p key={i} className="tw-text-sm tw-text-muted tw-mb-3 tw-whitespace-pre-wrap">{paragraph}</p>
            ))
            : <EmptyState icon="bi-journal-text" title="No instructions published" message="Ask your staff member what this assignment needs." />}
        </GlassCard>

        <div className="tw-grid tw-gap-4">
          {submission && (
            <GlassCard aria-label="Your submission">
              <div className="tw-flex tw-flex-wrap tw-items-center tw-gap-2 tw-mb-3">
                <h2 className="tw-font-display tw-text-xl tw-font-bold tw-flex-1">Your submission</h2>
                <StatusChip status={submission.status} />
              </div>
              {submission.marks != null && (
                <p className="tw-text-sm tw-mb-2">
                  <span className="tw-font-semibold">Marks:</span>{' '}
                  <span className="tw-font-mono tw-tabular-nums">{submission.marks}</span>
                  {assignment.maxMarks != null && <> / <span className="tw-font-mono tw-tabular-nums">{assignment.maxMarks}</span></>}
                </p>
              )}
              {submission.feedback && (
                <div className="tw-rounded-lasak tw-border tw-border-solid tw-border-outlineVariant tw-bg-containerLow tw-p-3 tw-mb-3">
                  <p className="tw-text-sm tw-font-semibold tw-mb-1">Staff feedback</p>
                  <p className="tw-text-sm tw-text-muted tw-whitespace-pre-wrap">{submission.feedback}</p>
                </div>
              )}
              {submission.text && <p className="tw-text-sm tw-text-muted tw-whitespace-pre-wrap tw-mb-2">{submission.text}</p>}
              {submission.url && (
                <p className="tw-text-sm tw-mb-2">
                  <a href={submission.url} target="_blank" rel="noreferrer" className="tw-text-primary tw-underline">
                    <i className="bi bi-box-arrow-up-right tw-mr-1.5" aria-hidden="true" />{submission.url}
                  </a>
                </p>
              )}
              {submission.fileName && (
                <p className="tw-text-sm tw-text-muted">
                  <i className="bi bi-paperclip tw-mr-1.5" aria-hidden="true" />{submission.fileName}
                </p>
              )}
              {needsRevision && (
                <p className="tw-text-sm tw-text-gold tw-mt-3">
                  <i className="bi bi-arrow-repeat tw-mr-1.5" aria-hidden="true" />
                  Staff asked for a revision — update your work and resubmit below.
                </p>
              )}
            </GlassCard>
          )}

          {canSubmit ? (
            <GlassCard aria-label={needsRevision ? 'Resubmit assignment' : 'Submit assignment'}>
              <h2 className="tw-font-display tw-text-xl tw-font-bold tw-mb-4">
                {needsRevision ? 'Resubmit' : 'Submit your work'}
              </h2>
              <form onSubmit={handleSubmit} className="tw-grid tw-gap-4" noValidate>
                <Field label="Written answer (optional if you attach a file or link)" htmlFor="submission-text">
                  <TextArea id="submission-text" value={text} onChange={(e) => setText(e.target.value)}
                    placeholder="Write your answer, or explain what you have attached…" rows={6} />
                </Field>
                <Field label="Link (optional)" htmlFor="submission-url" hint="For example a published page, doc or video link.">
                  <TextInput id="submission-url" type="url" inputMode="url" value={url}
                    onChange={(e) => setUrl(e.target.value)} placeholder="https://…" />
                </Field>
                <Field label="File (optional)" htmlFor="submission-file"
                  hint={`Allowed: ${SUBMISSION_FILE_EXTENSIONS.join(', ')} · up to 10 MB.`}>
                  <TextInput id="submission-file" type="file"
                    accept={SUBMISSION_FILE_EXTENSIONS.map((ext) => `.${ext}`).join(',')}
                    onChange={(e) => setFile(e.target.files?.[0] || null)} />
                </Field>
                {file && (
                  <p className="tw-text-sm tw-text-muted" role="status">
                    <i className="bi bi-paperclip tw-mr-1.5" aria-hidden="true" />
                    {file.name} ({(file.size / (1024 * 1024)).toFixed(2)} MB)
                  </p>
                )}
                <div>
                  <Button type="submit" disabled={submitting}>
                    <i className={`bi ${submitting ? 'bi-arrow-repeat tw-animate-spin' : 'bi-send-check'}`} aria-hidden="true" />
                    {submitting ? 'Submitting…' : needsRevision ? 'Resubmit assignment' : 'Submit assignment'}
                  </Button>
                </div>
              </form>
            </GlassCard>
          ) : (
            <GlassCard>
              <EmptyState icon="bi-send-check" title="Submission received"
                message="Your work is with staff for review. Feedback and marks will appear here; you can resubmit if they request a revision." />
              <div className="tw-text-center">
                <Link to="/assignments" className="tw-text-primary tw-text-sm tw-font-semibold tw-underline">
                  Back to all assignments
                </Link>
              </div>
            </GlassCard>
          )}
        </div>
      </div>
    </AppShell>
  );
}
