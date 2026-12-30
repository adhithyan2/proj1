import React from 'react';
import AppShell from '../components/AppShell';
import { Button, Chip, EmptyState, ErrorState, GlassCard, LoadingSkeleton, ProgressBar, DataSourceBadge, SkillFormulaNote, SkillScore, StatCard } from '../components/primitives';
import { useLasakData } from '../hooks/useLasakData';
import { getDashboard } from '../services/lasakApi';
import {
  AchievementHistory, BookmarksCard, StreakCalendar, WeakSkillRecommendations,
} from '../components/StudentPolish';

export default function Dashboard() {
  const { status, data, error, retry } = useLasakData(getDashboard);
  if (status === 'loading') return <AppShell><LoadingSkeleton rows={4} label="Loading dashboard" /></AppShell>;
  if (status === 'error') return <AppShell><ErrorState message={error?.message} onRetry={retry} /></AppShell>;

  const { student, courseProgress, skills, continueLearning, recentActivity, deadlines } = data;
  const weakSkills = data.weakSkills?.length ? data.weakSkills : skills.filter((s) => s.weak);
  const xpDenominator = student.xp + student.xpToNextLevel;
  const xpPercent = xpDenominator > 0 ? Math.round((student.xp / xpDenominator) * 100) : 0;
  return (
    <AppShell student={student}>
      <div className="tw-flex tw-flex-wrap tw-items-center tw-gap-3 tw-mb-6">
        <div className="tw-flex-1 tw-min-w-[220px]">
          <h1 className="tw-font-display tw-text-3xl sm:tw-text-4xl tw-font-bold">Welcome back, {student.name}</h1>
          <p className="tw-text-muted tw-mt-1">Digital Marketing with AI Agents — keep your streak alive.</p>
        </div>
        <DataSourceBadge simulated={data.simulated} fallbackReason={data.fallbackReason} />
      </div>

      <div className="tw-grid tw-gap-4 sm:tw-grid-cols-3 tw-mb-4">
        <StatCard icon="bi-stars" label="Total XP" value={student.xp.toLocaleString()} hint={`${student.xpToNextLevel} to next level`} />
        <StatCard icon="bi-trophy" label="Level" value={student.level} />
        <StatCard icon="bi-fire" label="Day streak" value={student.streakDays} />
      </div>

      <div className="tw-grid tw-gap-4 lg:tw-grid-cols-3">
        <div className="tw-grid tw-gap-4 lg:tw-col-span-2 tw-content-start">
          <GlassCard aria-label="Continue learning">
            <p className="tw-font-mono tw-text-xs tw-text-secondary">CONTINUE LEARNING</p>
            {continueLearning ? (
              <>
                <h2 className="tw-font-display tw-text-2xl tw-font-bold tw-mt-1">{continueLearning.title}</h2>
                <p className="tw-text-muted tw-text-sm tw-mt-1">{continueLearning.subtitle}</p>
                {continueLearning.step && (
                  <p className="tw-mt-2">
                    <Chip icon="bi-signpost-split">
                      Next step: {continueLearning.step[0].toUpperCase() + continueLearning.step.slice(1)}
                    </Chip>
                  </p>
                )}
              </>
            ) : (
              <EmptyState icon="bi-flag" title="Nothing in progress" message="You have no current module right now. Open the World Map to see what is next." />
            )}
            <div className="tw-mt-4 tw-grid tw-gap-3">
              <ProgressBar percent={courseProgress.percent} label={`Course progress · ${courseProgress.completedModules} of ${courseProgress.totalModules} modules`} />
              <ProgressBar percent={xpPercent} label={`Level ${student.level} progress`} tone="tw-bg-secondary" />
            </div>
            <div className="tw-flex tw-flex-wrap tw-gap-3 tw-mt-5">
              {continueLearning?.path && (
                <Button to={continueLearning.path}><i className="bi bi-play-fill" aria-hidden="true" /> Continue Learning</Button>
              )}
              <Button to="/map" variant="ghost"><i className="bi bi-map" aria-hidden="true" /> Open World Map</Button>
            </div>
          </GlassCard>

          <GlassCard aria-label="Skill scores">
            <h2 className="tw-font-display tw-text-xl tw-font-bold tw-mb-4">Skill Scores</h2>
            {skills.length === 0
              ? <EmptyState icon="bi-graph-up" title="No skill scores yet" message="Skill scores appear as you complete topics and challenges." />
              : (
                <div className="tw-grid tw-gap-4 sm:tw-grid-cols-2">
                  {skills.map((s) => <SkillScore key={s.key} skill={s} />)}
                </div>
              )}
            <SkillFormulaNote formula={data.skillFormula} />
          </GlassCard>

          <WeakSkillRecommendations recommendations={data.weakSkillRecommendations || []} />

          <GlassCard aria-label="Recent activity">
            <h2 className="tw-font-display tw-text-xl tw-font-bold tw-mb-3">Recent Activity</h2>
            {recentActivity.length === 0
              ? <EmptyState icon="bi-activity" title="No activity yet" message="Complete a topic and it will show up here." />
              : (
                <ul className="tw-grid tw-gap-2">
                  {recentActivity.map((a) => (
                    <li key={a.id} className="tw-flex tw-items-center tw-gap-3 tw-py-2 tw-border-b tw-border-solid tw-border-outlineVariant last:tw-border-b-0">
                      <i className="bi bi-check-circle-fill tw-text-success" aria-hidden="true" />
                      <span className="tw-flex-1 tw-text-sm">{a.label}<span className="tw-block tw-text-xs tw-text-muted">{a.when}</span></span>
                      <Chip icon="bi-stars">+<span className="tw-font-mono tw-tabular-nums">{a.xp}</span> XP</Chip>
                    </li>
                  ))}
                </ul>
              )}
          </GlassCard>
        </div>

        <div className="tw-grid tw-gap-4 tw-content-start">
          <GlassCard aria-label="Upcoming deadlines">
            <h2 className="tw-font-display tw-text-xl tw-font-bold tw-mb-3">Deadlines</h2>
            {deadlines.length === 0
              ? <EmptyState icon="bi-calendar-check" title="No deadlines" message="Nothing due right now. Nice work." />
              : (
                <ul className="tw-grid tw-gap-3">
                  {deadlines.map((d) => (
                    <li key={d.id} className="tw-flex tw-gap-3 tw-items-start">
                      <i className="bi bi-calendar-event tw-text-gold tw-mt-0.5" aria-hidden="true" />
                      <span className="tw-text-sm">{d.label}<span className="tw-block tw-text-xs tw-text-muted">{d.dueLabel}</span></span>
                    </li>
                  ))}
                </ul>
              )}
          </GlassCard>

          <StreakCalendar calendar={data.streakCalendar || []} streakDays={student.streakDays} />

          <BookmarksCard limit={5} />

          <AchievementHistory history={data.achievementHistory || []} limit={5} />

          <GlassCard aria-label="Focus areas">
            <h2 className="tw-font-display tw-text-xl tw-font-bold tw-mb-3">Focus Areas</h2>
            {weakSkills.length === 0
              ? <EmptyState icon="bi-bullseye" title="No weak skills" message="All skills are on track." />
              : (
                <ul className="tw-grid tw-gap-4">
                  {weakSkills.map((s) => (
                    <li key={s.key}>
                      <SkillScore skill={s} />
                      <p className="tw-text-xs tw-text-muted tw-mt-1">{s.tip}</p>
                    </li>
                  ))}
                </ul>
              )}
          </GlassCard>
        </div>
      </div>
    </AppShell>
  );
}
