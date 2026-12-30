import React, { useMemo, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import AppShell from '../components/AppShell';
import {
  Button, Chip, DataSourceBadge, EmptyState, ErrorState, Field, GlassCard,
  LoadingSkeleton, Notice, ProgressBar, ScrollRegion, Select, SimulatedDataBadge,
  StatusChip, TextArea, TextInput,
} from '../components/primitives';
import { useLasakData } from '../hooks/useLasakData';
import {
  getSimulationAttempt, getSimulationScenario, getSimulations, submitSimulation,
} from '../services/lasakApi';

// Increment 5: simulations hub + generic (adaptive) simulator.
// Each engine's scenario shape varies, so the builder renders whatever the
// API returns: brief/instructions, data tables (arrays of objects), choice
// groups (arrays of {id,label,...}), typed questions, and — as a last
// resort — an advanced JSON config editor. Selections are assembled into a
// config object keyed by the scenario's own field names. Submitting is
// real-API only; demo scenarios can be explored but never fake a score.

const SIM_ICONS = {
  'google-ads': 'bi-bullseye', google_ads: 'bi-bullseye', ga4: 'bi-bar-chart-line',
  seo: 'bi-search', meta_ads: 'bi-megaphone', social_content: 'bi-camera-reels',
  email: 'bi-envelope',
};
const simTitle = (slug) => ({
  ga4: 'GA4 Analytics', seo: 'SEO Audit', meta_ads: 'Meta Ads',
  social_content: 'Social Content', email: 'Email Campaign', 'google-ads': 'Google Ads',
}[slug] || String(slug || '').replace(/[_-]/g, ' '));
const simPath = (slug) => (slug === 'google-ads' || slug === 'google_ads'
  ? '/simulate/google-ads' : `/simulate/${slug}`);

export function SimulationsHub() {
  const { status, data, error, retry } = useLasakData(getSimulations);
  if (status === 'loading') return <AppShell><LoadingSkeleton rows={4} label="Loading simulations" /></AppShell>;
  if (status === 'error') return <AppShell><ErrorState message={error?.message} onRetry={retry} /></AppShell>;

  const simulations = [...data.simulations];
  if (!simulations.some((s) => s.slug === 'google-ads')) {
    simulations.unshift({
      slug: 'google-ads', title: 'Google Ads Campaign Simulator', moduleNumber: 6,
      skillCode: 'google_ads', locked: false, simulated: true,
      description: 'Build a simulated search campaign: keywords, budget, bidding and ad assets.',
    });
  }
  return (
    <AppShell>
      <div className="tw-flex tw-flex-wrap tw-items-start tw-gap-3 tw-mb-6">
        <div className="tw-flex-1 tw-min-w-[220px]">
          <h1 className="tw-font-display tw-text-3xl sm:tw-text-4xl tw-font-bold">Simulations</h1>
          <p className="tw-text-muted tw-mt-1">
            Practise real marketing decisions in simulated scenarios — no real ad spend, no real accounts.
          </p>
        </div>
        <DataSourceBadge simulated={data.source === 'demo'} fallbackReason={data.fallbackReason} />
      </div>
      {data.source === 'demo' && (
        <div className="tw-mb-4">
          <Notice tone="info">Simulated demo preview — sign in with live data to see your real unlock state and submit attempts.</Notice>
        </div>
      )}
      {simulations.length === 0 ? (
        <GlassCard><EmptyState icon="bi-joystick" title="No simulations yet" message="Simulations will appear here once published." /></GlassCard>
      ) : (
        <div className="tw-grid tw-gap-4 sm:tw-grid-cols-2 lg:tw-grid-cols-3 tw-items-stretch">
          {simulations.map((sim) => (
            <GlassCard key={sim.slug} className="tw-flex tw-flex-col tw-gap-3" aria-label={sim.title}>
              <p className="tw-flex tw-items-center tw-gap-2">
                <span className="tw-flex tw-items-center tw-justify-center tw-w-11 tw-h-11 tw-rounded-lasak tw-bg-containerHigh tw-text-primary tw-text-xl" aria-hidden="true">
                  <i className={`bi ${sim.locked ? 'bi-lock-fill' : (SIM_ICONS[sim.slug] || 'bi-joystick')}`} />
                </span>
                <span className="tw-flex tw-flex-wrap tw-gap-1.5">
                  {sim.moduleNumber != null && <Chip icon="bi-collection">Module {String(sim.moduleNumber).padStart(2, '0')}</Chip>}
                  {sim.skillCode && <Chip icon="bi-bullseye">{sim.skillCode}</Chip>}
                </span>
              </p>
              <h2 className="tw-font-display tw-text-xl tw-font-bold">{sim.title}</h2>
              {sim.description && <p className="tw-text-sm tw-text-muted tw-flex-1">{sim.description}</p>}
              <p className="tw-flex tw-flex-wrap tw-items-center tw-gap-2">
                <SimulatedDataBadge />
                {sim.locked
                  ? <StatusChip status="locked" />
                  : sim.passed
                    ? <StatusChip status="passed" />
                    : <StatusChip status="available" />}
                {sim.bestScore != null && <Chip icon="bi-stars">Best {sim.bestScore}%</Chip>}
              </p>
              {sim.locked ? (
                <p className="tw-text-sm tw-text-muted">
                  {sim.lockMessage || 'Complete the earlier module work to unlock this simulation.'}
                </p>
              ) : (
                <div>
                  <Button to={simPath(sim.slug)} aria-label={`Open ${sim.title}`}>
                    <i className="bi bi-play-fill" aria-hidden="true" /> Open simulator
                  </Button>
                </div>
              )}
            </GlassCard>
          ))}
        </div>
      )}
    </AppShell>
  );
}

// --- Adaptive scenario rendering ---------------------------------------------

const CHOICE_KEYS = new Set([
  'options', 'choices', 'decisions', 'audiences', 'creatives', 'keywords',
  'pages', 'segments', 'subjects', 'platforms', 'pillars', 'objectives',
  'formats', 'channels', 'placements', 'biddingStrategies', 'landingPages',
  'headlines', 'descriptions', 'assets', 'interests', 'locations', 'fixes',
]);
const SINGLE_HINT = /(single|one|primary|main|best|first|objective|strategy|platform|segment|subject)/i;
const SKIP_KEYS = new Set([
  'slug', 'title', 'brief', 'instructions', 'simulated', 'label', 'locked',
  'lockMessage', 'lock_message', 'moduleNumber', 'module_number', 'skillCode',
  'skill_code', 'description', 'id', 'source', 'passingScore', 'passing_score',
  'rubric', 'guidedHints', 'hints', 'engineVersion', 'moduleId', 'moduleState',
  'fixtureConfig', 'scenario', 'focusCampaignId',
]);
const prettyKey = (key) => String(key)
  .replace(/[_-]+/g, ' ')
  .replace(/([a-z])([A-Z])/g, '$1 $2')
  .replace(/\b\w/g, (c) => c.toUpperCase());
const isPlainObject = (v) => v && typeof v === 'object' && !Array.isArray(v);
const optionId = (item, i) => (isPlainObject(item)
  ? (item.id ?? item.value ?? item.slug ?? item.page ?? item.path ?? item.name ?? `option-${i}`)
  : item);
const optionLabel = (item, i) => (isPlainObject(item)
  ? String(item.label || item.title || item.name || item.text || item.keyword || item.page || item.id || `Option ${i + 1}`)
  : String(item));
const optionDetail = (item) => {
  if (!isPlainObject(item)) return '';
  const parts = Object.entries(item)
    .filter(([k, v]) => !['id', 'value', 'slug', 'label', 'title', 'name', 'text'].includes(k)
      && v != null && typeof v !== 'object')
    .slice(0, 4)
    .map(([k, v]) => `${prettyKey(k)}: ${v}`);
  return parts.join(' · ');
};

// Classify each top-level scenario field into a renderable section.
function classifyScenario(scenario) {
  const sections = [];
  const hasDecisions = Array.isArray(scenario?.decisions)
    && scenario.decisions.some((d) => d && typeof d === 'object' && d.field && d.type);
  Object.entries(scenario || {}).forEach(([key, value]) => {
    if (SKIP_KEYS.has(key) || value == null) return;
    if (key === 'decisions' && hasDecisions) {
      sections.push({ key, kind: 'decisions', value });
    } else if (key === 'questions' && Array.isArray(value)) {
      sections.push({ key, kind: 'questions', value });
    } else if (Array.isArray(value) && value.length && value.every((v) => isPlainObject(v))) {
      const looksLikeChoices = value.every((v) => v.id != null || v.label || v.title || v.name || v.text);
      const numericColumns = Object.values(value[0]).some((v) => typeof v === 'number');
      const dataKey = ['pages', 'channels', 'landingPages', 'rows', 'data', 'metricsTable'].includes(key);
      if (!dataKey && (CHOICE_KEYS.has(key) || (looksLikeChoices && !numericColumns))) {
        sections.push({ key, kind: 'choices', value, single: SINGLE_HINT.test(key) && value.length <= 6 && /single|primary|main/.test(key) });
      } else {
        sections.push({ key, kind: 'table', value });
        // Data tables can also be selectable (e.g. pages/channels to act on)
        // when the scenario has no explicit decision descriptors.
        if (looksLikeChoices && !hasDecisions) sections.push({ key, kind: 'choices', value, single: false, fromTable: true });
      }
    } else if (Array.isArray(value) && value.length && value.every((v) => typeof v === 'string')) {
      sections.push(CHOICE_KEYS.has(key)
        ? { key, kind: 'choices', value, single: false }
        : { key, kind: 'list', value });
    } else if (isPlainObject(value)) {
      sections.push({ key, kind: 'object', value });
    } else if (typeof value === 'string' && value.length > 1) {
      sections.push({ key, kind: 'text', value });
    } else if (typeof value === 'number' || typeof value === 'boolean') {
      sections.push({ key, kind: 'fact', value });
    }
  });
  return sections;
}

function DataTable({ rows }) {
  const columns = [...new Set(rows.flatMap((row) => Object.keys(row)))]
    .filter((col) => rows.some((row) => row[col] == null || typeof row[col] !== 'object'))
    .slice(0, 7);
  if (!columns.length) return null;
  return (
    <ScrollRegion label="Scenario data table (scrollable)">
      <table className="tw-w-full tw-text-sm tw-min-w-[560px]">
        <thead>
          <tr className="tw-text-left tw-text-muted tw-border-b tw-border-solid tw-border-outlineVariant">
            {columns.map((col) => (
              <th key={col} scope="col" className="tw-py-2 tw-pr-3 tw-font-semibold">{prettyKey(col)}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.slice(0, 30).map((row, i) => (
            <tr key={row.id ?? i} className="tw-border-b tw-border-solid tw-border-outlineVariant/60">
              {columns.map((col) => (
                <td key={col} className="tw-py-2 tw-pr-3">
                  {row[col] == null ? '—' : typeof row[col] === 'object' ? JSON.stringify(row[col]) : String(row[col])}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </ScrollRegion>
  );
}

function ChoiceGroup({ section, selected, onChange, disabled }) {
  const { key, value, single } = section;
  const ordered = Boolean(section.ordered);
  const maxSelections = section.maxSelections || null;
  const toggle = (id) => {
    if (single) { onChange(id); return; }
    const current = Array.isArray(selected) ? selected : [];
    onChange(current.includes(id) ? current.filter((v) => v !== id) : [...current, id]);
  };
  return (
    <fieldset className="tw-grid tw-gap-2">
      <legend className="tw-font-display tw-font-bold tw-mb-1">
        {section.label || prettyKey(key)}{' '}
        <span className="tw-text-xs tw-font-normal tw-text-muted">
          ({single ? 'choose one'
            : ordered ? 'choose in order — tap in sequence'
              : maxSelections ? `choose up to ${maxSelections}` : 'choose any that apply'})
        </span>
      </legend>
      {value.map((item, i) => {
        const id = optionId(item, i);
        const checked = single ? selected === id : (Array.isArray(selected) && selected.includes(id));
        const position = ordered && Array.isArray(selected) ? selected.indexOf(id) : -1;
        const atMax = !single && maxSelections && !checked
          && Array.isArray(selected) && selected.length >= maxSelections;
        const detail = optionDetail(item);
        return (
          <label key={`${key}-${id}-${i}`}
            className={`tw-flex tw-items-start tw-gap-3 tw-rounded-lasak tw-border tw-border-solid tw-p-3 tw-min-h-[44px] ${checked ? 'tw-border-primary tw-bg-container' : 'tw-border-outlineVariant tw-bg-containerLow'}`}>
            <input type={single ? 'radio' : 'checkbox'} name={`sim-${key}`}
              className="tw-w-5 tw-h-5 tw-mt-0.5 tw-shrink-0" checked={checked}
              disabled={disabled || atMax}
              onChange={() => toggle(id)} />
            {position >= 0 && (
              <span className="tw-flex tw-items-center tw-justify-center tw-w-6 tw-h-6 tw-rounded-full tw-bg-primaryContainer tw-text-white tw-text-xs tw-font-bold tw-shrink-0"
                aria-label={`Selected position ${position + 1}`}>{position + 1}</span>
            )}
            <span>
              <span className="tw-block tw-text-sm tw-font-semibold">{optionLabel(item, i)}</span>
              {detail && <span className="tw-block tw-text-xs tw-text-muted tw-mt-0.5">{detail}</span>}
              {isPlainObject(item) && item.description && (
                <span className="tw-block tw-text-xs tw-text-muted tw-mt-0.5">{String(item.description)}</span>
              )}
            </span>
          </label>
        );
      })}
    </fieldset>
  );
}


// Engine decision descriptor: {field, type, label, options?, required,
// unit/min/max, maxSelections, keys/keyLabels/valueOptions for mapping}.
function DecisionField({ decision, value, onChange, disabled }) {
  const { field, type, label } = decision;
  const options = Array.isArray(decision.options) ? decision.options : [];
  if (type === 'single_choice' || type === 'multi_choice' || type === 'ordered_multi_choice') {
    return (
      <ChoiceGroup
        section={{
          key: field, label, value: options,
          single: type === 'single_choice',
          ordered: type === 'ordered_multi_choice',
          maxSelections: decision.maxSelections || decision.max_selections || null,
        }}
        selected={value} disabled={disabled}
        onChange={(next) => {
          const max = decision.maxSelections || decision.max_selections;
          if (max && Array.isArray(next) && next.length > max) return;
          onChange(next);
        }} />
    );
  }
  if (type === 'number' || type === 'numeric') {
    return (
      <Field label={label} htmlFor={`sim-decision-${field}`}
        hint={[decision.unit ? `Unit: ${decision.unit}` : null,
          decision.min != null || decision.max != null
            ? `Range: ${decision.min ?? '…'} – ${decision.max ?? '…'}` : null]
          .filter(Boolean).join(' · ') || undefined}>
        <TextInput id={`sim-decision-${field}`} type="number" inputMode="decimal"
          disabled={disabled} min={decision.min ?? undefined} max={decision.max ?? undefined}
          value={value ?? ''}
          onChange={(e) => onChange(e.target.value === '' ? '' : Number(e.target.value))} />
      </Field>
    );
  }
  if (type === 'boolean') {
    return (
      <label className="tw-flex tw-items-start tw-gap-3 tw-min-h-[44px] tw-rounded-lasak tw-border tw-border-solid tw-border-outlineVariant tw-bg-containerLow tw-p-3">
        <input type="checkbox" className="tw-w-5 tw-h-5 tw-mt-0.5" checked={Boolean(value)}
          disabled={disabled} onChange={(e) => onChange(e.target.checked)} />
        <span className="tw-text-sm tw-font-semibold">{label}</span>
      </label>
    );
  }
  if (type === 'mapping') {
    const keys = Array.isArray(decision.keys) ? decision.keys : [];
    const valueOptions = Array.isArray(decision.valueOptions) ? decision.valueOptions : options;
    const current = value && typeof value === 'object' ? value : {};
    return (
      <fieldset className="tw-grid tw-gap-3">
        <legend className="tw-font-display tw-font-bold tw-mb-1">{label}</legend>
        {keys.map((mappingKey) => (
          <Field key={mappingKey}
            label={decision.keyLabels?.[mappingKey] || prettyKey(mappingKey)}
            htmlFor={`sim-mapping-${field}-${mappingKey}`}>
            <Select id={`sim-mapping-${field}-${mappingKey}`} disabled={disabled}
              value={current[mappingKey] || ''}
              onChange={(e) => onChange({ ...current, [mappingKey]: e.target.value })}>
              <option value="">Choose…</option>
              {valueOptions.map((option, i) => (
                <option key={optionId(option, i)} value={optionId(option, i)}>
                  {optionLabel(option, i)}
                </option>
              ))}
            </Select>
          </Field>
        ))}
      </fieldset>
    );
  }
  return (
    <Field label={label} htmlFor={`sim-decision-${field}`}>
      <TextArea id={`sim-decision-${field}`} rows={3} disabled={disabled} value={value ?? ''}
        onChange={(e) => onChange(e.target.value)} placeholder="Write your answer…" />
    </Field>
  );
}

function QuestionField({ question, index, value, onChange, disabled }) {
  const qid = question.id ?? `question-${index}`;
  const prompt = question.prompt || question.question || question.label || `Question ${index + 1}`;
  const type = String(question.type || (question.options ? 'single' : 'text')).toLowerCase();
  const options = Array.isArray(question.options) ? question.options
    : Array.isArray(question.choices) ? question.choices : [];
  if (type === 'number' || type === 'numeric') {
    return (
      <Field label={prompt} htmlFor={`sim-q-${qid}`}
        hint={question.unit ? `Unit: ${question.unit}` : undefined}>
        <TextInput id={`sim-q-${qid}`} type="number" inputMode="decimal" disabled={disabled}
          min={question.min ?? undefined} max={question.max ?? undefined}
          value={value ?? ''} onChange={(e) => onChange(e.target.value === '' ? '' : Number(e.target.value))} />
      </Field>
    );
  }
  if (options.length) {
    const multi = type === 'multi' || type === 'multiple' || question.multiple;
    return (
      <ChoiceGroup
        section={{ key: qid, label: prompt, value: options, single: !multi }}
        selected={value} onChange={onChange} disabled={disabled} />
    );
  }
  return (
    <Field label={prompt} htmlFor={`sim-q-${qid}`}>
      <TextArea id={`sim-q-${qid}`} rows={3} disabled={disabled} value={value ?? ''}
        onChange={(e) => onChange(e.target.value)} placeholder="Write your answer…" />
    </Field>
  );
}

// --- Results -------------------------------------------------------------------

function masteryLabel(mastery, score, passed) {
  if (typeof mastery === 'string' && mastery) return mastery;
  if (mastery && typeof mastery === 'object') {
    return mastery.label || mastery.level || (mastery.achieved ? 'Mastery achieved' : 'Mastery not yet');
  }
  if (mastery === true) return 'Mastery achieved';
  if (passed === true) return 'Passed';
  if (passed === false) return 'Not passed yet — review the feedback and retry';
  if (score == null) return 'Attempt recorded';
  return score >= 85 ? 'Excellent — near mastery' : score >= 70 ? 'Passing standard reached' : 'Keep practising';
}

export function SimulationResultsView({ attempt, slug }) {
  const feedback = attempt.feedback;
  const feedbackText = typeof feedback === 'string' ? feedback
    : feedback && typeof feedback === 'object' && !Array.isArray(feedback)
      ? (feedback.summary || feedback.message || feedback.text || '')
      : '';
  const feedbackItems = Array.isArray(feedback) ? feedback : [];
  const metrics = Object.entries(attempt.metrics || {})
    .filter(([, v]) => v != null && typeof v !== 'object');
  return (
    <div className="tw-grid tw-gap-4">
      <GlassCard aria-label="Simulation result" className="tw-text-center tw-py-8">
        <p className="tw-flex tw-justify-center tw-gap-2 tw-mb-3">
          <SimulatedDataBadge />
          {attempt.label && <Chip icon="bi-flask">{attempt.label}</Chip>}
        </p>
        {attempt.score != null && (
          <p className="tw-font-mono tw-text-5xl tw-font-bold tw-tabular-nums">{attempt.score}%</p>
        )}
        <h2 className="tw-font-display tw-text-2xl tw-font-bold tw-mt-2">
          {masteryLabel(attempt.mastery, attempt.score, attempt.passed)}
        </h2>
        {attempt.xpAwarded > 0 && (
          <p className="tw-mt-2"><Chip icon="bi-stars">+{attempt.xpAwarded} XP</Chip></p>
        )}
        <p className="tw-text-sm tw-text-muted tw-mt-3">
          Simulated result — based on simulated data, not a real account.
        </p>
      </GlassCard>

      {attempt.weakSkills?.length > 0 && (
        <p className="tw-flex tw-flex-wrap tw-gap-1.5" aria-label="Weak skills to practise">
          {attempt.weakSkills.map((skill) => (
            <Chip key={skill} icon="bi-exclamation-circle" tone="tw-text-gold tw-border-gold">
              Practise: {skill}
            </Chip>
          ))}
        </p>
      )}

      {attempt.criticalFailures.length > 0 && (
        <GlassCard aria-label="Critical failures">
          <h3 className="tw-font-display tw-text-lg tw-font-bold tw-text-error tw-mb-3">
            <i className="bi bi-exclamation-octagon tw-mr-2" aria-hidden="true" />Critical issues
          </h3>
          <ul className="tw-grid tw-gap-2">
            {attempt.criticalFailures.map((failure, i) => (
              <li key={i} className="tw-text-sm tw-rounded-lasak tw-border tw-border-solid tw-border-error tw-bg-container tw-px-3 tw-py-2">{failure}</li>
            ))}
          </ul>
        </GlassCard>
      )}

      {metrics.length > 0 && (
        <GlassCard aria-label="Simulated metrics">
          <h3 className="tw-font-display tw-text-lg tw-font-bold tw-mb-3">Simulated metrics</h3>
          <div className="tw-grid tw-gap-3 sm:tw-grid-cols-2 lg:tw-grid-cols-4">
            {metrics.map(([key, value]) => (
              <div key={key} className="tw-rounded-lasak tw-bg-containerLow tw-border tw-border-solid tw-border-outlineVariant tw-p-3">
                <p className="tw-font-mono tw-text-lg tw-font-semibold tw-tabular-nums">
                  {typeof value === 'number' ? value.toLocaleString() : String(value)}
                </p>
                <p className="tw-text-xs tw-text-muted">{prettyKey(key)}</p>
              </div>
            ))}
          </div>
        </GlassCard>
      )}

      {attempt.rubric.length > 0 && (
        <GlassCard aria-label="Rubric breakdown">
          <h3 className="tw-font-display tw-text-lg tw-font-bold tw-mb-3">Rubric breakdown</h3>
          <div className="tw-grid tw-gap-4">
            {attempt.rubric.map((criterion) => {
              const percent = criterion.score == null ? null
                : criterion.maxScore ? Math.round((criterion.score / criterion.maxScore) * 100)
                  : Math.max(0, Math.min(100, criterion.score));
              return (
                <div key={criterion.key}>
                  {percent != null
                    ? <ProgressBar percent={percent} label={`${criterion.label}${criterion.weight != null ? ` (weight ${criterion.weight})` : ''}`} />
                    : <p className="tw-text-sm tw-font-semibold">{criterion.label}</p>}
                  {criterion.feedback && <p className="tw-text-sm tw-text-muted tw-mt-1">{criterion.feedback}</p>}
                </div>
              );
            })}
          </div>
        </GlassCard>
      )}

      {(feedbackText || feedbackItems.length > 0) && (
        <GlassCard aria-label="Feedback">
          <h3 className="tw-font-display tw-text-lg tw-font-bold tw-mb-2">Feedback</h3>
          {feedbackText && <p className="tw-text-sm tw-text-muted">{feedbackText}</p>}
          {feedbackItems.length > 0 && (
            <ul className="tw-grid tw-gap-1.5 tw-mt-1">
              {feedbackItems.map((item, i) => (
                <li key={i} className="tw-text-sm tw-text-muted">
                  {typeof item === 'string' ? item : (item.message || item.text || item.label || JSON.stringify(item))}
                </li>
              ))}
            </ul>
          )}
        </GlassCard>
      )}

      {attempt.explanations.length > 0 && (
        <GlassCard aria-label="Explanations">
          <h3 className="tw-font-display tw-text-lg tw-font-bold tw-mb-3">Why — explanations</h3>
          <div className="tw-grid tw-gap-3">
            {attempt.explanations.map((explanation) => (
              <div key={explanation.key} className="tw-rounded-lasak tw-bg-containerLow tw-border tw-border-solid tw-border-outlineVariant tw-p-3">
                {explanation.label && <p className="tw-text-sm tw-font-semibold">{explanation.label}</p>}
                <p className="tw-text-sm tw-text-muted">{explanation.text}</p>
              </div>
            ))}
          </div>
        </GlassCard>
      )}

      <div className="tw-flex tw-flex-wrap tw-gap-2">
        <Button to={`/simulate/${slug}`} variant="ghost">
          <i className="bi bi-arrow-repeat" aria-hidden="true" /> Try again
        </Button>
        <Button to="/simulations" variant="ghost">
          <i className="bi bi-joystick" aria-hidden="true" /> All simulations
        </Button>
      </div>
    </div>
  );
}

export function GenericSimulationResults() {
  const { slug, attemptId } = useParams();
  const { status, data, error, retry } = useLasakData(
    () => getSimulationAttempt(slug, attemptId), [slug, attemptId],
  );
  if (status === 'loading') return <AppShell><LoadingSkeleton rows={4} label="Loading simulation result" /></AppShell>;
  if (status === 'error') {
    return (
      <AppShell>
        <ErrorState message={`Could not load this attempt: ${error?.message || 'something went wrong.'}`} onRetry={retry} />
        <p className="tw-mt-4"><Button to="/simulations" variant="ghost">Back to simulations</Button></p>
      </AppShell>
    );
  }
  return (
    <AppShell>
      <h1 className="tw-font-display tw-text-3xl sm:tw-text-4xl tw-font-bold tw-mb-6">
        {simTitle(slug)} — result
      </h1>
      <SimulationResultsView attempt={data.attempt} slug={slug} />
    </AppShell>
  );
}

// --- Generic builder -------------------------------------------------------------

export function GenericSimulator() {
  const { slug } = useParams();
  const navigate = useNavigate();
  const { status, data, error, retry } = useLasakData(
    () => getSimulationScenario(slug), [slug],
  );
  const [selections, setSelections] = useState({});
  const [answers, setAnswers] = useState({});
  const [advancedJson, setAdvancedJson] = useState('');
  const [showAdvanced, setShowAdvanced] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [notice, setNotice] = useState(null);
  const [attempt, setAttempt] = useState(null);

  const scenario = data?.scenario;
  const sections = useMemo(() => classifyScenario(scenario), [scenario]);
  const interactive = sections.filter((s) => ['choices', 'questions', 'decisions'].includes(s.kind));

  if (status === 'loading') return <AppShell><LoadingSkeleton rows={5} label="Loading simulation" /></AppShell>;
  if (status === 'error') {
    return (
      <AppShell>
        <ErrorState message={error?.message} onRetry={retry} />
        <p className="tw-mt-4"><Button to="/simulations" variant="ghost">Back to simulations</Button></p>
      </AppShell>
    );
  }

  const demo = data.source === 'demo';
  const locked = Boolean(scenario.locked);
  const title = scenario.title || `${simTitle(slug)} Simulator`;

  const buildConfig = () => {
    if (showAdvanced && advancedJson.trim()) {
      return JSON.parse(advancedJson);
    }
    const config = {};
    // Boolean decisions default to false (an untouched toggle is a real "no").
    sections.filter((section) => section.kind === 'decisions')
      .flatMap((section) => section.value)
      .filter((decision) => decision.type === 'boolean' && selections[decision.field] == null)
      .forEach((decision) => { config[decision.field] = false; });
    Object.entries(selections).forEach(([rawKey, rawValue]) => {
      const key = rawKey;
      const value = rawValue && typeof rawValue === 'object' && !Array.isArray(rawValue)
        ? Object.fromEntries(Object.entries(rawValue).filter(([, v]) => v !== '' && v != null))
        : rawValue;
      if (value == null || value === '' || (Array.isArray(value) && value.length === 0)) return;
      // Dotted decision fields (e.g. calculatedMetrics.ctr) nest into config.
      const parts = key.split('.');
      let target = config;
      parts.slice(0, -1).forEach((part) => {
        if (!target[part] || typeof target[part] !== 'object') target[part] = {};
        target = target[part];
      });
      target[parts[parts.length - 1]] = value;
    });
    if (Object.keys(answers).length) {
      config.answers = { ...answers };
      // Also mirror answers at top level keyed by question id, for engines
      // that read flat config fields.
      Object.entries(answers).forEach(([key, value]) => {
        if (value !== '' && value != null && config[key] === undefined) config[key] = value;
      });
    }
    return config;
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (submitting || locked) return;
    if (demo) {
      setNotice({
        tone: 'error',
        message: 'Demo preview: nothing was submitted and no score was generated. Sign in with live data to submit this simulation for real scoring.',
      });
      return;
    }
    if (!(showAdvanced && advancedJson.trim())) {
      const missing = sections
        .filter((section) => section.kind === 'decisions')
        .flatMap((section) => section.value)
        .filter((decision) => decision.required !== false)
        .filter((decision) => {
          const value = selections[decision.field];
          if (decision.type === 'boolean') return false;
          if (decision.type === 'mapping') {
            return !(value && typeof value === 'object'
              && (decision.keys || []).every((k) => value[k]));
          }
          return value == null || value === ''
            || (Array.isArray(value) && value.length === 0);
        });
      if (missing.length) {
        setNotice({
          tone: 'error',
          message: `Complete these decisions first: ${missing.map((d) => d.label || d.field).join('; ')}`,
        });
        return;
      }
    }
    let config;
    try {
      config = buildConfig();
    } catch {
      setNotice({ tone: 'error', message: 'The advanced JSON config is not valid JSON. Fix it or turn off advanced mode.' });
      return;
    }
    if (!Object.keys(config).length) {
      setNotice({ tone: 'error', message: 'Make at least one selection (or answer a question) before submitting.' });
      return;
    }
    setSubmitting(true);
    setNotice(null);
    try {
      const result = await submitSimulation(slug, config);
      if (result.attempt.id != null) {
        navigate(`/simulate/${slug}/results/${result.attempt.id}`);
      } else {
        setAttempt(result.attempt);
      }
    } catch (submitError) {
      setNotice({
        tone: 'error',
        message: `Could not submit: ${submitError?.message || 'something went wrong.'} Your selections are still here — try again.`,
      });
    } finally {
      setSubmitting(false);
    }
  };

  if (attempt) {
    return (
      <AppShell>
        <h1 className="tw-font-display tw-text-3xl sm:tw-text-4xl tw-font-bold tw-mb-6">{title} — result</h1>
        <SimulationResultsView attempt={attempt} slug={slug} />
      </AppShell>
    );
  }

  return (
    <AppShell>
      <p className="tw-mb-3">
        <Link to="/simulations" className="tw-text-sm tw-font-semibold tw-text-primary">
          <i className="bi bi-arrow-left tw-mr-1.5" aria-hidden="true" />All simulations
        </Link>
      </p>
      <div className="tw-flex tw-flex-wrap tw-items-start tw-gap-3 tw-mb-6">
        <div className="tw-flex-1 tw-min-w-[220px]">
          <h1 className="tw-font-display tw-text-3xl sm:tw-text-4xl tw-font-bold">{title}</h1>
          {scenario.moduleNumber != null && (
            <p className="tw-text-muted tw-mt-1">Module {String(scenario.moduleNumber).padStart(2, '0')}{scenario.skillCode ? ` · ${scenario.skillCode}` : ''}</p>
          )}
        </div>
        <span className="tw-flex tw-flex-wrap tw-gap-2">
          <SimulatedDataBadge />
          {demo && <Chip icon="bi-flask" tone="tw-text-tertiary tw-border-tertiaryContainer">Demo preview</Chip>}
          {scenario.label && <Chip icon="bi-info-circle">{scenario.label}</Chip>}
        </span>
      </div>

      {locked ? (
        <GlassCard className="tw-text-center tw-py-10" role="alert">
          <i className="bi bi-lock-fill tw-text-3xl tw-text-muted" aria-hidden="true" />
          <h2 className="tw-font-display tw-text-2xl tw-font-bold tw-mt-2">Simulation locked</h2>
          <p className="tw-text-sm tw-text-muted tw-mt-2 tw-mb-5">
            {scenario.lockMessage || 'Complete the earlier module work to unlock this simulation.'}
          </p>
          <Button to="/map"><i className="bi bi-map" aria-hidden="true" /> Go to the world map</Button>
        </GlassCard>
      ) : (
        <form onSubmit={handleSubmit} className="tw-grid tw-gap-4" aria-label={`${title} builder`}>
          {(scenario.brief || scenario.description) && (
            <GlassCard aria-label="Scenario brief">
              <h2 className="tw-font-display tw-text-xl tw-font-bold tw-mb-2">Brief</h2>
              <p className="tw-text-sm tw-text-muted">{scenario.brief || scenario.description}</p>
              {scenario.instructions && (
                <>
                  <h3 className="tw-font-display tw-font-bold tw-mt-4 tw-mb-1">Instructions</h3>
                  {Array.isArray(scenario.instructions) ? (
                    <ul className="tw-grid tw-gap-1">
                      {scenario.instructions.map((line, i) => (
                        <li key={i} className="tw-text-sm tw-text-muted">
                          <i className="bi bi-dot" aria-hidden="true" />{String(line)}
                        </li>
                      ))}
                    </ul>
                  ) : (
                    <p className="tw-text-sm tw-text-muted">{scenario.instructions}</p>
                  )}
                </>
              )}
              {(scenario.guidedHints || scenario.hints) && (
                <ul className="tw-grid tw-gap-1 tw-mt-3">
                  {(scenario.guidedHints || scenario.hints).map((hint, i) => (
                    <li key={i} className="tw-text-sm tw-text-muted">
                      <i className="bi bi-lightbulb tw-mr-1.5 tw-text-gold" aria-hidden="true" />
                      {typeof hint === 'string' ? hint : (hint.text || hint.hint || hint.label)}
                    </li>
                  ))}
                </ul>
              )}
            </GlassCard>
          )}

          {sections.map((section, i) => {
            const key = `${section.kind}-${section.key}-${i}`;
            if (section.kind === 'table') {
              return (
                <GlassCard key={key} aria-label={prettyKey(section.key)}>
                  <h2 className="tw-font-display tw-text-xl tw-font-bold tw-mb-3">{prettyKey(section.key)}</h2>
                  <DataTable rows={section.value} />
                </GlassCard>
              );
            }
            if (section.kind === 'choices') {
              return (
                <GlassCard key={key} aria-label={prettyKey(section.key)}>
                  <ChoiceGroup section={section} disabled={submitting}
                    selected={selections[section.key]}
                    onChange={(value) => setSelections((s) => ({ ...s, [section.key]: value }))} />
                </GlassCard>
              );
            }
            if (section.kind === 'decisions') {
              return (
                <GlassCard key={key} aria-label="Your decisions">
                  <h2 className="tw-font-display tw-text-xl tw-font-bold tw-mb-3">Your decisions</h2>
                  <div className="tw-grid tw-gap-5">
                    {section.value.map((decision) => (
                      <DecisionField key={decision.field} decision={decision}
                        disabled={submitting} value={selections[decision.field]}
                        onChange={(value) => setSelections((current) => ({
                          ...current, [decision.field]: value,
                        }))} />
                    ))}
                  </div>
                </GlassCard>
              );
            }
            if (section.kind === 'list') {
              return (
                <GlassCard key={key} aria-label={prettyKey(section.key)}>
                  <h2 className="tw-font-display tw-text-xl tw-font-bold tw-mb-2">{prettyKey(section.key)}</h2>
                  <p className="tw-flex tw-flex-wrap tw-gap-1.5">
                    {section.value.map((item, li) => <Chip key={li}>{item}</Chip>)}
                  </p>
                </GlassCard>
              );
            }
            if (section.kind === 'questions') {
              return (
                <GlassCard key={key} aria-label="Questions">
                  <h2 className="tw-font-display tw-text-xl tw-font-bold tw-mb-3">Questions</h2>
                  <div className="tw-grid tw-gap-5">
                    {section.value.map((question, qi) => {
                      const qid = question.id ?? `question-${qi}`;
                      return (
                        <QuestionField key={qid} question={question} index={qi}
                          disabled={submitting} value={answers[qid]}
                          onChange={(value) => setAnswers((a) => ({ ...a, [qid]: value }))} />
                      );
                    })}
                  </div>
                </GlassCard>
              );
            }
            if (section.kind === 'object') {
              return (
                <GlassCard key={key} aria-label={prettyKey(section.key)}>
                  <h2 className="tw-font-display tw-text-xl tw-font-bold tw-mb-3">{prettyKey(section.key)}</h2>
                  <dl className="tw-grid tw-gap-1.5">
                    {Object.entries(section.value).map(([k, v]) => (
                      <div key={k} className="tw-flex tw-flex-wrap tw-gap-2 tw-text-sm">
                        <dt className="tw-font-semibold tw-min-w-[160px]">{prettyKey(k)}</dt>
                        <dd className="tw-text-muted">{v == null ? '—' : typeof v === 'object' ? JSON.stringify(v) : String(v)}</dd>
                      </div>
                    ))}
                  </dl>
                </GlassCard>
              );
            }
            if (section.kind === 'text') {
              return (
                <GlassCard key={key} aria-label={prettyKey(section.key)}>
                  <h2 className="tw-font-display tw-text-xl tw-font-bold tw-mb-2">{prettyKey(section.key)}</h2>
                  <p className="tw-text-sm tw-text-muted">{section.value}</p>
                </GlassCard>
              );
            }
            return (
              <GlassCard key={key} aria-label={prettyKey(section.key)}>
                <p className="tw-text-sm"><span className="tw-font-semibold">{prettyKey(section.key)}:</span>{' '}
                  <span className="tw-text-muted">{String(section.value)}</span></p>
              </GlassCard>
            );
          })}

          {interactive.length === 0 && (
            <Notice tone="info">
              This scenario has no selectable options in the data returned — use the advanced JSON
              config below to submit, or check back once the simulation engine publishes its options.
            </Notice>
          )}

          <GlassCard aria-label="Advanced config">
            <label className="tw-flex tw-items-center tw-gap-2 tw-text-sm tw-font-semibold tw-min-h-[44px]">
              <input type="checkbox" className="tw-w-5 tw-h-5" checked={showAdvanced}
                onChange={(e) => {
                  setShowAdvanced(e.target.checked);
                  if (e.target.checked && !advancedJson) {
                    try { setAdvancedJson(JSON.stringify(buildConfig(), null, 2)); } catch { setAdvancedJson('{}'); }
                  }
                }} />
              Advanced: edit the config JSON directly
            </label>
            {showAdvanced && (
              <Field label="Config JSON (sent as { config })" htmlFor="sim-advanced-json"
                hint="When filled, this replaces the selections above.">
                <TextArea id="sim-advanced-json" rows={8} value={advancedJson} disabled={submitting}
                  onChange={(e) => setAdvancedJson(e.target.value)}
                  className="tw-font-mono" spellCheck={false} />
              </Field>
            )}
          </GlassCard>

          {notice && <Notice tone={notice.tone}>{notice.message}</Notice>}
          {demo && (
            <Notice tone="info">
              Simulated demo preview — explore the scenario freely. Submitting for a real score
              needs sign-in with live data; no fake score will be generated here.
            </Notice>
          )}
          <div>
            <Button type="submit" disabled={submitting}>
              <i className={`bi ${submitting ? 'bi-arrow-repeat tw-animate-spin' : 'bi-send-check'}`} aria-hidden="true" />
              {submitting ? 'Submitting…' : 'Submit simulation'}
            </Button>
          </div>
        </form>
      )}
    </AppShell>
  );
}
