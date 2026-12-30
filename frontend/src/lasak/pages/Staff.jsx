import React, { useState } from 'react';
import { Link, useParams, useSearchParams } from 'react-router-dom';
import AppShell from '../components/AppShell';
import {
  Button, Chip, DataSourceBadge, EmptyState, ErrorState, Field, GlassCard,
  LoadingSkeleton, Notice, ProgressBar, Select, SkillScore, StatCard,
  StatusChip, TextArea, TextInput,
} from '../components/primitives';
import { useLasakData } from '../hooks/useLasakData';
import {
  downloadStaffSubmissionFile, getReviewQueue, getStaffDashboard,
  getStaffStudent, getStoredRole, isStaffRole, reviewSubmission,
} from '../services/lasakApi';

// Staff dashboard + student detail. Route guard: a stored student role sees
// access-denied; staff roles see live data; with no determinable role the
// labelled demo preview renders (review actions disabled, never faked).
function useStaffGuard() {
  const role = getStoredRole();
  return { role, denied: Boolean(role) && !isStaffRole(role) };
}

function AccessDenied() {
  return (
    <AppShell>
      <GlassCard className="tw-text-center tw-py-10" role="alert">
        <i className="bi bi-shield-lock tw-text-3xl tw-text-error" aria-hidden="true" />
        <h1 className="tw-font-display tw-text-2xl tw-font-bold tw-mt-2">Staff access only</h1>
        <p className="tw-text-sm tw-text-muted tw-mt-2 tw-mb-5">
          Your account has a student role, so staff tools (student progress and the review queue)
          are not available. If you should have staff access, ask your college admin.
        </p>
        <Button to="/dashboard"><i className="bi bi-speedometer2" aria-hidden="true" /> Go to my dashboard</Button>
      </GlassCard>
    </AppShell>
  );
}


// Downloads the submitted file as a blob (auth header required, so a plain
// link cannot be used). In demo preview it explains instead of faking a file.
function SubmissionFileButton({ submission, simulated }) {
  const [downloading, setDownloading] = useState(false);
  const [notice, setNotice] = useState(null);
  if (!submission.hasFile && !submission.fileName) return null;
  const handleDownload = async () => {
    if (downloading) return;
    setNotice(null);
    if (simulated) {
      setNotice('Demo preview — sign in as staff to download the real submitted file.');
      return;
    }
    setDownloading(true);
    try {
      const { blob, filename } = await downloadStaffSubmissionFile(submission.id);
      const url = URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.download = filename || submission.fileName || `submission-${submission.id}`;
      document.body.appendChild(link);
      link.click();
      link.remove();
      URL.revokeObjectURL(url);
    } catch (downloadError) {
      setNotice(`Download failed: ${downloadError?.message || 'something went wrong.'}`);
    } finally {
      setDownloading(false);
    }
  };
  return (
    <span className="tw-inline-grid tw-gap-1.5">
      <Button variant="ghost" onClick={handleDownload} disabled={downloading}
        aria-label={`Download submitted file${submission.fileName ? ` ${submission.fileName}` : ''}`}>
        <i className={`bi ${downloading ? 'bi-arrow-repeat tw-animate-spin' : 'bi-download'}`} aria-hidden="true" />
        {downloading ? 'Downloading…' : `Download file${submission.fileName ? ` (${submission.fileName})` : ''}`}
      </Button>
      {notice && <span role="alert" className="tw-text-xs tw-text-error">{notice}</span>}
    </span>
  );
}

function ReviewForm({ item, simulated, onReviewed }) {
  const [decision, setDecision] = useState('approve');
  const [marks, setMarks] = useState('');
  const [feedback, setFeedback] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [notice, setNotice] = useState(null);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (submitting || simulated) return;
    if (marks !== '' && (Number.isNaN(Number(marks)) || Number(marks) < 0
      || (item.maxMarks != null && Number(marks) > item.maxMarks))) {
      setNotice({
        tone: 'error',
        message: item.maxMarks != null
          ? `Marks must be between 0 and ${item.maxMarks}.`
          : 'Marks must be a number of 0 or more.',
      });
      return;
    }
    setSubmitting(true);
    setNotice(null);
    try {
      await reviewSubmission(item.id, { decision, marks, feedback: feedback.trim() });
      setNotice({ tone: 'success', message: 'Review saved. The student can now see your decision and feedback.' });
      onReviewed(item.id);
    } catch (reviewError) {
      setNotice({ tone: 'error', message: `Could not save the review: ${reviewError?.message || 'something went wrong.'} Try again.` });
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <form onSubmit={handleSubmit} className="tw-grid tw-gap-4" aria-label={`Review submission from ${item.studentName}`}>
      {notice && <Notice tone={notice.tone}>{notice.message}</Notice>}
      <div className="tw-grid tw-gap-4 sm:tw-grid-cols-2">
        <Field label="Decision" htmlFor={`decision-${item.id}`}>
          <Select id={`decision-${item.id}`} value={decision} disabled={simulated}
            onChange={(e) => setDecision(e.target.value)}>
            <option value="approve">Approve</option>
            <option value="revision">Request revision</option>
            <option value="reject">Reject</option>
          </Select>
        </Field>
        <Field label={`Marks${item.maxMarks != null ? ` (out of ${item.maxMarks})` : ''}`} htmlFor={`marks-${item.id}`}>
          <TextInput id={`marks-${item.id}`} type="number" min="0"
            max={item.maxMarks ?? undefined} step="any" inputMode="decimal"
            value={marks} disabled={simulated}
            onChange={(e) => setMarks(e.target.value)} placeholder="e.g. 85" />
        </Field>
      </div>
      <Field label="Feedback for the student" htmlFor={`feedback-${item.id}`}>
        <TextArea id={`feedback-${item.id}`} value={feedback} disabled={simulated} rows={4}
          onChange={(e) => setFeedback(e.target.value)}
          placeholder="What was strong, and what should they improve next?" />
      </Field>
      <div>
        <Button type="submit" disabled={submitting || simulated}
          aria-label={simulated ? 'Review actions are disabled in the demo preview' : `Save review for ${item.studentName}`}>
          <i className={`bi ${submitting ? 'bi-arrow-repeat tw-animate-spin' : 'bi-check2-circle'}`} aria-hidden="true" />
          {submitting ? 'Saving review…' : 'Save review'}
        </Button>
        {simulated && (
          <p className="tw-text-sm tw-text-muted tw-mt-2">
            Demo preview — sign in with a staff account to review real submissions.
          </p>
        )}
      </div>
    </form>
  );
}

export function StaffDashboard() {
  const { denied } = useStaffGuard();
  const dashboard = useLasakData(getStaffDashboard);
  const [selectedId, setSelectedId] = useState(null);
  const [reviewedIds, setReviewedIds] = useState([]);
  const [queueOverride, setQueueOverride] = useState(null);
  const [queueError, setQueueError] = useState(null);
  const [queueLoading, setQueueLoading] = useState(false);

  if (denied) return <AccessDenied />;
  if (dashboard.status === 'loading') return <AppShell><LoadingSkeleton rows={4} label="Loading staff dashboard" /></AppShell>;
  if (dashboard.status === 'error') return <AppShell><ErrorState message={dashboard.error?.message} onRetry={dashboard.retry} /></AppShell>;

  const data = dashboard.data;
  const queue = (queueOverride || data.reviewQueue).filter((item) => !reviewedIds.includes(item.id));
  const selected = queue.find((item) => String(item.id) === String(selectedId)) || queue[0] || null;

  const refreshQueue = async () => {
    if (queueLoading) return;
    setQueueLoading(true);
    setQueueError(null);
    try {
      const result = await getReviewQueue({ allowDemoFallback: data.simulated });
      setQueueOverride(result.queue);
      setReviewedIds([]);
    } catch (queueErr) {
      setQueueError(`Could not refresh the review queue: ${queueErr?.message || 'something went wrong.'}`);
    } finally {
      setQueueLoading(false);
    }
  };

  return (
    <AppShell>
      <div className="tw-flex tw-flex-wrap tw-items-start tw-gap-3 tw-mb-6">
        <div className="tw-flex-1 tw-min-w-[220px]">
          <h1 className="tw-font-display tw-text-3xl sm:tw-text-4xl tw-font-bold">Staff Dashboard</h1>
          <p className="tw-text-muted tw-mt-1">Your students, their progress, and work waiting for review.</p>
        </div>
        <DataSourceBadge simulated={data.simulated} fallbackReason={data.fallbackReason} />
        <Button variant="ghost" to="/staff/capstone">
          <i className="bi bi-kanban" aria-hidden="true" /> Capstone queue
        </Button>
      </div>

      {data.kpis.length > 0 && (
        <div className="tw-grid tw-gap-4 sm:tw-grid-cols-2 lg:tw-grid-cols-4 tw-mb-4">
          {data.kpis.slice(0, 4).map((kpi, i) => (
            <StatCard key={kpi.key} label={kpi.label} value={kpi.value}
              icon={['bi-people', 'bi-inbox', 'bi-graph-up', 'bi-exclamation-circle'][i] || 'bi-bar-chart'} />
          ))}
        </div>
      )}

      <div className="tw-grid tw-gap-4 lg:tw-grid-cols-2 tw-items-start">
        <GlassCard aria-label="Assigned students">
          <h2 className="tw-font-display tw-text-xl tw-font-bold tw-mb-4">Assigned students</h2>
          {data.students.length === 0 ? (
            <EmptyState icon="bi-people" title="No students assigned"
              message="Students assigned to you will appear here with their progress." />
          ) : (
            <ul className="tw-grid tw-gap-3" aria-label="Assigned students list">
              {data.students.map((student) => (
                <li key={student.id}
                  className="tw-rounded-lasak tw-border tw-border-solid tw-border-outlineVariant tw-bg-containerLow tw-p-4 tw-grid tw-gap-3">
                  <div className="tw-flex tw-flex-wrap tw-items-center tw-gap-3">
                    <span className="tw-flex-1 tw-min-w-[160px]">
                      <span className="tw-font-semibold tw-block">{student.name}</span>
                      <span className="tw-text-xs tw-text-muted">
                        Lv {student.level} · {student.xp.toLocaleString()} XP
                        {student.pendingSubmissions > 0 && ` · ${student.pendingSubmissions} to review`}
                      </span>
                    </span>
                    {student.weakSkills[0] && (
                      <Chip icon="bi-bullseye" tone="tw-text-gold tw-border-gold">
                        Weakest: {student.weakSkills[0].label} · {student.weakSkills[0].score}%
                      </Chip>
                    )}
                    <Link to={`/staff/students/${student.id}${data.simulated ? '?demo=1' : ''}`}
                      aria-label={`View ${student.name}`}
                      className="tw-inline-flex tw-items-center tw-gap-1 tw-min-h-[44px] tw-px-3 tw-rounded-lasak tw-font-semibold tw-text-primary hover:tw-bg-container">
                      View <i className="bi bi-arrow-right" aria-hidden="true" />
                    </Link>
                  </div>
                  <ProgressBar percent={student.progressPercent}
                    label={`${student.name} course progress`} />
                </li>
              ))}
            </ul>
          )}
        </GlassCard>

        <GlassCard aria-label="Review queue">
          <div className="tw-flex tw-flex-wrap tw-items-center tw-gap-3 tw-mb-4">
            <h2 className="tw-font-display tw-text-xl tw-font-bold tw-flex-1">
              Review queue {queue.length > 0 && <span className="tw-text-muted tw-text-base">({queue.length})</span>}
            </h2>
            <Button variant="ghost" onClick={refreshQueue} disabled={queueLoading}>
              <i className={`bi bi-arrow-clockwise ${queueLoading ? 'tw-animate-spin' : ''}`} aria-hidden="true" />
              {queueLoading ? 'Refreshing…' : 'Refresh'}
            </Button>
          </div>
          {queueError && <div className="tw-mb-4"><Notice>{queueError}</Notice></div>}
          {queue.length === 0 ? (
            <EmptyState icon="bi-inbox" title="Queue clear"
              message="No submissions are waiting for review right now." />
          ) : (
            <div className="tw-grid tw-gap-4">
              <ul className="tw-grid tw-gap-2" aria-label="Submissions waiting for review">
                {queue.map((item) => (
                  <li key={item.id}>
                    <button type="button" onClick={() => setSelectedId(item.id)}
                      aria-pressed={selected?.id === item.id}
                      className={`tw-w-full tw-text-left tw-min-h-[52px] tw-px-4 tw-py-2.5 tw-rounded-lasak tw-border tw-border-solid ${selected?.id === item.id ? 'tw-border-primary tw-bg-primaryContainer/30' : 'tw-border-outlineVariant tw-bg-containerLow hover:tw-border-primary'}`}>
                      <span className="tw-font-semibold tw-text-sm tw-block">{item.assignmentTitle}</span>
                      <span className="tw-text-xs tw-text-muted">from {item.studentName}</span>
                    </button>
                  </li>
                ))}
              </ul>
              {selected && (
                <div className="tw-rounded-lasak tw-border tw-border-solid tw-border-outlineVariant tw-bg-containerLow tw-p-4 tw-grid tw-gap-4">
                  <div>
                    <div className="tw-flex tw-flex-wrap tw-items-center tw-gap-2 tw-mb-2">
                      <h3 className="tw-font-display tw-font-bold tw-flex-1">{selected.assignmentTitle}</h3>
                      <StatusChip status={selected.status} />
                    </div>
                    <p className="tw-text-sm tw-text-muted tw-mb-2">Submitted by {selected.studentName}</p>
                    {selected.text && <p className="tw-text-sm tw-whitespace-pre-wrap tw-mb-2">{selected.text}</p>}
                    {selected.url && (
                      <p className="tw-text-sm tw-mb-2">
                        <a href={selected.url} target="_blank" rel="noreferrer" className="tw-text-primary tw-underline">
                          <i className="bi bi-box-arrow-up-right tw-mr-1.5" aria-hidden="true" />{selected.url}
                        </a>
                      </p>
                    )}
                    {(selected.hasFile || selected.fileName) && (
                      <p className="tw-mb-2">
                        <SubmissionFileButton submission={selected} simulated={data.simulated} />
                      </p>
                    )}
                    {!selected.text && !selected.url && !selected.fileName && !selected.hasFile && (
                      <p className="tw-text-sm tw-text-muted">No preview content was returned for this submission.</p>
                    )}
                  </div>
                  <ReviewForm key={selected.id} item={selected} simulated={data.simulated}
                    onReviewed={(id) => setReviewedIds((ids) => [...ids, id])} />
                </div>
              )}
            </div>
          )}
        </GlassCard>
      </div>
    </AppShell>
  );
}

export function StaffStudentDetail() {
  const { studentId } = useParams();
  const [searchParams] = useSearchParams();
  const demoHint = searchParams.get('demo') === '1';
  const { denied } = useStaffGuard();
  const { status, data, error, retry } = useLasakData(
    () => getStaffStudent(studentId, { allowDemoFallback: demoHint }),
    [studentId, demoHint],
  );

  if (denied) return <AccessDenied />;
  if (status === 'loading') return <AppShell><LoadingSkeleton rows={4} label="Loading student" /></AppShell>;
  if (status === 'error') return <AppShell><ErrorState message={error?.message} onRetry={retry} /></AppShell>;

  const { student, courseProgress, weakSkills, skills, submissions } = data;
  return (
    <AppShell>
      <Button to="/staff" variant="ghost" className="tw-mb-4">
        <i className="bi bi-arrow-left" aria-hidden="true" /> Staff dashboard
      </Button>
      <div className="tw-flex tw-flex-wrap tw-items-start tw-gap-3 tw-mb-6">
        <div className="tw-flex-1 tw-min-w-[220px]">
          <h1 className="tw-font-display tw-text-3xl sm:tw-text-4xl tw-font-bold">{student.name}</h1>
          <p className="tw-text-muted tw-mt-1">
            Level {student.level} · {student.xp.toLocaleString()} XP · {student.streakDays}-day streak
            {student.email ? ` · ${student.email}` : ''}
          </p>
        </div>
        <DataSourceBadge simulated={data.simulated} fallbackReason={data.fallbackReason} />
      </div>

      <div className="tw-grid tw-gap-4 lg:tw-grid-cols-2 tw-items-start">
        <div className="tw-grid tw-gap-4">
          <GlassCard aria-label="Course progress">
            <h2 className="tw-font-display tw-text-xl tw-font-bold tw-mb-4">Course progress</h2>
            <ProgressBar percent={courseProgress.percent}
              label={`${courseProgress.completedModules} of ${courseProgress.totalModules} modules complete`} />
          </GlassCard>
          <GlassCard aria-label="Weak skills">
            <h2 className="tw-font-display tw-text-xl tw-font-bold tw-mb-4">Weak skills</h2>
            {weakSkills.length === 0
              ? <EmptyState icon="bi-bullseye" title="No weak skills flagged" message="Weak-skill signals appear as this student completes scored work." />
              : (
                <div className="tw-grid tw-gap-4">
                  {weakSkills.map((skill) => <SkillScore key={skill.key} skill={skill} />)}
                </div>
              )}
          </GlassCard>
          {skills.length > 0 && (
            <GlassCard aria-label="All skill scores">
              <h2 className="tw-font-display tw-text-xl tw-font-bold tw-mb-4">Skill scores</h2>
              <div className="tw-grid tw-gap-4 sm:tw-grid-cols-2">
                {skills.map((skill) => <SkillScore key={skill.key} skill={skill} />)}
              </div>
            </GlassCard>
          )}
        </div>
        <GlassCard aria-label="Submissions">
          <h2 className="tw-font-display tw-text-xl tw-font-bold tw-mb-4">Submissions</h2>
          {submissions.length === 0 ? (
            <EmptyState icon="bi-journal-check" title="No submissions yet"
              message="This student has not submitted any assignments yet." />
          ) : (
            <ul className="tw-grid tw-gap-3">
              {submissions.map((submission) => (
                <li key={submission.id}
                  className="tw-rounded-lasak tw-border tw-border-solid tw-border-outlineVariant tw-bg-containerLow tw-p-4">
                  <div className="tw-flex tw-flex-wrap tw-items-center tw-gap-2">
                    <p className="tw-font-semibold tw-text-sm tw-flex-1 tw-min-w-[160px]">{submission.assignmentTitle}</p>
                    <StatusChip status={submission.status} />
                  </div>
                  {submission.marks != null && (
                    <p className="tw-text-sm tw-text-muted tw-mt-1.5">
                      Marks: <span className="tw-font-mono tw-tabular-nums">{submission.marks}</span>
                    </p>
                  )}
                  {submission.text && (
                    <p className="tw-text-sm tw-mt-1.5 tw-whitespace-pre-wrap">{submission.text}</p>
                  )}
                  {submission.url && (
                    <p className="tw-text-sm tw-mt-1.5">
                      <a href={submission.url} target="_blank" rel="noreferrer" className="tw-text-primary tw-underline">
                        <i className="bi bi-box-arrow-up-right tw-mr-1.5" aria-hidden="true" />{submission.url}
                      </a>
                    </p>
                  )}
                  {(submission.hasFile || submission.fileName) && (
                    <p className="tw-mt-2">
                      <SubmissionFileButton submission={submission} simulated={data.simulated} />
                    </p>
                  )}
                  {submission.feedback && (
                    <p className="tw-text-sm tw-text-muted tw-mt-1.5 tw-whitespace-pre-wrap">{submission.feedback}</p>
                  )}
                </li>
              ))}
            </ul>
          )}
          <div className="tw-mt-4">
            <Button to="/staff" variant="ghost">
              <i className="bi bi-inbox" aria-hidden="true" /> Open review queue
            </Button>
          </div>
        </GlassCard>
      </div>
    </AppShell>
  );
}
