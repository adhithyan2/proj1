import React from 'react';
import { Button, Chip, GlassCard } from './primitives';
import { BookmarkToggle, useBookmarks } from './StudentPolish';

const STATE_META = {
  completed: { icon: 'bi-check-lg', label: 'Completed', ring: 'tw-border-success tw-text-success tw-bg-container' },
  current: { icon: 'bi-play-fill', label: 'Current module', ring: 'tw-border-primary tw-text-primary tw-bg-primaryContainer/30 tw-animate-lasakPulse' },
  locked: { icon: 'bi-lock-fill', label: 'Locked', ring: 'tw-border-outlineVariant tw-text-muted tw-bg-surface' },
  // Backend contract: state 'boss' means the boss module is UNLOCKED/current
  // (selectable, Start Learning works). A locked boss module arrives as
  // state 'locked' with isBoss: true.
  boss: { icon: 'bi-trophy-fill', label: 'Boss challenge — unlocked', ring: 'tw-border-gold tw-text-gold tw-bg-container tw-shadow-goldGlow tw-animate-lasakPulse' },
  lockedBoss: { icon: 'bi-trophy-fill', label: 'Locked boss challenge', ring: 'tw-border-gold tw-text-gold tw-bg-surface' },
};

export function LevelNode({ module: m, selected, onSelect }) {
  const locked = m.state === 'locked';
  const lockedBoss = locked && m.isBoss;
  const meta = lockedBoss ? STATE_META.lockedBoss : (STATE_META[m.state] || STATE_META.locked);
  const reason = lockedBoss
    ? 'Boss challenge unlocks after completing earlier modules.'
    : 'Complete the previous module to unlock this one.';
  return (
    <button type="button" disabled={locked} aria-disabled={locked || undefined}
      aria-label={`Module ${m.code}: ${m.title}. ${meta.label}.${locked ? ` ${reason}` : ''}`}
      title={locked ? reason : undefined}
      onClick={() => !locked && onSelect(m)}
      className={`tw-w-full tw-text-left tw-flex tw-items-center tw-gap-3 tw-min-h-[64px] tw-p-3 tw-rounded-lasakLg tw-border tw-border-solid tw-transition-colors tw-duration-state ${selected ? 'tw-border-primary tw-bg-containerHigh tw-shadow-glow' : 'tw-border-outlineVariant tw-bg-containerLow'} ${locked ? 'tw-opacity-60' : 'hover:tw-border-primary hover:tw-bg-container'}`}>
      <span className={`tw-flex tw-shrink-0 tw-items-center tw-justify-center tw-w-12 tw-h-12 tw-rounded-full tw-border-2 tw-border-solid tw-text-lg ${meta.ring}`} aria-hidden="true">
        <i className={`bi ${meta.icon}`} />
      </span>
      <span className="tw-min-w-0 tw-flex-1">
        <span className="tw-block tw-font-mono tw-text-xs tw-text-muted">Module {m.code} · {meta.label}</span>
        <span className="tw-block tw-font-display tw-font-semibold tw-leading-snug">{m.title}</span>
        <span className="tw-block tw-text-xs tw-text-muted">{m.subtitle}</span>
      </span>
      <span className="tw-shrink-0 tw-text-right">
        <span className="tw-block tw-text-gold tw-text-sm" aria-label={`${m.stars} of 3 stars`}>
          {[1, 2, 3].map((s) => <i key={s} className={`bi ${s <= m.stars ? 'bi-star-fill' : 'bi-star'}`} aria-hidden="true" />)}
        </span>
        <span className="tw-block tw-font-mono tw-text-xs tw-text-muted tw-tabular-nums">{m.xpReward} XP</span>
      </span>
    </button>
  );
}

export function PhaseCard({ phase, selectedId, onSelect }) {
  const done = phase.modules.filter((m) => m.state === 'completed').length;
  return (
    <GlassCard aria-label={`Phase ${phase.order}: ${phase.title}`}>
      <div className="tw-flex tw-flex-wrap tw-items-baseline tw-justify-between tw-gap-2 tw-mb-4">
        <h2 className="tw-font-display tw-text-xl tw-font-bold"><span className="tw-text-secondary tw-font-mono tw-text-sm tw-mr-2">PHASE {phase.order}</span>{phase.title}</h2>
        <span className="tw-text-xs tw-text-muted tw-font-mono tw-tabular-nums">{done}/{phase.modules.length} modules complete</span>
      </div>
      <ol className="tw-grid tw-gap-3">
        {phase.modules.map((m) => (
          <li key={m.id}><LevelNode module={m} selected={m.id === selectedId} onSelect={onSelect} /></li>
        ))}
      </ol>
    </GlassCard>
  );
}

export function TopicPanel({ module: m, onClose }) {
  const bookmarksState = useBookmarks();
  if (!m) {
    return (
      <GlassCard className="tw-text-center tw-py-10">
        <i className="bi bi-cursor tw-text-3xl tw-text-muted" aria-hidden="true" />
        <p className="tw-font-display tw-font-semibold tw-mt-2">Select a module</p>
        <p className="tw-text-sm tw-text-muted tw-mt-1">Choose an unlocked module on the map to see its topics, objectives and XP.</p>
      </GlassCard>
    );
  }
  const topics = Array.isArray(m.topics) ? m.topics : [];
  const totalMinutes = topics.reduce((sum, t) => sum + (t.estMinutes || 0), 0);
  const locked = m.state === 'locked';
  const lockedReason = m.isBoss
    ? 'Boss challenge unlocks after completing earlier modules.'
    : 'Complete the previous module to unlock this one.';
  return (
    <GlassCard aria-label={`Module ${m.code} details`} className="tw-shadow-glass">
      <div className="tw-flex tw-items-start tw-justify-between tw-gap-3">
        <div>
          <p className="tw-font-mono tw-text-xs tw-text-muted">Module {m.code} · {m.subtitle}</p>
          <h2 className="tw-font-display tw-text-xl tw-font-bold tw-leading-snug tw-mt-1">{m.title}</h2>
        </div>
        {onClose && (
          <button type="button" onClick={onClose} aria-label="Close module details"
            className="tw-flex tw-items-center tw-justify-center tw-w-11 tw-h-11 tw-rounded-lasak tw-text-muted hover:tw-text-ink hover:tw-bg-containerHigh">
            <i className="bi bi-x-lg" aria-hidden="true" />
          </button>
        )}
      </div>
      <div className="tw-flex tw-flex-wrap tw-gap-2 tw-mt-3">
        <Chip icon="bi-clock"><span className="tw-font-mono tw-tabular-nums">~{totalMinutes}</span> min</Chip>
        <Chip icon="bi-stars"><span className="tw-font-mono tw-tabular-nums">{m.xpReward}</span> XP</Chip>
        <Chip icon="bi-list-check"><span className="tw-font-mono tw-tabular-nums">{topics.length}</span> topics</Chip>
        {m.state === 'boss' && <Chip icon="bi-trophy-fill" tone="tw-text-gold tw-border-gold">Boss challenge</Chip>}
      </div>
      {topics.length === 0 && <p className="tw-text-sm tw-text-muted tw-mt-4">No topics published for this module yet.</p>}
      <ol className="tw-grid tw-gap-4 tw-mt-5">
        {topics.map((t, i) => (
          <li key={t.id} className="tw-border-t tw-border-solid tw-border-outlineVariant tw-pt-3">
            <div className="tw-flex tw-flex-wrap tw-items-start tw-gap-2">
              <p className="tw-font-semibold tw-text-sm tw-flex-1 tw-min-w-[160px]">
                <span className="tw-font-mono tw-text-muted tw-mr-2">{i + 1}.</span>{t.title}
                <span className="tw-font-mono tw-text-xs tw-text-muted tw-ml-2 tw-tabular-nums">{t.estMinutes} min · {t.xpReward} XP</span>
              </p>
              <BookmarkToggle topicId={t.id} topicTitle={t.title}
                bookmarksState={bookmarksState} compact />
            </div>
            <ul className="tw-mt-1.5 tw-grid tw-gap-1">
              {(Array.isArray(t.objectives) ? t.objectives : []).map((o) => (
                <li key={o} className="tw-text-sm tw-text-muted tw-flex tw-gap-2">
                  <i className="bi bi-check2 tw-text-tertiary tw-mt-0.5" aria-hidden="true" /><span>{o}</span>
                </li>
              ))}
            </ul>
          </li>
        ))}
      </ol>
      {locked ? (
        <>
          <button type="button" disabled aria-disabled="true" title={lockedReason}
            className="tw-w-full tw-mt-5 tw-inline-flex tw-items-center tw-justify-center tw-gap-2 tw-min-h-[44px] tw-px-5 tw-py-2 tw-rounded-lasak tw-font-semibold tw-text-sm tw-border tw-border-solid tw-border-outlineVariant tw-text-muted tw-opacity-70">
            <i className="bi bi-lock-fill" aria-hidden="true" /> Locked
          </button>
          <p className="tw-text-xs tw-text-muted tw-mt-2">{lockedReason}</p>
        </>
      ) : (
        <Button to={`/learn/${m.id}`} className="tw-w-full tw-mt-5">
          <i className="bi bi-play-fill" aria-hidden="true" /> Start Learning
        </Button>
      )}
    </GlassCard>
  );
}
