import React, { useEffect, useMemo, useState } from 'react';
import { useLocation, useNavigate, useParams, useSearchParams } from 'react-router-dom';
import {
  BarElement, CategoryScale, Chart as ChartJS, Legend, LinearScale, LineElement, PointElement, Tooltip,
} from 'chart.js';
import { Chart } from 'react-chartjs-2';
import AppShell from '../components/AppShell';
import {
  Button, Chip, EmptyState, ErrorState, Field, GlassCard, LoadingSkeleton,
  Notice, ProgressBar, Select, SimulatedDataBadge, StatCard, TextInput,
  handleTabListKeyDown,
} from '../components/primitives';
import { useLasakData } from '../hooks/useLasakData';
import {
  getGoogleAdsAttempt, getGoogleAdsScenario, normalizeSimulationAttempt,
  saveGoogleAdsDraft, submitGoogleAdsSimulation,
} from '../services/lasakApi';

ChartJS.register(CategoryScale, LinearScale, BarElement, LineElement, PointElement, Tooltip, Legend);

// Google Ads simulator (Module 06). All scenario/results data is simulated
// and badged as such. When the offline demo fixture is shown (source: demo)
// the builder renders for preview but draft/submit are blocked with an
// honest message instead of fake scoring.
const MODES = [
  { id: 'guided', label: 'Guided', icon: 'bi-signpost-2', note: 'Hints panel on — learn as you build.' },
  { id: 'independent', label: 'Independent', icon: 'bi-compass', note: 'No hints. Your call on every setting.' },
  { id: 'boss', label: 'Boss', icon: 'bi-trophy', note: 'Scored boss attempt. No hints.' },
];
const MATCH_TYPES = ['exact', 'phrase', 'broad'];

const fmt = (value, digits = 0) => Number(value || 0).toLocaleString(undefined, {
  minimumFractionDigits: digits, maximumFractionDigits: digits,
});

function toggle(list, id) {
  return list.includes(id) ? list.filter((entry) => entry !== id) : [...list, id];
}

function AssetPicker({ title, assets, selected, onToggle, hint }) {
  return (
    <fieldset>
      <legend className="tw-font-semibold tw-text-sm tw-float-left tw-w-full tw-mb-1">
        {title} <span className="tw-text-muted tw-font-normal">({selected.length} selected)</span>
      </legend>
      {hint && <p className="tw-text-xs tw-text-muted tw-clear-both tw-mb-2">{hint}</p>}
      <div className="tw-clear-both tw-grid tw-gap-2 sm:tw-grid-cols-2">
        {assets.map((asset) => {
          const inputId = `asset-${title.replace(/\W+/g, '-').toLowerCase()}-${asset.id}`;
          const checked = selected.includes(asset.id);
          return (
            <label key={asset.id} htmlFor={inputId}
              className={`tw-flex tw-items-start tw-gap-2.5 tw-min-h-[44px] tw-px-3 tw-py-2.5 tw-rounded-lasak tw-border tw-border-solid tw-cursor-pointer tw-text-sm ${checked ? 'tw-border-primary tw-bg-primaryContainer/30' : 'tw-border-outlineVariant tw-bg-containerLow hover:tw-border-primary'}`}>
              <input id={inputId} type="checkbox" checked={checked}
                onChange={() => onToggle(asset.id)} className="tw-w-5 tw-h-5 tw-mt-0.5 tw-shrink-0" />
              <span>{asset.text}</span>
            </label>
          );
        })}
      </div>
    </fieldset>
  );
}

function Builder({ data, initialMode }) {
  const scenario = data.scenario;
  const navigate = useNavigate();
  const [mode, setMode] = useState(MODES.some((m) => m.id === initialMode) ? initialMode : 'guided');
  const [objective, setObjective] = useState(scenario.objectives[0]?.id || '');
  const [monthlyBudget, setMonthlyBudget] = useState(scenario.budget.monthlyBudget || '');
  const [biddingStrategy, setBiddingStrategy] = useState(scenario.biddingStrategies[0]?.id || '');
  const [groups, setGroups] = useState(() => [0, 1, 2].map((i) => ({
    name: ['Core services', 'Offers & trials', 'Programs'][i],
    keywordIds: [], matchTypes: {},
  })));
  const [activeGroup, setActiveGroup] = useState(0);
  const [search, setSearch] = useState('');
  const [intentFilter, setIntentFilter] = useState('all');
  const [competitionFilter, setCompetitionFilter] = useState('all');
  const [headlines, setHeadlines] = useState([]);
  const [descriptions, setDescriptions] = useState([]);
  const [negatives, setNegatives] = useState([]);
  const [customNegative, setCustomNegative] = useState('');
  const [sitelinks, setSitelinks] = useState([]);
  const [callouts, setCallouts] = useState([]);
  const [landingPageId, setLandingPageId] = useState('');
  const [conversionTracking, setConversionTracking] = useState(false);
  const [explanation, setExplanation] = useState({});
  const [notice, setNotice] = useState(null);
  const [busy, setBusy] = useState(null); // 'draft' | 'submit'

  const keywordById = useMemo(
    () => new Map(scenario.keywordBank.map((k) => [String(k.id), k])),
    [scenario.keywordBank],
  );
  const groupOfKeyword = (keywordId) => groups.findIndex((g) => g.keywordIds.includes(keywordId));
  const totalKeywords = groups.reduce((sum, g) => sum + g.keywordIds.length, 0);
  const intents = [...new Set(scenario.keywordBank.map((k) => k.intent).filter(Boolean))];
  const competitions = [...new Set(scenario.keywordBank.map((k) => k.competition).filter(Boolean))];
  const visibleKeywords = scenario.keywordBank.filter((k) => (
    (!search || k.text.toLowerCase().includes(search.toLowerCase()) || k.adGroup.toLowerCase().includes(search.toLowerCase()))
    && (intentFilter === 'all' || k.intent === intentFilter)
    && (competitionFilter === 'all' || k.competition === competitionFilter)
  ));

  const toggleKeyword = (keywordId) => {
    setGroups((prev) => {
      const next = prev.map((g) => ({ ...g, keywordIds: [...g.keywordIds], matchTypes: { ...g.matchTypes } }));
      const owner = next.findIndex((g) => g.keywordIds.includes(keywordId));
      if (owner === activeGroup) {
        next[owner].keywordIds = next[owner].keywordIds.filter((id) => id !== keywordId);
        delete next[owner].matchTypes[keywordId];
      } else {
        if (owner >= 0) {
          next[owner].keywordIds = next[owner].keywordIds.filter((id) => id !== keywordId);
          delete next[owner].matchTypes[keywordId];
        }
        next[activeGroup].keywordIds.push(keywordId);
        next[activeGroup].matchTypes[keywordId] = next[activeGroup].matchTypes[keywordId] || 'phrase';
      }
      return next;
    });
  };

  const setMatchType = (groupIndex, keywordId, matchType) => {
    setGroups((prev) => prev.map((g, i) => (i === groupIndex
      ? { ...g, matchTypes: { ...g.matchTypes, [keywordId]: matchType } }
      : g)));
  };

  const addCustomNegative = () => {
    const value = customNegative.trim().toLowerCase();
    if (!value) return;
    if (!negatives.includes(value)) setNegatives([...negatives, value]);
    setCustomNegative('');
  };

  const warnings = [];
  groups.forEach((g, i) => {
    if (g.keywordIds.length === 0) warnings.push(`Ad group ${i + 1} ("${g.name}") has no keywords.`);
    else if (g.keywordIds.length < 3) warnings.push(`Ad group ${i + 1} ("${g.name}") has only ${g.keywordIds.length} keyword(s) — 3+ tightly themed keywords usually work better.`);
    else if (g.keywordIds.length > 15) warnings.push(`Ad group ${i + 1} ("${g.name}") has ${g.keywordIds.length} keywords — consider splitting by intent.`);
  });
  if (headlines.length > 0 && headlines.length < 8) warnings.push(`Only ${headlines.length} headlines selected — 8–15 varied headlines give the ad more combinations.`);
  if (descriptions.length === 0) warnings.push('No descriptions selected.');
  if (negatives.length === 0) warnings.push('No negative keywords — irrelevant searches could waste budget.');
  if (sitelinks.length === 0) warnings.push('No sitelinks selected.');
  if (callouts.length === 0) warnings.push('No callouts selected.');
  if (!conversionTracking) warnings.push('Conversion tracking is off — you will not be able to measure results.');
  const unansweredExplanations = scenario.explanationQuestions.filter((q) => !explanation[q.id]);
  if (unansweredExplanations.length > 0) warnings.push(`${unansweredExplanations.length} explanation question(s) unanswered.`);
  if (scenario.budget.min != null && Number(monthlyBudget) < scenario.budget.min) warnings.push(`Budget is below the scenario minimum of ${fmt(scenario.budget.min)}.`);
  if (scenario.budget.max != null && Number(monthlyBudget) > scenario.budget.max) warnings.push(`Budget is above the scenario maximum of ${fmt(scenario.budget.max)}.`);

  const essentials = [];
  if (!objective) essentials.push('choose a campaign objective');
  if (!(Number(monthlyBudget) > 0)) essentials.push('set a monthly budget above 0');
  if (!biddingStrategy) essentials.push('choose a bidding strategy');
  if (totalKeywords === 0) essentials.push('add at least one keyword');
  if (!landingPageId) essentials.push('choose a landing page');

  const buildConfig = () => ({
    objective,
    monthlyBudget: Number(monthlyBudget),
    biddingStrategy,
    adGroups: groups.map((g) => ({
      name: g.name,
      keywordIds: g.keywordIds,
      matchTypes: Object.fromEntries(g.keywordIds.map((id) => [id, g.matchTypes[id] || 'phrase'])),
    })),
    headlines, descriptions,
    negativeKeywords: negatives,
    sitelinks, callouts,
    landingPageId,
    conversionTracking,
    explanation,
  });

  const guardDemoOrLocked = () => {
    if (data.source === 'demo') {
      setNotice({
        tone: 'error',
        message: 'Demo preview — the simulator API is unavailable, so drafts and submissions are disabled rather than faking a score. Sign in with live data to run the simulation.',
      });
      return true;
    }
    if (scenario.locked) {
      setNotice({ tone: 'error', message: scenario.lockMessage || 'This simulation is locked. Complete the earlier work to unlock it.' });
      return true;
    }
    return false;
  };

  const handleDraft = async () => {
    if (busy || guardDemoOrLocked()) return;
    setBusy('draft');
    setNotice(null);
    try {
      await saveGoogleAdsDraft(buildConfig(), mode);
      setNotice({ tone: 'success', message: 'Draft saved. You can keep editing, or submit when you are ready.' });
    } catch (draftError) {
      setNotice({ tone: 'error', message: `Could not save the draft: ${draftError?.message || 'something went wrong.'}` });
    } finally {
      setBusy(null);
    }
  };

  const handleSubmit = async () => {
    if (busy || guardDemoOrLocked()) return;
    if (essentials.length > 0) {
      setNotice({ tone: 'error', message: `Before submitting, please ${essentials.join(', ')}.` });
      return;
    }
    setBusy('submit');
    setNotice(null);
    try {
      const result = await submitGoogleAdsSimulation(buildConfig(), mode);
      navigate(`/simulate/google-ads/results/${result.attempt.id}`, { state: { attempt: result.attempt } });
    } catch (submitError) {
      setNotice({ tone: 'error', message: `Could not submit the simulation: ${submitError?.message || 'something went wrong.'} Your setup is unchanged — try again.` });
      setBusy(null);
    }
  };

  const economics = Object.entries(scenario.economics || {});

  return (
    <div className="tw-grid tw-gap-4">
      <div className="tw-flex tw-flex-wrap tw-items-start tw-gap-3">
        <div className="tw-flex-1 tw-min-w-[220px]">
          <p className="tw-font-mono tw-text-xs tw-text-secondary tw-uppercase">Module 06 · Simulator</p>
          <h1 className="tw-font-display tw-text-3xl sm:tw-text-4xl tw-font-bold tw-mt-1">Google Ads Simulator</h1>
          <p className="tw-text-muted tw-mt-1">
            Build a search campaign for a simulated business. No real ads run and no real money is spent.
          </p>
        </div>
        <div className="tw-grid tw-gap-2 tw-justify-items-end">
          <SimulatedDataBadge fallbackReason={data.source === 'demo' ? data.fallbackReason : undefined} />
          {data.source === 'demo' && <Chip icon="bi-eye" tone="tw-text-gold tw-border-gold">Offline demo preview</Chip>}
        </div>
      </div>

      {scenario.locked && (
        <Notice tone="info">
          {scenario.lockMessage || 'This simulation is locked right now. Complete the earlier work to unlock it.'}
        </Notice>
      )}
      {notice && <Notice tone={notice.tone}>{notice.message}</Notice>}

      <GlassCard aria-label="Simulation mode">
        <h2 className="tw-font-display tw-text-lg tw-font-bold tw-mb-3">Mode</h2>
        <div className="tw-grid tw-gap-2 sm:tw-grid-cols-3" role="radiogroup" aria-label="Simulation mode">
          {MODES.map((m) => (
            <button key={m.id} type="button" role="radio" aria-checked={mode === m.id}
              onClick={() => setMode(m.id)}
              className={`tw-text-left tw-min-h-[64px] tw-px-4 tw-py-3 tw-rounded-lasak tw-border tw-border-solid ${mode === m.id ? 'tw-border-primary tw-bg-primaryContainer/30' : 'tw-border-outlineVariant tw-bg-containerLow hover:tw-border-primary'}`}>
              <span className="tw-font-semibold tw-text-sm"><i className={`bi ${m.icon} tw-mr-2`} aria-hidden="true" />{m.label}</span>
              <span className="tw-block tw-text-xs tw-text-muted tw-mt-1">{m.note}</span>
            </button>
          ))}
        </div>
      </GlassCard>

      <div className="tw-grid tw-gap-4 lg:tw-grid-cols-3 tw-items-start">
        <div className="tw-grid tw-gap-4 lg:tw-col-span-2">
          <GlassCard aria-label="Scenario brief">
            <h2 className="tw-font-display tw-text-xl tw-font-bold">{scenario.business.name}</h2>
            {scenario.business.description && (
              <p className="tw-text-sm tw-text-muted tw-mt-2">{scenario.business.description}</p>
            )}
            <div className="tw-flex tw-flex-wrap tw-gap-2 tw-mt-3">
              {scenario.business.location && <Chip icon="bi-geo-alt">{scenario.business.location}</Chip>}
              {scenario.budget.recommended != null && (
                <Chip icon="bi-wallet2">Recommended budget <span className="tw-font-mono tw-tabular-nums">{fmt(scenario.budget.recommended)}</span>/month</Chip>
              )}
              {economics.map(([key, value]) => (
                <Chip key={key} icon="bi-calculator">
                  {key.replace(/([A-Z])/g, ' $1')}: <span className="tw-font-mono tw-tabular-nums">{String(value)}</span>
                </Chip>
              ))}
            </div>
            {scenario.rubric.length > 0 && (
              <div className="tw-mt-4">
                <p className="tw-text-sm tw-font-semibold tw-mb-2">How you will be scored</p>
                <ul className="tw-grid tw-gap-1.5">
                  {scenario.rubric.map((criterion) => (
                    <li key={criterion.key} className="tw-text-sm tw-text-muted tw-flex tw-justify-between tw-gap-3">
                      <span>{criterion.label}</span>
                      {criterion.weight > 0 && <span className="tw-font-mono tw-tabular-nums">{criterion.weight}%</span>}
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </GlassCard>

          <GlassCard aria-label="Campaign settings">
            <h2 className="tw-font-display tw-text-xl tw-font-bold tw-mb-4">1. Campaign settings</h2>
            <div className="tw-grid tw-gap-4 sm:tw-grid-cols-3">
              <Field label="Objective" htmlFor="sim-objective">
                <Select id="sim-objective" value={objective} onChange={(e) => setObjective(e.target.value)}>
                  <option value="">Choose…</option>
                  {scenario.objectives.map((o) => <option key={o.id} value={o.id}>{o.label}</option>)}
                </Select>
              </Field>
              <Field label="Monthly budget" htmlFor="sim-budget"
                hint={scenario.budget.min != null || scenario.budget.max != null
                  ? `Scenario range ${scenario.budget.min != null ? fmt(scenario.budget.min) : '—'} to ${scenario.budget.max != null ? fmt(scenario.budget.max) : '—'}.`
                  : undefined}>
                <TextInput id="sim-budget" type="number" min="0" step="any" inputMode="decimal"
                  value={monthlyBudget} onChange={(e) => setMonthlyBudget(e.target.value)} />
              </Field>
              <Field label="Bidding strategy" htmlFor="sim-bidding">
                <Select id="sim-bidding" value={biddingStrategy} onChange={(e) => setBiddingStrategy(e.target.value)}>
                  <option value="">Choose…</option>
                  {scenario.biddingStrategies.map((b) => <option key={b.id} value={b.id}>{b.label}</option>)}
                </Select>
              </Field>
            </div>
            <label htmlFor="sim-tracking"
              className="tw-flex tw-items-center tw-gap-3 tw-min-h-[48px] tw-mt-4 tw-px-4 tw-py-2.5 tw-rounded-lasak tw-border tw-border-solid tw-border-outlineVariant tw-bg-containerLow tw-cursor-pointer tw-text-sm">
              <input id="sim-tracking" type="checkbox" checked={conversionTracking}
                onChange={(e) => setConversionTracking(e.target.checked)} className="tw-w-4 tw-h-4" />
              <span>
                <span className="tw-font-semibold tw-block">Conversion tracking</span>
                <span className="tw-text-muted">Measure bookings/sales so bidding can optimise toward them.</span>
              </span>
            </label>
          </GlassCard>

          <GlassCard aria-label="Ad groups and keywords">
            <h2 className="tw-font-display tw-text-xl tw-font-bold tw-mb-1">2. Ad groups &amp; keywords</h2>
            <p className="tw-text-sm tw-text-muted tw-mb-4">
              Pick an ad group, then tick keywords from the bank to add them. A keyword lives in one group at a time.
            </p>
            <div className="tw-flex tw-flex-wrap tw-gap-2 tw-mb-4" role="tablist" aria-label="Ad groups" onKeyDown={handleTabListKeyDown}>
              {groups.map((g, i) => (
                <button key={i} type="button" role="tab" aria-selected={activeGroup === i}
                  tabIndex={activeGroup === i ? 0 : -1}
                  onClick={() => setActiveGroup(i)}
                  className={`tw-min-h-[44px] tw-px-4 tw-py-2 tw-rounded-lasak tw-border tw-border-solid tw-text-sm tw-font-semibold ${activeGroup === i ? 'tw-border-primary tw-bg-primaryContainer tw-text-white' : 'tw-border-outlineVariant tw-bg-containerLow hover:tw-border-primary'}`}>
                  {g.name} · <span className="tw-font-mono tw-tabular-nums">{g.keywordIds.length}</span>
                </button>
              ))}
            </div>
            <div className="tw-grid tw-gap-4 sm:tw-grid-cols-2 tw-mb-4">
              <Field label={`Ad group ${activeGroup + 1} name`} htmlFor="sim-group-name">
                <TextInput id="sim-group-name" value={groups[activeGroup].name}
                  onChange={(e) => setGroups((prev) => prev.map((g, i) => (i === activeGroup ? { ...g, name: e.target.value } : g)))} />
              </Field>
              <Field label="Search keyword bank" htmlFor="sim-keyword-search">
                <TextInput id="sim-keyword-search" type="search" value={search}
                  onChange={(e) => setSearch(e.target.value)} placeholder="e.g. gym, trainer…" />
              </Field>
              <Field label="Filter by intent" htmlFor="sim-intent-filter">
                <Select id="sim-intent-filter" value={intentFilter} onChange={(e) => setIntentFilter(e.target.value)}>
                  <option value="all">All intents</option>
                  {intents.map((intent) => <option key={intent} value={intent}>{intent}</option>)}
                </Select>
              </Field>
              <Field label="Filter by competition" htmlFor="sim-competition-filter">
                <Select id="sim-competition-filter" value={competitionFilter} onChange={(e) => setCompetitionFilter(e.target.value)}>
                  <option value="all">All competition</option>
                  {competitions.map((level) => <option key={level} value={level}>{level}</option>)}
                </Select>
              </Field>
            </div>

            {visibleKeywords.length === 0 ? (
              <EmptyState icon="bi-search" title="No keywords match"
                message="Try a different search or clear the filters to see the full keyword bank." />
            ) : (
              <ul className="tw-grid tw-gap-2" aria-label="Keyword bank">
                {visibleKeywords.map((keyword) => {
                  const owner = groupOfKeyword(keyword.id);
                  const inActive = owner === activeGroup;
                  const inputId = `keyword-${keyword.id}`;
                  return (
                    <li key={keyword.id}
                      className={`tw-flex tw-flex-wrap tw-items-center tw-gap-3 tw-min-h-[52px] tw-px-4 tw-py-2.5 tw-rounded-lasak tw-border tw-border-solid ${inActive ? 'tw-border-primary tw-bg-primaryContainer/30' : 'tw-border-outlineVariant tw-bg-containerLow'}`}>
                      <label htmlFor={inputId} className="tw-flex tw-items-center tw-gap-3 tw-flex-1 tw-min-w-[160px] tw-cursor-pointer">
                        <input id={inputId} type="checkbox" checked={owner >= 0}
                          onChange={() => toggleKeyword(keyword.id)} className="tw-w-5 tw-h-5 tw-shrink-0" />
                        <span>
                          <span className="tw-font-semibold tw-text-sm tw-block">{keyword.text}</span>
                          <span className="tw-text-xs tw-text-muted">
                            Suggested: {keyword.adGroup} · {fmt(keyword.monthlySearches)} searches/mo · {keyword.competition} competition · est. CPC {fmt(keyword.estimatedCpc, 2)} · {keyword.intent} intent
                          </span>
                        </span>
                      </label>
                      {owner >= 0 && owner !== activeGroup && (
                        <Chip icon="bi-collection">In {groups[owner].name}</Chip>
                      )}
                      {inActive && (
                        <Select aria-label={`Match type for ${keyword.text}`}
                          value={groups[activeGroup].matchTypes[keyword.id] || 'phrase'}
                          onChange={(e) => setMatchType(activeGroup, keyword.id, e.target.value)}
                          className="tw-w-auto tw-min-h-[40px]">
                          {MATCH_TYPES.map((matchType) => (
                            <option key={matchType} value={matchType}>{matchType} match</option>
                          ))}
                        </Select>
                      )}
                    </li>
                  );
                })}
              </ul>
            )}

            <div className="tw-grid tw-gap-3 tw-mt-5">
              {groups.map((g, i) => (
                <div key={i} className="tw-rounded-lasak tw-border tw-border-solid tw-border-outlineVariant tw-bg-containerLow tw-p-3">
                  <p className="tw-font-semibold tw-text-sm">
                    {g.name} <span className="tw-text-muted tw-font-normal">({g.keywordIds.length} keyword{g.keywordIds.length === 1 ? '' : 's'})</span>
                  </p>
                  {g.keywordIds.length === 0
                    ? <p className="tw-text-sm tw-text-muted tw-mt-1">No keywords yet — select this group above and tick keywords from the bank.</p>
                    : (
                      <div className="tw-flex tw-flex-wrap tw-gap-1.5 tw-mt-2">
                        {g.keywordIds.map((id) => (
                          <Chip key={id} icon="bi-key">
                            {keywordById.get(String(id))?.text || id} · {g.matchTypes[id] || 'phrase'}
                          </Chip>
                        ))}
                      </div>
                    )}
                </div>
              ))}
            </div>
          </GlassCard>

          <GlassCard aria-label="Negative keywords">
            <h2 className="tw-font-display tw-text-xl tw-font-bold tw-mb-1">3. Negative keywords</h2>
            <p className="tw-text-sm tw-text-muted tw-mb-4">
              Block searches that will never convert. <span className="tw-font-mono tw-tabular-nums">{negatives.length}</span> selected.
            </p>
            <div className="tw-flex tw-flex-wrap tw-gap-2 tw-mb-4">
              {scenario.negativeSuggestions.map((suggestion) => {
                const selected = negatives.includes(suggestion);
                return (
                  <button key={suggestion} type="button" aria-pressed={selected}
                    onClick={() => setNegatives(toggle(negatives, suggestion))}
                    className={`tw-min-h-[44px] tw-px-3.5 tw-py-2 tw-rounded-full tw-border tw-border-solid tw-text-sm tw-font-semibold ${selected ? 'tw-border-error tw-text-error tw-bg-container' : 'tw-border-outlineVariant tw-bg-containerLow hover:tw-border-error'}`}>
                    <i className={`bi ${selected ? 'bi-dash-circle-fill' : 'bi-plus-circle'} tw-mr-1.5`} aria-hidden="true" />
                    {suggestion}
                  </button>
                );
              })}
            </div>
            <div className="tw-flex tw-flex-wrap tw-gap-2 tw-items-end">
              <div className="tw-flex-1 tw-min-w-[200px]">
                <Field label="Add your own negative keyword" htmlFor="sim-custom-negative">
                  <TextInput id="sim-custom-negative" value={customNegative}
                    onChange={(e) => setCustomNegative(e.target.value)}
                    onKeyDown={(e) => { if (e.key === 'Enter') { e.preventDefault(); addCustomNegative(); } }}
                    placeholder="e.g. free download" />
                </Field>
              </div>
              <Button variant="ghost" onClick={addCustomNegative} disabled={!customNegative.trim()}>
                <i className="bi bi-plus-lg" aria-hidden="true" /> Add negative
              </Button>
            </div>
            {negatives.length > 0 && (
              <div className="tw-flex tw-flex-wrap tw-gap-1.5 tw-mt-4" aria-label="Selected negative keywords">
                {negatives.map((negative) => (
                  <button key={negative} type="button" onClick={() => setNegatives(toggle(negatives, negative))}
                    aria-label={`Remove negative keyword ${negative}`}
                    className="tw-inline-flex tw-items-center tw-gap-1.5 tw-min-h-[36px] tw-px-3 tw-py-1 tw-rounded-full tw-border tw-border-solid tw-border-error tw-text-error tw-bg-container tw-text-xs tw-font-semibold">
                    {negative} <i className="bi bi-x-lg" aria-hidden="true" />
                  </button>
                ))}
              </div>
            )}
          </GlassCard>

          <GlassCard aria-label="Responsive search ad assets">
            <h2 className="tw-font-display tw-text-xl tw-font-bold tw-mb-4">4. Ad assets</h2>
            <div className="tw-grid tw-gap-6">
              <AssetPicker title="Headlines" assets={scenario.rsaHeadlines} selected={headlines}
                onToggle={(id) => setHeadlines(toggle(headlines, id))}
                hint="Aim for 8–15 varied headlines. Avoid hype you cannot prove." />
              <AssetPicker title="Descriptions" assets={scenario.rsaDescriptions} selected={descriptions}
                onToggle={(id) => setDescriptions(toggle(descriptions, id))} />
              <AssetPicker title="Sitelinks" assets={scenario.sitelinks} selected={sitelinks}
                onToggle={(id) => setSitelinks(toggle(sitelinks, id))} />
              <AssetPicker title="Callouts" assets={scenario.callouts} selected={callouts}
                onToggle={(id) => setCallouts(toggle(callouts, id))} />
            </div>
          </GlassCard>

          <GlassCard aria-label="Landing page">
            <h2 className="tw-font-display tw-text-xl tw-font-bold tw-mb-4">5. Landing page</h2>
            <div className="tw-grid tw-gap-3 md:tw-grid-cols-3" role="radiogroup" aria-label="Landing page options">
              {scenario.landingPages.map((page) => {
                const inputId = `landing-${page.id}`;
                const checked = String(landingPageId) === String(page.id);
                return (
                  <label key={page.id} htmlFor={inputId}
                    className={`tw-grid tw-gap-2 tw-content-start tw-p-4 tw-rounded-lasak tw-border tw-border-solid tw-cursor-pointer ${checked ? 'tw-border-primary tw-bg-primaryContainer/30' : 'tw-border-outlineVariant tw-bg-containerLow hover:tw-border-primary'}`}>
                    <span className="tw-flex tw-items-start tw-gap-2.5">
                      <input id={inputId} type="radio" name="landing-page" value={page.id}
                        checked={checked} onChange={() => setLandingPageId(page.id)}
                        className="tw-w-5 tw-h-5 tw-mt-1 tw-shrink-0" />
                      <span className="tw-font-semibold tw-text-sm">{page.name}</span>
                    </span>
                    {page.description && <span className="tw-text-sm tw-text-muted">{page.description}</span>}
                    <span className="tw-grid tw-gap-2">
                      <ProgressBar percent={page.quality} label="Quality" />
                      <ProgressBar percent={page.relevance} label="Relevance" tone="tw-bg-secondary" />
                      <ProgressBar percent={page.speed} label="Speed" tone="tw-bg-tertiary" />
                      <ProgressBar percent={page.trust} label="Trust" tone="tw-bg-gold" />
                    </span>
                  </label>
                );
              })}
            </div>
          </GlassCard>

          {scenario.explanationQuestions.length > 0 && (
            <GlassCard aria-label="Explain your choices">
              <h2 className="tw-font-display tw-text-xl tw-font-bold tw-mb-4">6. Explain your choices</h2>
              <div className="tw-grid tw-gap-5">
                {scenario.explanationQuestions.map((question, qi) => (
                  <fieldset key={question.id}>
                    <legend className="tw-font-semibold tw-text-sm tw-float-left tw-w-full tw-mb-2">
                      {qi + 1}. {question.prompt}
                    </legend>
                    <div className="tw-clear-both tw-grid tw-gap-2" role="radiogroup" aria-label={`Options: ${question.prompt}`}>
                      {question.options.map((option) => {
                        const inputId = `explain-${question.id}-${option.id}`;
                        const checked = String(explanation[question.id] || '') === String(option.id);
                        return (
                          <label key={option.id} htmlFor={inputId}
                            className={`tw-flex tw-items-start tw-gap-3 tw-min-h-[48px] tw-px-4 tw-py-2.5 tw-rounded-lasak tw-border tw-border-solid tw-cursor-pointer tw-text-sm ${checked ? 'tw-border-primary tw-bg-primaryContainer/30' : 'tw-border-outlineVariant tw-bg-containerLow hover:tw-border-primary'}`}>
                            <input id={inputId} type="radio" name={`explain-${question.id}`}
                              value={option.id} checked={checked}
                              onChange={() => setExplanation({ ...explanation, [question.id]: option.id })}
                              className="tw-w-5 tw-h-5 tw-mt-0.5 tw-shrink-0" />
                            <span>{option.label}</span>
                          </label>
                        );
                      })}
                    </div>
                  </fieldset>
                ))}
              </div>
            </GlassCard>
          )}
        </div>

        <div className="tw-grid tw-gap-4 tw-content-start lg:tw-sticky lg:tw-top-24">
          {mode === 'guided' && scenario.guidedHints.length > 0 && (
            <GlassCard aria-label="Guided hints">
              <h2 className="tw-font-display tw-text-lg tw-font-bold tw-mb-3">
                <i className="bi bi-lightbulb tw-text-gold tw-mr-2" aria-hidden="true" />Guided hints
              </h2>
              <ul className="tw-grid tw-gap-2.5">
                {scenario.guidedHints.map((hint, i) => (
                  <li key={i} className="tw-text-sm tw-text-muted tw-flex tw-gap-2">
                    <i className="bi bi-arrow-right-circle tw-text-tertiary tw-mt-0.5" aria-hidden="true" />
                    <span>{hint}</span>
                  </li>
                ))}
              </ul>
            </GlassCard>
          )}

          <GlassCard aria-label="Validation summary">
            <h2 className="tw-font-display tw-text-lg tw-font-bold tw-mb-3">Check your setup</h2>
            <ul className="tw-grid tw-gap-1.5 tw-text-sm tw-text-muted tw-mb-4">
              <li>Keywords: <span className="tw-font-mono tw-tabular-nums">{totalKeywords}</span> across {groups.filter((g) => g.keywordIds.length > 0).length} ad group(s)</li>
              <li>Headlines: <span className="tw-font-mono tw-tabular-nums">{headlines.length}</span> · Descriptions: <span className="tw-font-mono tw-tabular-nums">{descriptions.length}</span></li>
              <li>Negatives: <span className="tw-font-mono tw-tabular-nums">{negatives.length}</span> · Sitelinks: <span className="tw-font-mono tw-tabular-nums">{sitelinks.length}</span> · Callouts: <span className="tw-font-mono tw-tabular-nums">{callouts.length}</span></li>
              <li>Budget: <span className="tw-font-mono tw-tabular-nums">{fmt(Number(monthlyBudget) || 0)}</span>/month · Tracking {conversionTracking ? 'on' : 'off'}</li>
            </ul>
            {essentials.length > 0 && (
              <div className="tw-mb-3">
                <Notice>Still needed before submitting: {essentials.join(', ')}.</Notice>
              </div>
            )}
            {warnings.length > 0 ? (
              <ul className="tw-grid tw-gap-2" aria-label="Setup warnings">
                {warnings.map((warning, i) => (
                  <li key={i} className="tw-text-sm tw-text-gold tw-flex tw-gap-2">
                    <i className="bi bi-exclamation-triangle tw-mt-0.5" aria-hidden="true" />
                    <span>{warning}</span>
                  </li>
                ))}
              </ul>
            ) : (
              <p className="tw-text-sm tw-text-success">
                <i className="bi bi-check-circle-fill tw-mr-2" aria-hidden="true" />
                Setup looks complete. Warnings never block you — only the essentials above do.
              </p>
            )}
            <div className="tw-grid tw-gap-2.5 tw-mt-5">
              <Button onClick={handleSubmit} disabled={Boolean(busy) || scenario.locked}>
                <i className={`bi ${busy === 'submit' ? 'bi-arrow-repeat tw-animate-spin' : 'bi-play-fill'}`} aria-hidden="true" />
                {busy === 'submit' ? 'Running simulation…' : `Submit ${mode} simulation`}
              </Button>
              <Button variant="ghost" onClick={handleDraft} disabled={Boolean(busy) || scenario.locked}>
                <i className={`bi ${busy === 'draft' ? 'bi-arrow-repeat tw-animate-spin' : 'bi-save'}`} aria-hidden="true" />
                {busy === 'draft' ? 'Saving draft…' : 'Save draft'}
              </Button>
              {data.source === 'demo' && (
                <p className="tw-text-xs tw-text-muted">
                  Demo preview: buttons explain why submission is unavailable instead of inventing results.
                </p>
              )}
            </div>
          </GlassCard>
        </div>
      </div>
    </div>
  );
}

export function GoogleAdsSimulator() {
  const [searchParams] = useSearchParams();
  const { status, data, error, retry } = useLasakData(getGoogleAdsScenario);
  if (status === 'loading') return <AppShell><LoadingSkeleton rows={4} label="Loading simulator scenario" /></AppShell>;
  if (status === 'error') return <AppShell><ErrorState message={error?.message} onRetry={retry} /></AppShell>;
  return (
    <AppShell>
      <Builder data={data} initialMode={searchParams.get('mode') || 'guided'} />
    </AppShell>
  );
}

// --- Results -------------------------------------------------------------------
function breakdownRows(breakdown) {
  if (Array.isArray(breakdown)) {
    return breakdown.map((row, i) => ({
      key: row.key ?? `row-${i}`,
      label: row.label || row.key || 'Criterion',
      score: Number(row.score ?? row.points ?? 0),
      max: Number(row.maxScore ?? row.weight ?? row.max ?? 100),
      feedback: typeof row.feedback === 'string' ? row.feedback : '',
    }));
  }
  if (breakdown && typeof breakdown === 'object') {
    return Object.entries(breakdown).map(([key, value]) => (value && typeof value === 'object'
      ? {
        key, label: value.label || key,
        score: Number(value.score ?? value.points ?? 0),
        max: Number(value.maxScore ?? value.weight ?? value.max ?? 100),
        feedback: typeof value.feedback === 'string' ? value.feedback : '',
      }
      : { key, label: key, score: Number(value || 0), max: 100, feedback: '' }));
  }
  return [];
}

function feedbackLines(feedback) {
  if (!feedback) return [];
  if (typeof feedback === 'string') return [feedback];
  if (Array.isArray(feedback)) {
    return feedback.map((entry) => (typeof entry === 'string'
      ? entry
      : entry.message || entry.text || entry.feedback || entry.label || '')).filter(Boolean);
  }
  if (typeof feedback === 'object') {
    return Object.entries(feedback).map(([key, value]) => `${key}: ${typeof value === 'string' ? value : JSON.stringify(value)}`);
  }
  return [String(feedback)];
}

function masteryLabel(mastery, score) {
  if (typeof mastery === 'string' && mastery) return mastery;
  if (mastery && typeof mastery === 'object') return mastery.label || mastery.level || (mastery.achieved ? 'Mastery achieved' : 'Mastery not yet');
  if (mastery === true) return 'Mastery achieved';
  return score >= 85 ? 'Excellent — near mastery' : score >= 70 ? 'Passing standard reached' : 'Keep practising';
}

export function GoogleAdsResults() {
  const { attemptId } = useParams();
  const location = useLocation();
  const stateAttempt = location.state?.attempt
    ? normalizeSimulationAttempt(location.state.attempt)
    : null;
  const [state, setState] = useState({ status: 'loading', attempt: stateAttempt, error: null, fromState: Boolean(stateAttempt) });

  useEffect(() => {
    let cancelled = false;
    getGoogleAdsAttempt(attemptId)
      .then((result) => {
        if (!cancelled) setState({ status: 'ready', attempt: result.attempt, error: null, fromState: false });
      })
      .catch((fetchError) => {
        if (cancelled) return;
        // Inline results from navigation state are a valid fallback; only
        // error out when we have neither the API attempt nor state.
        if (stateAttempt) setState({ status: 'ready', attempt: stateAttempt, error: null, fromState: true });
        else setState({ status: 'error', attempt: null, error: fetchError, fromState: false });
      });
    return () => { cancelled = true; };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [attemptId]);

  if (state.status === 'loading' && !state.attempt) {
    return <AppShell><LoadingSkeleton rows={4} label="Loading simulation results" /></AppShell>;
  }
  if (state.status === 'error' || !state.attempt) {
    return (
      <AppShell>
        <ErrorState message={state.error?.message || 'This simulation attempt could not be found.'} />
        <div className="tw-text-center tw-mt-4">
          <Button to="/simulate/google-ads" variant="ghost">Back to simulator</Button>
        </div>
      </AppShell>
    );
  }

  const attempt = state.attempt;
  const rows = breakdownRows(attempt.breakdown);
  const lines = feedbackLines(attempt.feedback);
  const explanationLines = feedbackLines(attempt.explanations);
  const metrics = attempt.metrics;
  const chartData = {
    labels: attempt.daily.map((d) => `Day ${d.day}`),
    datasets: [
      {
        type: 'bar', label: 'Cost', data: attempt.daily.map((d) => d.cost),
        backgroundColor: 'rgba(96,165,250,.55)', borderColor: '#60A5FA', yAxisID: 'y',
      },
      {
        type: 'line', label: 'Conversions', data: attempt.daily.map((d) => d.conversions),
        borderColor: '#2DD4BF', backgroundColor: '#2DD4BF', tension: 0.3, yAxisID: 'y1',
      },
    ],
  };
  const chartOptions = {
    responsive: true, maintainAspectRatio: false,
    interaction: { mode: 'index', intersect: false },
    plugins: { legend: { labels: { color: '#CBD5E1' } } },
    scales: {
      x: { ticks: { color: '#94A3B8' }, grid: { color: 'rgba(51,65,85,.5)' } },
      y: { type: 'linear', position: 'left', title: { display: true, text: 'Cost', color: '#94A3B8' }, ticks: { color: '#94A3B8' }, grid: { color: 'rgba(51,65,85,.5)' } },
      y1: { type: 'linear', position: 'right', title: { display: true, text: 'Conversions', color: '#94A3B8' }, ticks: { color: '#94A3B8' }, grid: { drawOnChartArea: false } },
    },
  };

  return (
    <AppShell>
      <Button to="/simulate/google-ads" variant="ghost" className="tw-mb-4">
        <i className="bi bi-arrow-left" aria-hidden="true" /> Back to simulator
      </Button>
      <div className="tw-flex tw-flex-wrap tw-items-start tw-gap-3 tw-mb-6">
        <div className="tw-flex-1 tw-min-w-[220px]">
          <p className="tw-font-mono tw-text-xs tw-text-secondary tw-uppercase">
            {attempt.mode} simulation · {attempt.status}
          </p>
          <h1 className="tw-font-display tw-text-3xl sm:tw-text-4xl tw-font-bold tw-mt-1">Simulation results</h1>
        </div>
        <SimulatedDataBadge />
      </div>

      <GlassCard aria-label="Score summary" className="tw-text-center tw-py-8 tw-mb-4">
        <p className="tw-font-mono tw-text-xs tw-text-secondary tw-uppercase">Score</p>
        <p className="tw-font-display tw-text-6xl tw-font-bold tw-mt-1 tw-tabular-nums">{fmt(attempt.score)}<span className="tw-text-2xl tw-text-muted">/100</span></p>
        <p className={`tw-font-display tw-font-bold tw-text-lg tw-mt-2 ${attempt.score >= 70 ? 'tw-text-success' : 'tw-text-gold'}`}>
          <i className={`bi ${attempt.score >= 70 ? 'bi-trophy' : 'bi-arrow-repeat'} tw-mr-2`} aria-hidden="true" />
          {masteryLabel(attempt.mastery, attempt.score)}
        </p>
        <div className="tw-flex tw-flex-wrap tw-justify-center tw-gap-2 tw-mt-4">
          <Chip icon="bi-stars">+<span className="tw-font-mono tw-tabular-nums">{fmt(attempt.xpAwarded)}</span> XP</Chip>
          <Chip icon="bi-flask" tone="tw-text-tertiary tw-border-tertiaryContainer">Simulated performance data</Chip>
        </div>
        {attempt.criticalFailures.length > 0 && (
          <div className="tw-mt-5 tw-text-left tw-max-w-2xl tw-mx-auto" role="alert">
            <p className="tw-font-semibold tw-text-error tw-mb-2">
              <i className="bi bi-exclamation-octagon tw-mr-2" aria-hidden="true" />Critical issues to fix
            </p>
            <ul className="tw-grid tw-gap-1.5">
              {attempt.criticalFailures.map((failure, i) => (
                <li key={i} className="tw-text-sm tw-text-muted tw-flex tw-gap-2">
                  <i className="bi bi-x-circle tw-text-error tw-mt-0.5" aria-hidden="true" />
                  <span>{failure}</span>
                </li>
              ))}
            </ul>
          </div>
        )}
        <div className="tw-flex tw-flex-wrap tw-justify-center tw-gap-3 tw-mt-6">
          <Button to={`/simulate/google-ads?mode=${attempt.mode}`}>
            <i className="bi bi-arrow-repeat" aria-hidden="true" /> Retry simulation
          </Button>
          <Button to="/learn/module-06" variant="ghost">Back to Module 06</Button>
          <Button to="/boss/module-06" variant="ghost">Boss page</Button>
        </div>
      </GlassCard>

      <div className="tw-grid tw-gap-4 sm:tw-grid-cols-2 lg:tw-grid-cols-5 tw-mb-4" aria-label="Simulated metrics">
        <StatCard icon="bi-eye" label="Impressions" value={fmt(metrics.impressions)} />
        <StatCard icon="bi-cursor" label="Clicks" value={fmt(metrics.clicks)} hint={`CTR ${fmt(metrics.ctr, 2)}%`} />
        <StatCard icon="bi-wallet2" label="Cost" value={fmt(metrics.cost, 2)} hint={`Avg CPC ${fmt(metrics.avgCpc, 2)}`} />
        <StatCard icon="bi-bullseye" label="Conversions" value={fmt(metrics.conversions, 1)} hint={`${fmt(metrics.conversionRate, 2)}% rate`} />
        <StatCard icon="bi-graph-up-arrow" label="ROAS" value={`${fmt(metrics.roas, 2)}×`} hint={`CPA ${fmt(metrics.cpa, 2)} · Revenue ${fmt(metrics.revenue, 2)}`} />
      </div>

      <div className="tw-grid tw-gap-4 lg:tw-grid-cols-2 tw-items-start">
        <div className="tw-grid tw-gap-4">
          <GlassCard aria-label="Daily performance chart">
            <h2 className="tw-font-display tw-text-xl tw-font-bold tw-mb-1">Daily cost &amp; conversions</h2>
            <p className="tw-text-sm tw-text-muted tw-mb-4">Simulated daily performance for this attempt.</p>
            {attempt.daily.length === 0 ? (
              <EmptyState icon="bi-bar-chart" title="No daily data"
                message="Daily breakdown was not returned for this attempt." />
            ) : (
              <div className="tw-h-[300px]" role="img"
                aria-label={`Chart of daily cost and conversions over ${attempt.daily.length} days. Total cost ${fmt(metrics.cost, 2)}, total conversions ${fmt(metrics.conversions, 1)}.`}>
                <Chart type="bar" data={chartData} options={chartOptions} />
              </div>
            )}
          </GlassCard>
          {(lines.length > 0 || explanationLines.length > 0) && (
            <GlassCard aria-label="Feedback and explanations">
              <h2 className="tw-font-display tw-text-xl tw-font-bold tw-mb-4">Feedback</h2>
              <ul className="tw-grid tw-gap-2.5">
                {[...lines, ...explanationLines].map((line, i) => (
                  <li key={i} className="tw-text-sm tw-text-muted tw-flex tw-gap-2">
                    <i className="bi bi-chat-left-text tw-text-tertiary tw-mt-0.5" aria-hidden="true" />
                    <span>{line}</span>
                  </li>
                ))}
              </ul>
            </GlassCard>
          )}
        </div>
        <GlassCard aria-label="Rubric breakdown">
          <h2 className="tw-font-display tw-text-xl tw-font-bold tw-mb-4">Rubric breakdown</h2>
          {rows.length === 0 ? (
            <EmptyState icon="bi-list-check" title="No breakdown returned"
              message="The rubric breakdown was not included with this attempt." />
          ) : (
            <div className="tw-grid tw-gap-4">
              {rows.map((row) => {
                const percent = row.max > 0 ? Math.round((row.score / row.max) * 100) : 0;
                return (
                  <div key={row.key}>
                    <ProgressBar percent={Math.max(0, Math.min(100, percent))}
                      label={`${row.label} · ${fmt(row.score, 1)}/${fmt(row.max, 1)}`}
                      tone={percent >= 70 ? 'tw-bg-success' : percent >= 45 ? 'tw-bg-primary' : 'tw-bg-secondary'} />
                    {row.feedback && <p className="tw-text-sm tw-text-muted tw-mt-1">{row.feedback}</p>}
                  </div>
                );
              })}
            </div>
          )}
        </GlassCard>
      </div>
    </AppShell>
  );
}
