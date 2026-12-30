import React, { useMemo, useState } from 'react';
import { useParams, useSearchParams } from 'react-router-dom';
import AppShell from '../components/AppShell';
import {
  Button, Chip, DataSourceBadge, EmptyState, ErrorState, GlassCard,
  LoadingSkeleton, Notice, Select, Stars, StatusChip,
} from '../components/primitives';
import { useLasakData } from '../hooks/useLasakData';
import { getActivity, scoreDemoActivity, submitActivityAttempt } from '../services/lasakApi';

// Practice / Challenge activity. Real attempts go to the API and errors are
// shown as errors. The labelled demo activity is scored locally (XP 0,
// not saved) so the format can be previewed offline.
function initialAnswers(activity) {
  const answers = {};
  activity.questions.forEach((q) => {
    if (q.type === 'ordering') answers[q.id] = q.items.map((item) => item.id);
    else if (q.type === 'matching') answers[q.id] = {};
    else answers[q.id] = '';
  });
  return answers;
}

function isAnswered(q, answer) {
  if (q.type === 'matching') return q.left.every((l) => answer?.[l.id]);
  if (q.type === 'ordering') return Array.isArray(answer) && answer.length === q.items.length;
  return answer !== '' && answer != null;
}

export default function ActivityPage({ kind = 'practice' }) {
  const { activityId } = useParams();
  const [searchParams] = useSearchParams();
  const topicId = searchParams.get('topicId');
  const moduleId = searchParams.get('moduleId');
  const { status, data, error, retry } = useLasakData(
    () => getActivity(activityId, topicId), [activityId, topicId],
  );
  const [answers, setAnswers] = useState(null);
  const [result, setResult] = useState(null);
  const [submitting, setSubmitting] = useState(false);
  const [submitError, setSubmitError] = useState(null);

  const activity = data?.activity;
  const currentAnswers = useMemo(
    () => (activity ? (answers || initialAnswers(activity)) : {}),
    [activity, answers],
  );

  if (status === 'loading') return <AppShell><LoadingSkeleton rows={4} label="Loading activity" /></AppShell>;
  if (status === 'error') return <AppShell><ErrorState message={error?.message} onRetry={retry} /></AppShell>;

  const simulated = Boolean(data.simulated);
  const attemptsUsed = result?.attempt.attemptsUsed ?? activity.attemptsUsed;
  const attemptsLeft = activity.maxAttempts == null ? null : Math.max(0, activity.maxAttempts - attemptsUsed);
  const canRetry = simulated || attemptsLeft == null || attemptsLeft > 0;
  const backTo = moduleId ? `/learn/${moduleId}` : '/map';
  const unanswered = activity.questions.filter((q) => !isAnswered(q, currentAnswers[q.id]));

  const setAnswer = (qid, value) => setAnswers({ ...currentAnswers, [qid]: value });

  const moveItem = (q, index, delta) => {
    const order = [...currentAnswers[q.id]];
    const target = index + delta;
    if (target < 0 || target >= order.length) return;
    [order[index], order[target]] = [order[target], order[index]];
    setAnswer(q.id, order);
  };

  const handleSubmit = async () => {
    if (submitting) return;
    setSubmitting(true);
    setSubmitError(null);
    try {
      if (simulated) {
        setResult(scoreDemoActivity(activity, currentAnswers));
      } else {
        setResult(await submitActivityAttempt(activity.id, currentAnswers));
      }
    } catch (submitErr) {
      setSubmitError(`Could not submit your attempt: ${submitErr?.message || 'something went wrong.'} Your answers are still here — try again.`);
    } finally {
      setSubmitting(false);
    }
  };

  const handleRetry = () => {
    setResult(null);
    setAnswers(initialAnswers(activity));
    setSubmitError(null);
  };

  const feedbackByQuestion = new Map((result?.attempt.feedback || []).map((f) => [String(f.questionId), f]));

  return (
    <AppShell>
      <Button to={backTo} variant="ghost" className="tw-mb-4">
        <i className="bi bi-arrow-left" aria-hidden="true" /> Back to topic
      </Button>
      <div className="tw-flex tw-flex-wrap tw-items-start tw-gap-3 tw-mb-6">
        <div className="tw-flex-1 tw-min-w-[220px]">
          <p className="tw-font-mono tw-text-xs tw-text-secondary tw-uppercase">
            {activity.kind || kind} activity
          </p>
          <h1 className="tw-font-display tw-text-3xl sm:tw-text-4xl tw-font-bold tw-mt-1">{activity.title}</h1>
          {activity.instructions && <p className="tw-text-muted tw-mt-2">{activity.instructions}</p>}
        </div>
        <DataSourceBadge simulated={simulated} fallbackReason={data.fallbackReason} />
      </div>

      <div className="tw-flex tw-flex-wrap tw-gap-2 tw-mb-4">
        <Chip icon="bi-check2-circle">Pass mark <span className="tw-font-mono tw-tabular-nums">{activity.passingScore}%</span></Chip>
        <Chip icon="bi-stars"><span className="tw-font-mono tw-tabular-nums">{simulated ? 0 : activity.xpReward}</span> XP{simulated ? ' (demo)' : ''}</Chip>
        <Chip icon="bi-arrow-repeat">
          Attempts <span className="tw-font-mono tw-tabular-nums">{attemptsUsed}</span>
          {activity.maxAttempts != null && <> of <span className="tw-font-mono tw-tabular-nums">{activity.maxAttempts}</span></>}
        </Chip>
        {activity.bestScore != null && (
          <Chip icon="bi-trophy">Best <span className="tw-font-mono tw-tabular-nums">{activity.bestScore}%</span></Chip>
        )}
        {activity.passed && <StatusChip status="passed" />}
      </div>

      {simulated && (
        <div className="tw-mb-4">
          <Notice tone="info">
            Simulated demo activity — scored on this device only. No XP is awarded and nothing is saved.
            Sign in with live data for the real activity.
          </Notice>
        </div>
      )}
      {submitError && <div className="tw-mb-4"><Notice>{submitError}</Notice></div>}

      {result ? (
        <div className="tw-grid tw-gap-4">
          <GlassCard aria-label="Activity result" className="tw-text-center tw-py-8">
            <p className="tw-font-mono tw-text-xs tw-text-secondary tw-uppercase">
              {result.demo ? 'Demo result — no XP, not saved' : 'Your result'}
            </p>
            <p className="tw-font-display tw-text-5xl tw-font-bold tw-mt-2 tw-tabular-nums">{result.attempt.scorePercent}%</p>
            <div className="tw-mt-2"><Stars count={result.attempt.stars} label={`${result.attempt.stars} of 3 stars`} /></div>
            <p className={`tw-font-semibold tw-mt-2 ${result.attempt.passed ? 'tw-text-success' : 'tw-text-error'}`}>
              {result.attempt.passed ? 'Passed — well done!' : `Not passed yet (pass mark ${activity.passingScore}%).`}
            </p>
            <div className="tw-flex tw-flex-wrap tw-justify-center tw-gap-2 tw-mt-4">
              <Chip icon="bi-stars">+<span className="tw-font-mono tw-tabular-nums">{result.attempt.xpAwarded}</span> XP</Chip>
              {result.attempt.bestScore != null && (
                <Chip icon="bi-trophy">Best <span className="tw-font-mono tw-tabular-nums">{result.attempt.bestScore}%</span></Chip>
              )}
              {attemptsLeft != null && !simulated && (
                <Chip icon="bi-arrow-repeat"><span className="tw-font-mono tw-tabular-nums">{attemptsLeft}</span> attempts left</Chip>
              )}
            </div>
            {result.attempt.weakSkills.length > 0 && (
              <div className="tw-mt-4">
                <p className="tw-text-sm tw-font-semibold tw-mb-2">Skills to revisit</p>
                <div className="tw-flex tw-flex-wrap tw-justify-center tw-gap-2">
                  {result.attempt.weakSkills.map((skill, i) => (
                    <Chip key={skill.key || skill.skillCode || i} icon="bi-bullseye" tone="tw-text-gold tw-border-gold">
                      {skill.label || skill.skillCode || skill.key || String(skill)}
                    </Chip>
                  ))}
                </div>
              </div>
            )}
            <div className="tw-flex tw-flex-wrap tw-justify-center tw-gap-3 tw-mt-6">
              {canRetry ? (
                <Button onClick={handleRetry}><i className="bi bi-arrow-repeat" aria-hidden="true" /> Try again</Button>
              ) : (
                <p className="tw-text-sm tw-text-muted">No attempts left for this activity. Review the feedback below and revisit the lesson.</p>
              )}
              <Button to={backTo} variant="ghost">Back to topic</Button>
            </div>
          </GlassCard>

          <GlassCard aria-label="Question feedback">
            <h2 className="tw-font-display tw-text-xl tw-font-bold tw-mb-4">Feedback</h2>
            {activity.questions.length === 0 ? (
              <EmptyState icon="bi-question-circle" title="No questions" message="This activity has no questions yet." />
            ) : (
              <ol className="tw-grid tw-gap-3">
                {activity.questions.map((q, i) => {
                  const feedback = feedbackByQuestion.get(String(q.id));
                  return (
                    <li key={q.id} className="tw-rounded-lasak tw-border tw-border-solid tw-border-outlineVariant tw-bg-containerLow tw-p-4">
                      <p className="tw-font-semibold tw-text-sm">
                        <i className={`bi ${feedback?.correct ? 'bi-check-circle-fill tw-text-success' : 'bi-x-circle-fill tw-text-error'} tw-mr-2`} aria-hidden="true" />
                        {i + 1}. {q.prompt}
                        <span className="tw-text-muted tw-font-normal">
                          {' '}({feedback ? `${feedback.pointsEarned}/${feedback.points}` : q.points} pts)
                        </span>
                      </p>
                      {feedback?.explanation && (
                        <p className="tw-text-sm tw-text-muted tw-mt-1.5">{feedback.explanation}</p>
                      )}
                    </li>
                  );
                })}
              </ol>
            )}
          </GlassCard>
        </div>
      ) : activity.questions.length === 0 ? (
        <GlassCard>
          <EmptyState icon="bi-question-circle" title="No questions yet"
            message="This activity has been published without questions. Check back soon or return to the topic." />
          <div className="tw-text-center tw-mt-2"><Button to={backTo} variant="ghost">Back to topic</Button></div>
        </GlassCard>
      ) : (
        <form onSubmit={(e) => { e.preventDefault(); handleSubmit(); }} className="tw-grid tw-gap-4">
          {activity.questions.map((q, i) => (
            <GlassCard key={q.id} as="fieldset" aria-label={`Question ${i + 1}`}>
              <legend className="tw-font-display tw-font-bold tw-text-base tw-float-left tw-w-full tw-mb-3">
                {i + 1}. {q.prompt}
                <span className="tw-text-muted tw-text-sm tw-font-normal"> · {q.points} pt{q.points === 1 ? '' : 's'}</span>
              </legend>
              <div className="tw-clear-both">
                {(q.type === 'mcq' || q.type === 'scenario') && (
                  <div className="tw-grid tw-gap-2" role="radiogroup" aria-label={`Options for question ${i + 1}`}>
                    {q.options.map((option) => {
                      const inputId = `${q.id}-${option.id}`;
                      const checked = String(currentAnswers[q.id]) === String(option.id);
                      return (
                        <label key={option.id} htmlFor={inputId}
                          className={`tw-flex tw-items-center tw-gap-3 tw-min-h-[48px] tw-px-4 tw-py-2.5 tw-rounded-lasak tw-border tw-border-solid tw-cursor-pointer tw-text-sm ${checked ? 'tw-border-primary tw-bg-primaryContainer/30' : 'tw-border-outlineVariant tw-bg-containerLow hover:tw-border-primary'}`}>
                          <input id={inputId} type="radio" name={`question-${q.id}`}
                            value={option.id} checked={checked}
                            onChange={() => setAnswer(q.id, option.id)}
                            className="tw-w-4 tw-h-4 tw-shrink-0" />
                          <span>{option.label}</span>
                        </label>
                      );
                    })}
                  </div>
                )}
                {q.type === 'matching' && (
                  <div className="tw-grid tw-gap-3">
                    {q.left.map((left) => {
                      const selectId = `${q.id}-match-${left.id}`;
                      return (
                        <div key={left.id} className="tw-grid tw-gap-1.5 sm:tw-grid-cols-2 sm:tw-items-center">
                          <label htmlFor={selectId} className="tw-text-sm tw-font-semibold">{left.label}</label>
                          <Select id={selectId}
                            value={currentAnswers[q.id]?.[left.id] || ''}
                            onChange={(e) => setAnswer(q.id, { ...currentAnswers[q.id], [left.id]: e.target.value })}
                            aria-label={`Match for ${left.label}`}>
                            <option value="">Choose a match…</option>
                            {q.right.map((right) => (
                              <option key={right.id} value={right.id}>{right.label}</option>
                            ))}
                          </Select>
                        </div>
                      );
                    })}
                  </div>
                )}
                {q.type === 'ordering' && (
                  <ol className="tw-grid tw-gap-2" aria-label={`Order for question ${i + 1}. Use the up and down buttons to reorder.`}>
                    {currentAnswers[q.id].map((itemId, index) => {
                      const item = q.items.find((entry) => String(entry.id) === String(itemId));
                      if (!item) return null;
                      return (
                        <li key={itemId}
                          className="tw-flex tw-items-center tw-gap-3 tw-min-h-[48px] tw-px-4 tw-py-2 tw-rounded-lasak tw-border tw-border-solid tw-border-outlineVariant tw-bg-containerLow tw-text-sm">
                          <span className="tw-font-mono tw-text-muted tw-tabular-nums" aria-hidden="true">{index + 1}.</span>
                          <span className="tw-flex-1">{item.label}</span>
                          <button type="button" disabled={index === 0}
                            onClick={() => moveItem(q, index, -1)}
                            aria-label={`Move "${item.label}" up`}
                            className="tw-w-10 tw-h-10 tw-rounded-lasak tw-text-muted hover:tw-text-ink hover:tw-bg-container disabled:tw-opacity-40">
                            <i className="bi bi-arrow-up" aria-hidden="true" />
                          </button>
                          <button type="button" disabled={index === currentAnswers[q.id].length - 1}
                            onClick={() => moveItem(q, index, 1)}
                            aria-label={`Move "${item.label}" down`}
                            className="tw-w-10 tw-h-10 tw-rounded-lasak tw-text-muted hover:tw-text-ink hover:tw-bg-container disabled:tw-opacity-40">
                            <i className="bi bi-arrow-down" aria-hidden="true" />
                          </button>
                        </li>
                      );
                    })}
                  </ol>
                )}
                {!['mcq', 'scenario', 'matching', 'ordering'].includes(q.type) && (
                  <p className="tw-text-sm tw-text-muted">
                    This question type ({q.type}) is not supported in this version yet.
                  </p>
                )}
              </div>
            </GlassCard>
          ))}
          <div className="tw-flex tw-flex-wrap tw-items-center tw-gap-3">
            <Button type="submit" disabled={submitting || unanswered.length > 0}
              aria-label={unanswered.length > 0 ? `Answer all questions to submit (${unanswered.length} remaining)` : 'Submit activity'}>
              <i className={`bi ${submitting ? 'bi-arrow-repeat tw-animate-spin' : 'bi-send-check'}`} aria-hidden="true" />
              {submitting ? 'Submitting…' : simulated ? 'Check demo answers' : 'Submit attempt'}
            </Button>
            {unanswered.length > 0 && (
              <p className="tw-text-sm tw-text-muted" role="status">
                {unanswered.length} question{unanswered.length === 1 ? '' : 's'} still to answer.
              </p>
            )}
          </div>
        </form>
      )}
    </AppShell>
  );
}
