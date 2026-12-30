import React, { useEffect, useState } from 'react';
import { useParams, useSearchParams } from 'react-router-dom';
import AppShell from '../components/AppShell';
import {
  Button, Chip, DataSourceBadge, EmptyState, ErrorState, Field, GlassCard,
  LoadingSkeleton, Notice, Stars, StatusChip, TextArea, handleTabListKeyDown,
} from '../components/primitives';
import { BookmarkToggle, useBookmarks } from '../components/StudentPolish';
import { useLasakData } from '../hooks/useLasakData';
import {
  completeTopicStep, getModule, getTopicActivities, getTopicDetail,
  getStoredRole, isTrainerRole, saveTopicNotes,
} from '../services/lasakApi';
import VideoPlayer from '../components/VideoPlayer';

// Topic learning shell (Increment 3). Each topic expands into its six steps
// (learn → watch → explore → practice → challenge → results) with real
// lesson content, notes, video progress and activity links from the API.
// Step completion keeps Increment 2 behaviour: only the next incomplete
// step can be completed, via the real API, and demo data never fakes a
// completion, note save, video progress or XP award.
const STEPS = [
  { key: 'learn', label: 'Learn', icon: 'bi-book' },
  { key: 'watch', label: 'Watch', icon: 'bi-play-circle' },
  { key: 'explore', label: 'Explore', icon: 'bi-compass' },
  { key: 'practice', label: 'Practice', icon: 'bi-pencil-square' },
  { key: 'challenge', label: 'Challenge', icon: 'bi-controller' },
  { key: 'results', label: 'Results', icon: 'bi-clipboard-check' },
];

const sameId = (a, b) => a != null && b != null && String(a) === String(b);

function topicStateChip(topic) {
  if (topic.state === 'completed') return <Chip icon="bi-check-circle-fill" tone="tw-text-success tw-border-outlineVariant">Completed</Chip>;
  if (topic.state === 'locked') return <Chip icon="bi-lock-fill" tone="tw-text-muted tw-border-outlineVariant">Locked</Chip>;
  return <Chip icon="bi-play-fill">Current</Chip>;
}

function lessonStep(lesson) {
  const kind = String(lesson.kind || lesson.type || '').toLowerCase();
  if (kind.includes('watch') || kind.includes('video')) return 'watch';
  if (kind.includes('explore') || kind.includes('resource') || kind.includes('example')) return 'explore';
  return 'learn';
}

function BodyText({ text }) {
  if (!text) return null;
  return String(text).split(/\n{2,}/).map((paragraph, i) => (
    <p key={i} className="tw-text-sm tw-text-muted tw-mb-3 tw-whitespace-pre-wrap">
      {paragraph.replace(/^#{1,6}\s+/, '').replace(/\*\*([^*]+)\*\*/g, '$1')}
    </p>
  ));
}

function ResourceList({ resources }) {
  if (!resources?.length) return null;
  return (
    <ul className="tw-grid tw-gap-2 tw-mt-3">
      {resources.map((resource, i) => {
        const url = typeof resource === 'string' ? resource : resource.url || resource.href;
        const label = typeof resource === 'string' ? resource : resource.title || resource.label || url;
        return (
          <li key={i} className="tw-text-sm">
            {url ? (
              <a href={url} target="_blank" rel="noreferrer" className="tw-text-primary tw-underline">
                <i className="bi bi-box-arrow-up-right tw-mr-1.5" aria-hidden="true" />{label}
              </a>
            ) : (
              <span className="tw-text-muted"><i className="bi bi-link-45deg tw-mr-1.5" aria-hidden="true" />{label}</span>
            )}
          </li>
        );
      })}
    </ul>
  );
}

function LessonContent({ lesson }) {
  return (
    <div className="tw-rounded-lasak tw-border tw-border-solid tw-border-outlineVariant tw-bg-containerLow tw-p-4">
      {lesson.title && <h4 className="tw-font-display tw-font-bold tw-mb-2">{lesson.title}</h4>}
      {lesson.concept && <p className="tw-text-sm tw-mb-3">{lesson.concept}</p>}
      <BodyText text={lesson.bodyMd || lesson.body || lesson.content || lesson.description} />
      {Array.isArray(lesson.keyPoints) && lesson.keyPoints.length > 0 && (
        <div className="tw-mb-3">
          <p className="tw-text-sm tw-font-semibold tw-mb-1.5">Key points</p>
          <ul className="tw-grid tw-gap-1.5">
            {lesson.keyPoints.map((point, i) => (
              <li key={i} className="tw-text-sm tw-text-muted tw-flex tw-gap-2">
                <i className="bi bi-check2 tw-text-tertiary tw-mt-0.5" aria-hidden="true" />
                <span>{typeof point === 'string' ? point : point.text || point.label || ''}</span>
              </li>
            ))}
          </ul>
        </div>
      )}
      {lesson.example && (
        <div className="tw-rounded-lasak tw-border tw-border-solid tw-border-outlineVariant tw-bg-container tw-p-3 tw-mb-1">
          <p className="tw-text-sm tw-font-semibold tw-mb-1">
            <i className="bi bi-lightbulb tw-text-gold tw-mr-1.5" aria-hidden="true" />Worked example
          </p>
          <p className="tw-text-sm tw-text-muted tw-whitespace-pre-wrap">
            {typeof lesson.example === 'string' ? lesson.example : lesson.example.text || ''}
          </p>
        </div>
      )}
      <ResourceList resources={lesson.resources} />
    </div>
  );
}

// Watch step (Increment 8): VideoPlayer handles YouTube/Vimeo/direct
// playback, chapters, transcript, resume and progress saving via
// /lasak/lessons/<id>/video(.progress). With no video it shows the honest
// "No video yet" state plus lesson text, as before.
function WatchStep({ lessons, simulated }) {
  const watchLessons = lessons.filter((l) => lessonStep(l) === 'watch');
  const lesson = watchLessons.find((l) => l.videoUrl || l.video_url || l.video)
    || watchLessons[0]
    || lessons.find((l) => l.videoUrl || l.video_url || l.video)
    || null;
  const learnLesson = lessons.find((l) => lessonStep(l) === 'learn');
  const fallbackText = lesson?.concept || lesson?.bodyMd || lesson?.body
    || learnLesson?.concept || learnLesson?.bodyMd || learnLesson?.body || '';
  return (
    <VideoPlayer
      lessonId={lesson?.id ?? null}
      lesson={lesson}
      simulated={simulated}
      canEdit={isTrainerRole(getStoredRole())}
      fallbackText={fallbackText}
    />
  );
}

function ActivityLinks({ activities, kind, topic, moduleId, loading, error, onRetry }) {
  if (loading) return <LoadingSkeleton rows={1} label={`Loading ${kind} activities`} />;
  if (error) {
    return (
      <div className="tw-grid tw-gap-3 tw-justify-items-start" role="alert">
        <Notice>Could not load {kind} activities: {error.message}</Notice>
        {onRetry && (
          <Button variant="ghost" onClick={onRetry}>
            <i className="bi bi-arrow-clockwise" aria-hidden="true" /> Try again
          </Button>
        )}
      </div>
    );
  }
  const matching = activities.filter((a) => (a.kind || 'practice') === kind);
  if (matching.length === 0) {
    return (
      <EmptyState icon={kind === 'challenge' ? 'bi-controller' : 'bi-pencil-square'}
        title={`No ${kind} activity yet`}
        message={`A ${kind} activity has not been published for this topic yet. Finish the other steps and check back.`} />
    );
  }
  return (
    <ul className="tw-grid tw-gap-3">
      {matching.map((activity) => (
        <li key={activity.id}
          className="tw-rounded-lasak tw-border tw-border-solid tw-border-outlineVariant tw-bg-containerLow tw-p-4 tw-grid tw-gap-2">
          <div className="tw-flex tw-flex-wrap tw-items-center tw-gap-2">
            <p className="tw-font-semibold tw-flex-1 tw-min-w-[180px]">{activity.title}</p>
            {activity.passed && <StatusChip status="passed" />}
          </div>
          {activity.instructions && <p className="tw-text-sm tw-text-muted">{activity.instructions}</p>}
          <div className="tw-flex tw-flex-wrap tw-gap-2">
            <Chip icon="bi-check2-circle">Pass {activity.passingScore}%</Chip>
            <Chip icon="bi-stars">{activity.xpReward} XP</Chip>
            <Chip icon="bi-arrow-repeat">
              {activity.attemptsUsed}{activity.maxAttempts != null ? `/${activity.maxAttempts}` : ''} attempts
            </Chip>
            {activity.bestScore != null && <Chip icon="bi-trophy">Best {activity.bestScore}%</Chip>}
          </div>
          <div>
            <Button to={`/${kind}/${activity.id}?topicId=${encodeURIComponent(topic.id)}&moduleId=${encodeURIComponent(moduleId)}`}>
              <i className={`bi ${kind === 'challenge' ? 'bi-controller' : 'bi-pencil-square'}`} aria-hidden="true" />
              {activity.attemptsUsed > 0 ? `Retry ${kind}` : `Start ${kind}`}
            </Button>
          </div>
        </li>
      ))}
    </ul>
  );
}

function ResultsStep({ activities, loading, error, completed, totalSteps, onRetry }) {
  if (loading) return <LoadingSkeleton rows={1} label="Loading results" />;
  if (error) {
    return (
      <div className="tw-grid tw-gap-3 tw-justify-items-start" role="alert">
        <Notice>Could not load results: {error.message}</Notice>
        {onRetry && (
          <Button variant="ghost" onClick={onRetry}>
            <i className="bi bi-arrow-clockwise" aria-hidden="true" /> Try again
          </Button>
        )}
      </div>
    );
  }
  if (activities.length === 0) {
    return (
      <EmptyState icon="bi-clipboard-check" title="No scored activities yet"
        message={`Results appear here once practice or challenge activities are published. Steps complete so far: ${completed} of ${totalSteps}.`} />
    );
  }
  return (
    <div className="tw-grid tw-gap-3">
      <p className="tw-text-sm tw-text-muted">
        Steps complete: <span className="tw-font-mono tw-tabular-nums">{completed}</span> of{' '}
        <span className="tw-font-mono tw-tabular-nums">{totalSteps}</span>
      </p>
      <ul className="tw-grid tw-gap-3">
        {activities.map((activity) => (
          <li key={activity.id}
            className="tw-rounded-lasak tw-border tw-border-solid tw-border-outlineVariant tw-bg-containerLow tw-p-4">
            <div className="tw-flex tw-flex-wrap tw-items-center tw-gap-2">
              <p className="tw-font-semibold tw-flex-1 tw-min-w-[180px]">{activity.title}</p>
              <StatusChip status={activity.passed ? 'passed' : activity.attemptsUsed > 0 ? 'failed' : 'not_submitted'} />
            </div>
            <div className="tw-flex tw-flex-wrap tw-items-center tw-gap-3 tw-mt-2 tw-text-sm tw-text-muted">
              <span>Best score: <span className="tw-font-mono tw-tabular-nums">{activity.bestScore != null ? `${activity.bestScore}%` : '—'}</span></span>
              {activity.stars != null && <Stars count={activity.stars} label={`${activity.stars} of 3 stars`} />}
              <span>
                Attempts: <span className="tw-font-mono tw-tabular-nums">{activity.attemptsUsed}</span>
                {activity.maxAttempts != null && <> of <span className="tw-font-mono tw-tabular-nums">{activity.maxAttempts}</span></>}
              </span>
              <span>Pass mark: <span className="tw-font-mono tw-tabular-nums">{activity.passingScore}%</span></span>
            </div>
          </li>
        ))}
      </ul>
    </div>
  );
}

function NotesPanel({ topic, initialNotes }) {
  const [notes, setNotes] = useState(initialNotes || '');
  const [saving, setSaving] = useState(false);
  const [notice, setNotice] = useState(null);

  useEffect(() => { setNotes(initialNotes || ''); }, [topic.id, initialNotes]);

  const handleSave = async () => {
    if (saving) return;
    setSaving(true);
    setNotice(null);
    try {
      const result = await saveTopicNotes(topic.id, notes);
      setNotes(result.notes);
      setNotice({ tone: 'success', message: 'Notes saved.' });
    } catch (saveError) {
      setNotice({
        tone: 'error',
        message: `Could not save notes: ${saveError?.message || 'something went wrong.'} Notes need the live API — they are not stored on this device.`,
      });
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="tw-mt-5 tw-rounded-lasak tw-border tw-border-solid tw-border-outlineVariant tw-bg-containerLow tw-p-4">
      <Field label="My notes for this topic" htmlFor={`notes-${topic.id}`}
        hint="Saved to your account via the API.">
        <TextArea id={`notes-${topic.id}`} value={notes} rows={4}
          onChange={(e) => setNotes(e.target.value)}
          placeholder="Key ideas, questions, examples to remember…" />
      </Field>
      <div className="tw-flex tw-flex-wrap tw-items-center tw-gap-3 tw-mt-3">
        <Button variant="ghost" onClick={handleSave} disabled={saving}>
          <i className={`bi ${saving ? 'bi-arrow-repeat tw-animate-spin' : 'bi-save'}`} aria-hidden="true" />
          {saving ? 'Saving…' : 'Save notes'}
        </Button>
      </div>
      {notice && <div className="tw-mt-3"><Notice tone={notice.tone}>{notice.message}</Notice></div>}
    </div>
  );
}

function TopicDetailPanel({
  topic, moduleId, simulated, completed, nextStep, pendingStep, onCompleteStep, initialStep = null,
}) {
  const [activeStep, setActiveStep] = useState(
    STEPS.some((step) => step.key === initialStep) ? initialStep : null,
  );
  const [reloadKey, setReloadKey] = useState(0);
  const [detail, setDetail] = useState({ status: 'loading', data: null, error: null });
  const [activitiesState, setActivitiesState] = useState({ status: 'loading', activities: [], error: null });

  const currentStep = activeStep || nextStep?.key || 'learn';

  useEffect(() => {
    let cancelled = false;
    setDetail({ status: 'loading', data: null, error: null });
    setActivitiesState({ status: 'loading', activities: [], error: null });
    getTopicDetail(topic, { allowDemoFallback: simulated })
      .then((data) => { if (!cancelled) setDetail({ status: 'ready', data, error: null }); })
      .catch((error) => { if (!cancelled) setDetail({ status: 'error', data: null, error }); });
    getTopicActivities(topic.id, { allowDemoFallback: simulated })
      .then((data) => { if (!cancelled) setActivitiesState({ status: 'ready', activities: data.activities, error: null }); })
      .catch((error) => { if (!cancelled) setActivitiesState({ status: 'error', activities: [], error }); });
    return () => { cancelled = true; };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [topic.id, simulated, reloadKey]);

  const lessons = detail.data?.topic.lessons || [];
  const lessonsFor = (step) => lessons.filter((lesson) => lessonStep(lesson) === step);
  const stepIndex = STEPS.findIndex((s) => s.key === currentStep);
  const isCompleted = completed.has(currentStep);
  const isNext = nextStep?.key === currentStep;
  const isPending = pendingStep === `${topic.id}:${currentStep}`;

  const renderStepContent = () => {
    if (currentStep === 'practice' || currentStep === 'challenge') {
      return (
        <ActivityLinks kind={currentStep} topic={topic} moduleId={moduleId}
          activities={activitiesState.activities}
          loading={activitiesState.status === 'loading'}
          error={activitiesState.error}
          onRetry={() => setReloadKey((k) => k + 1)} />
      );
    }
    if (currentStep === 'results') {
      return (
        <ResultsStep activities={activitiesState.activities}
          loading={activitiesState.status === 'loading'}
          error={activitiesState.error}
          onRetry={() => setReloadKey((k) => k + 1)}
          completed={completed.size} totalSteps={STEPS.length} />
      );
    }
    if (detail.status === 'loading') return <LoadingSkeleton rows={2} label="Loading lesson content" />;
    if (detail.status === 'error') {
      return (
        <div className="tw-grid tw-gap-3 tw-justify-items-start" role="alert">
          <Notice>Could not load lesson content: {detail.error?.message || 'something went wrong.'}</Notice>
          <Button variant="ghost" onClick={() => setReloadKey((k) => k + 1)}>
            <i className="bi bi-arrow-clockwise" aria-hidden="true" /> Try again
          </Button>
        </div>
      );
    }
    if (currentStep === 'watch') return <WatchStep lessons={lessons} simulated={simulated} />;
    const stepLessons = lessonsFor(currentStep);
    if (stepLessons.length === 0) {
      return (
        <EmptyState icon={STEPS[stepIndex].icon}
          title={`No ${STEPS[stepIndex].label.toLowerCase()} content yet`}
          message="Content for this step has not been published for this topic yet." />
      );
    }
    return (
      <div className="tw-grid tw-gap-3">
        {stepLessons.map((lesson, i) => <LessonContent key={lesson.id ?? i} lesson={lesson} />)}
      </div>
    );
  };

  return (
    <div className="tw-mt-4">
      <div className="tw-flex tw-flex-wrap tw-gap-1.5" role="tablist"
        aria-label={`Steps for ${topic.title}`} onKeyDown={handleTabListKeyDown}>
        {STEPS.map((step, i) => {
          const done = completed.has(step.key);
          const active = currentStep === step.key;
          return (
            <button key={step.key} type="button" role="tab" aria-selected={active}
              id={`topic-${topic.id}-tab-${step.key}`}
              aria-controls={`topic-${topic.id}-panel`}
              tabIndex={active ? 0 : -1}
              onClick={() => setActiveStep(step.key)}
              aria-label={`${step.label}${done ? ' (completed)' : nextStep?.key === step.key ? ' (current step)' : ''}`}
              className={`tw-inline-flex tw-items-center tw-gap-1.5 tw-min-h-[44px] tw-px-3.5 tw-py-2 tw-rounded-lasak tw-border tw-border-solid tw-text-sm tw-font-semibold ${active ? 'tw-border-primary tw-bg-primaryContainer tw-text-white' : done ? 'tw-border-success tw-text-success tw-bg-container' : 'tw-border-outlineVariant tw-text-muted tw-bg-containerLow hover:tw-border-primary hover:tw-text-ink'}`}>
              <i className={`bi ${done ? 'bi-check-circle-fill' : step.icon}`} aria-hidden="true" />
              {i + 1}. {step.label}
            </button>
          );
        })}
      </div>

      <div role="tabpanel" id={`topic-${topic.id}-panel`}
        aria-labelledby={`topic-${topic.id}-tab-${currentStep}`}
        aria-label={`${STEPS[stepIndex].label} step`} className="tw-mt-4">
        {renderStepContent()}
      </div>

      <div className="tw-flex tw-flex-wrap tw-items-center tw-gap-3 tw-mt-4">
        {simulated ? (
          <p className="tw-text-sm tw-text-muted">
            <i className="bi bi-flask tw-mr-1.5" aria-hidden="true" />
            Simulated demo preview — sign in with live data to complete steps and earn XP.
          </p>
        ) : isCompleted ? (
          <Chip icon="bi-check-circle-fill" tone="tw-text-success tw-border-outlineVariant">
            {STEPS[stepIndex].label} completed
          </Chip>
        ) : isNext ? (
          <Button onClick={() => onCompleteStep(topic, STEPS[stepIndex])} disabled={Boolean(pendingStep)}>
            <i className={`bi ${isPending ? 'bi-arrow-repeat tw-animate-spin' : 'bi-check2-circle'}`} aria-hidden="true" />
            {isPending ? 'Saving…' : `Mark ${STEPS[stepIndex].label} complete`}
          </Button>
        ) : (
          <p className="tw-text-sm tw-text-muted">
            <i className="bi bi-lock-fill tw-mr-1.5" aria-hidden="true" />
            Complete {nextStep ? nextStep.label : 'the previous steps'} first to unlock completing this step. You can still read ahead.
          </p>
        )}
      </div>

      <NotesPanel topic={topic} initialNotes={detail.data?.topic.notes || topic.notes || ''} />
    </div>
  );
}

export default function TopicShell() {
  const { moduleId } = useParams();
  const [searchParams] = useSearchParams();
  const deepLinkTopicId = searchParams.get('topicId') || searchParams.get('topic_id');
  const deepLinkStep = searchParams.get('step');
  const bookmarksState = useBookmarks();
  const { status, data, error, retry } = useLasakData(() => getModule(moduleId), [moduleId]);
  const [local, setLocal] = useState(null);
  const [pendingStep, setPendingStep] = useState(null);
  const [notice, setNotice] = useState(null);
  const [expandedId, setExpandedId] = useState(null);

  useEffect(() => {
    setPendingStep(null); setNotice(null); setExpandedId(null);
  }, [moduleId]);

  if (status === 'loading') return <AppShell><LoadingSkeleton rows={3} label="Loading module" /></AppShell>;
  if (status === 'error') return <AppShell><ErrorState message={error?.message} onRetry={retry} /></AppShell>;

  const view = local?.base === data ? local.value : data;
  const m = view.module;
  const topics = Array.isArray(m.topics) ? m.topics : [];
  const simulated = Boolean(view.simulated);
  const moduleLocked = m.state === 'locked';
  const moduleLockedReason = m.isBoss
    ? 'Boss challenge unlocks after completing earlier modules.'
    : 'Complete the previous module to unlock this one.';
  const defaultExpanded = topics.find((t) => sameId(t.id, deepLinkTopicId) && t.state !== 'locked')?.id
    ?? topics.find((t) => t.state === 'current')?.id
    ?? topics.find((t) => t.state !== 'locked')?.id
    ?? null;
  const expanded = expandedId === 'none' ? null : (expandedId ?? defaultExpanded);

  const handleCompleteStep = async (topic, step) => {
    const pendingKey = `${topic.id}:${step.key}`;
    if (pendingStep) return;
    setPendingStep(pendingKey);
    setNotice(null);
    try {
      const result = await completeTopicStep(topic.id, step.key);
      const stepsCompleted = STEPS
        .map((s) => s.key)
        .filter((k) => k === step.key
          || (topic.stepsCompleted || []).includes(k)
          || result.stepsCompleted.includes(k));
      const updatedTopics = topics.map((t) => {
        if (sameId(t.id, topic.id)) {
          return {
            ...t,
            stepsCompleted,
            state: result.topicState || (stepsCompleted.length === STEPS.length ? 'completed' : 'current'),
          };
        }
        if (sameId(t.id, result.unlockedTopicId) && t.state === 'locked') {
          return { ...t, state: 'current' };
        }
        return t;
      });
      setLocal({
        base: data,
        value: {
          ...view,
          student: result.xpTotal == null ? view.student : { ...view.student, xp: result.xpTotal },
          module: { ...m, state: result.moduleState || m.state, topics: updatedTopics },
        },
      });
      const unlockNote = result.unlockedTopicId
        ? ' Next topic unlocked.'
        : result.unlockedModuleId
          ? ' Next module unlocked — find it on the World Map.'
          : '';
      setNotice({
        tone: 'success',
        message: result.alreadyCompleted
          ? `${step.label} was already completed — no extra XP awarded.${unlockNote}`
          : result.xpAwarded > 0
            ? `+${result.xpAwarded} XP awarded for completing ${step.label}.${unlockNote}`
            : `${step.label} completed.${unlockNote}`,
      });
    } catch (completeError) {
      setNotice({
        tone: 'error',
        message: `Could not complete ${step.label}: ${completeError?.message || 'something went wrong.'} Try again.`,
      });
    } finally {
      setPendingStep(null);
    }
  };

  const totalSteps = topics.length * STEPS.length;
  const completedSteps = topics.reduce(
    (sum, t) => sum + (t.state === 'completed' ? STEPS.length : (t.stepsCompleted || []).length),
    0,
  );
  const moduleCode = m.code || String(moduleId).replace(/^module-/i, '');

  return (
    <AppShell student={view.student}>
      <Button to="/map" variant="ghost" className="tw-mb-4"><i className="bi bi-arrow-left" aria-hidden="true" /> Back to World Map</Button>
      <div className="tw-flex tw-flex-wrap tw-items-start tw-gap-3 tw-mb-6">
        <div className="tw-flex-1 tw-min-w-[220px]">
          <p className="tw-font-mono tw-text-xs tw-text-secondary">{view.phase.title} · Module {m.code} · {m.subtitle}</p>
          <h1 className="tw-font-display tw-text-3xl sm:tw-text-4xl tw-font-bold tw-mt-1">{m.title}</h1>
          {m.description && <p className="tw-text-muted tw-mt-2">{m.description}</p>}
        </div>
        <DataSourceBadge simulated={simulated} fallbackReason={view.fallbackReason} />
      </div>

      {notice && <div className="tw-mb-4"><Notice tone={notice.tone}>{notice.message}</Notice></div>}

      <GlassCard aria-label="Learning steps" className="tw-mb-4">
        <h2 className="tw-font-display tw-text-xl tw-font-bold tw-mb-4">How This Module Works</h2>
        <ol className="tw-grid tw-gap-3 sm:tw-grid-cols-2 lg:tw-grid-cols-3">
          {STEPS.map((s, i) => (
            <li key={s.key} className="tw-rounded-lasak tw-border tw-border-solid tw-border-outlineVariant tw-bg-containerLow tw-p-4">
              <p className="tw-font-semibold"><i className={`bi ${s.icon} tw-text-primary tw-mr-2`} aria-hidden="true" />{i + 1}. {s.label}</p>
              <p className="tw-text-sm tw-text-muted tw-mt-1">
                {{
                  learn: 'Read the core concept, key points and a worked example.',
                  watch: 'Watch the video lesson and save your progress.',
                  explore: 'Dig into examples and resources.',
                  practice: 'Answer practice questions and get instant feedback.',
                  challenge: 'Take on the scored challenge activity.',
                  results: 'See your best scores, stars and attempts.',
                }[s.key]}
              </p>
            </li>
          ))}
        </ol>
        <div className="tw-flex tw-flex-wrap tw-items-center tw-gap-3 tw-mt-4">
          <p className="tw-text-sm tw-text-muted tw-flex-1 tw-min-w-[220px]">
            {simulated
              ? 'Simulated demo preview — open a topic to see the lesson format. Sign in with live data to earn XP.'
              : `Work through each topic's steps in order. Progress so far: ${completedSteps} of ${totalSteps} steps complete.`}
          </p>
          <Button to={`/boss/${moduleId}`} variant="ghost">
            <i className="bi bi-trophy" aria-hidden="true" /> Boss challenge
          </Button>
          {moduleCode === '06' && (
            <Button to="/simulate/google-ads">
              <i className="bi bi-bullseye" aria-hidden="true" /> Google Ads simulator
            </Button>
          )}
        </div>
      </GlassCard>

      {topics.length === 0 ? (
        <GlassCard>
          <EmptyState icon="bi-journal-x" title="No topics yet" message="Topics for this module have not been published yet. Check the World Map for other modules." />
        </GlassCard>
      ) : (
        <div className="tw-grid tw-gap-4">
          {topics.map((t, i) => {
            const completed = new Set(t.state === 'completed' ? STEPS.map((s) => s.key) : (t.stepsCompleted || []));
            const nextStep = STEPS.find((s) => !completed.has(s.key)) || null;
            const topicLocked = moduleLocked || t.state === 'locked';
            const lockedReason = moduleLocked
              ? moduleLockedReason
              : 'Complete the previous topic to unlock this one.';
            const isExpanded = sameId(expanded, t.id);
            return (
              <GlassCard key={t.id} aria-label={`Topic ${i + 1}: ${t.title}`}>
                <div className="tw-flex tw-flex-wrap tw-items-center tw-gap-3">
                  <h2 className="tw-font-display tw-text-lg tw-font-bold tw-flex-1 tw-min-w-[200px]">{i + 1}. {t.title}</h2>
                  {topicStateChip(t)}
                  <Chip icon="bi-clock"><span className="tw-font-mono tw-tabular-nums">{t.estMinutes}</span> min</Chip>
                  <Chip icon="bi-stars"><span className="tw-font-mono tw-tabular-nums">{t.xpReward}</span> XP</Chip>
                  <Chip icon="bi-list-check">
                    <span className="tw-font-mono tw-tabular-nums">{completed.size}</span>/{STEPS.length} steps
                  </Chip>
                  <BookmarkToggle topicId={t.id} topicTitle={t.title}
                    bookmarksState={bookmarksState} compact />
                </div>
                {typeof t.description === 'string' && t.description && (
                  <p className="tw-text-sm tw-text-muted tw-mt-2">{t.description}</p>
                )}
                {(Array.isArray(t.objectives) ? t.objectives : []).length > 0 && (
                  <ul className="tw-mt-3 tw-grid tw-gap-1.5">
                    {t.objectives.map((o) => (
                      <li key={o} className="tw-text-sm tw-text-muted tw-flex tw-gap-2">
                        <i className="bi bi-check2 tw-text-tertiary tw-mt-0.5" aria-hidden="true" /><span>{o}</span>
                      </li>
                    ))}
                  </ul>
                )}
                {topicLocked ? (
                  <p className="tw-text-sm tw-text-muted tw-mt-4">
                    <i className="bi bi-lock-fill tw-mr-1.5" aria-hidden="true" />{lockedReason}
                  </p>
                ) : (
                  <>
                    <div className="tw-mt-4">
                      <Button variant={isExpanded ? 'ghost' : 'primary'}
                        onClick={() => setExpandedId(isExpanded ? 'none' : t.id)}
                        aria-expanded={isExpanded}
                        aria-label={`${isExpanded ? 'Close' : 'Open'} lesson for ${t.title}`}>
                        <i className={`bi ${isExpanded ? 'bi-chevron-up' : 'bi-book'}`} aria-hidden="true" />
                        {isExpanded ? 'Close lesson' : completed.size > 0 ? 'Continue lesson' : 'Open lesson'}
                      </Button>
                    </div>
                    {isExpanded && (
                      <TopicDetailPanel
                        topic={t} moduleId={moduleId} simulated={simulated}
                        completed={completed} nextStep={nextStep}
                        pendingStep={pendingStep} onCompleteStep={handleCompleteStep}
                        initialStep={sameId(t.id, deepLinkTopicId) ? deepLinkStep : null}
                      />
                    )}
                  </>
                )}
              </GlassCard>
            );
          })}
        </div>
      )}
    </AppShell>
  );
}
