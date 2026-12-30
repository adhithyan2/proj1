import React, { useEffect, useState } from 'react';
import AppShell from '../components/AppShell';
import { BadgeChip, Chip, EmptyState, ErrorState, GlassCard, LoadingSkeleton, DataSourceBadge, ProgressBar, SkillFormulaNote, SkillScore, StatCard } from '../components/primitives';
import { useLasakData } from '../hooks/useLasakData';
import { getLeaderboard, getProfile } from '../services/lasakApi';
import { LeaderboardOptInToggle } from './Community';
import {
  AchievementHistory, BookmarksCard, StreakCalendar, WeakSkillRecommendations,
} from '../components/StudentPolish';

export default function Profile() {
  const { status, data, error, retry } = useLasakData(getProfile);
  const [leaderboard, setLeaderboard] = useState(null);
  useEffect(() => {
    let cancelled = false;
    getLeaderboard()
      .then((result) => { if (!cancelled) setLeaderboard(result); })
      .catch(() => { /* toggle stays in unknown state */ });
    return () => { cancelled = true; };
  }, []);
  if (status === 'loading') return <AppShell><LoadingSkeleton rows={4} label="Loading profile" /></AppShell>;
  if (status === 'error') return <AppShell><ErrorState message={error?.message} onRetry={retry} /></AppShell>;

  const { student, skills, badges, weeklyXp, courseProgress, completedModules } = data;
  const maxXp = Math.max(1, ...weeklyXp.map((d) => d.xp));
  return (
    <AppShell student={student}>
      <div className="tw-flex tw-flex-wrap tw-items-center tw-gap-4 tw-mb-6">
        <span className="tw-flex tw-items-center tw-justify-center tw-w-16 tw-h-16 tw-rounded-full tw-bg-primaryContainer tw-text-white tw-font-display tw-text-2xl tw-font-bold" aria-hidden="true">
          {student.name.split(' ').map((p) => p[0]).join('').slice(0, 2)}
        </span>
        <div className="tw-flex-1 tw-min-w-[200px]">
          <h1 className="tw-font-display tw-text-3xl sm:tw-text-4xl tw-font-bold">{student.name}</h1>
          <p className="tw-text-muted tw-mt-1">Level {student.level} · {student.xp.toLocaleString()} XP · {student.streakDays}-day streak</p>
        </div>
        <DataSourceBadge simulated={data.simulated} fallbackReason={data.fallbackReason} />
      </div>

      <div className="tw-grid tw-gap-4 sm:tw-grid-cols-3 tw-mb-4">
        <StatCard icon="bi-stars" label="Total XP" value={student.xp.toLocaleString()} />
        <StatCard icon="bi-check-circle" label="Modules completed" value={`${courseProgress.completedModules} / ${courseProgress.totalModules}`} />
        <StatCard icon="bi-award" label="Badges earned" value={`${badges.filter((b) => b.earned).length} / ${badges.length}`} />
      </div>

      <div className="tw-grid tw-gap-4 lg:tw-grid-cols-2 tw-items-start">
        <GlassCard aria-label="Weekly XP">
          <h2 className="tw-font-display tw-text-xl tw-font-bold tw-mb-4">Weekly XP</h2>
          {weeklyXp.every((d) => d.xp === 0)
            ? <EmptyState icon="bi-bar-chart" title="No XP this week yet" message="Finish a topic to start this week's bar chart." />
            : (
              <div className="tw-flex tw-items-end tw-gap-2 sm:tw-gap-3 tw-h-44" role="img"
                aria-label={`Weekly XP: ${weeklyXp.map((d) => `${d.day} ${d.xp}`).join(', ')}`}>
                {weeklyXp.map((d) => (
                  <div key={d.day} className="tw-flex-1 tw-flex tw-flex-col tw-items-center tw-justify-end tw-gap-1 tw-h-full">
                    <span className="tw-font-mono tw-text-xs tw-text-muted tw-tabular-nums">{d.xp}</span>
                    <div className="lasak-bar tw-w-full tw-max-w-[44px] tw-rounded-t-lasak tw-bg-gradient-to-t tw-from-primaryContainer tw-to-secondary"
                      style={{ height: `${Math.max(3, (d.xp / maxXp) * 70)}%` }} />
                    <span className="tw-text-xs tw-text-muted">{d.day}</span>
                  </div>
                ))}
              </div>
            )}
          <div className="tw-mt-5"><ProgressBar percent={courseProgress.percent} label="Course progress" /></div>
        </GlassCard>

        <GlassCard aria-label="Badges">
          <h2 className="tw-font-display tw-text-xl tw-font-bold tw-mb-4">Badges</h2>
          {badges.length === 0
            ? <EmptyState icon="bi-award" title="No badges yet" message="Your first badge is waiting in Module 01." />
            : <div className="tw-flex tw-flex-wrap tw-gap-2">{badges.map((b) => <BadgeChip key={b.id} badge={b} />)}</div>}
        </GlassCard>

        <GlassCard aria-label="Skill scores">
          <h2 className="tw-font-display tw-text-xl tw-font-bold tw-mb-4">Skill Scores</h2>
          {skills.some((s) => s.weak) && (
            <p className="tw-flex tw-flex-wrap tw-gap-1.5 tw-mb-4">
              {skills.filter((s) => s.weak).map((s) => (
                <Chip key={s.key} icon="bi-exclamation-circle" tone="tw-text-gold tw-border-gold">Weak: {s.label}</Chip>
              ))}
            </p>
          )}
          {skills.length === 0
            ? <EmptyState icon="bi-graph-up" title="No skill scores yet" message="Skill scores appear as you complete topics and challenges." />
            : <div className="tw-grid tw-gap-4">{skills.map((s) => <SkillScore key={s.key} skill={s} />)}</div>}
          <SkillFormulaNote formula={data.skillFormula} />
        </GlassCard>

        <GlassCard aria-label="Leaderboard visibility">
          <h2 className="tw-font-display tw-text-xl tw-font-bold tw-mb-3">Leaderboard</h2>
          {leaderboard ? (
            <LeaderboardOptInToggle key={String(leaderboard.optedIn)}
              optedIn={leaderboard.optedIn} demo={leaderboard.simulated} />
          ) : (
            <p className="tw-text-sm tw-text-muted">Loading leaderboard visibility…</p>
          )}
        </GlassCard>

        <StreakCalendar calendar={data.streakCalendar || []} streakDays={student.streakDays} />

        <AchievementHistory history={data.achievementHistory || []} />

        <BookmarksCard />

        <WeakSkillRecommendations recommendations={data.weakSkillRecommendations || []} />

        <GlassCard aria-label="Completed modules">
          <h2 className="tw-font-display tw-text-xl tw-font-bold tw-mb-3">Completed Modules</h2>
          {completedModules.length === 0
            ? <EmptyState icon="bi-collection" title="Nothing completed yet" message="Completed modules will be listed here." />
            : (
              <ul className="tw-grid tw-gap-2">
                {completedModules.map((m) => (
                  <li key={m.id} className="tw-flex tw-items-center tw-gap-3 tw-py-2 tw-border-b tw-border-solid tw-border-outlineVariant last:tw-border-b-0">
                    <i className="bi bi-check-circle-fill tw-text-success" aria-hidden="true" />
                    <span className="tw-flex-1 tw-text-sm"><span className="tw-font-mono tw-text-muted tw-mr-2">{m.code}</span>{m.title}</span>
                    <span className="tw-text-gold tw-text-sm" aria-label={`${m.stars} of 3 stars`}>
                      {[1, 2, 3].map((s) => <i key={s} className={`bi ${s <= m.stars ? 'bi-star-fill' : 'bi-star'}`} aria-hidden="true" />)}
                    </span>
                    <Chip icon="bi-stars"><span className="tw-font-mono tw-tabular-nums">{m.xpReward}</span> XP</Chip>
                  </li>
                ))}
              </ul>
            )}
        </GlassCard>
      </div>
    </AppShell>
  );
}
