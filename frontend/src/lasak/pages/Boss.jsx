import React from 'react';
import { useParams } from 'react-router-dom';
import AppShell from '../components/AppShell';
import {
  Button, Chip, DataSourceBadge, ErrorState, GlassCard, LoadingSkeleton, StatusChip,
} from '../components/primitives';
import { useLasakData } from '../hooks/useLasakData';
import { getModuleBoss } from '../services/lasakApi';

// Module boss challenge landing: honest available / locked / draft states,
// CTA into the Google Ads simulator (Module 06) or the boss activity.
export default function Boss() {
  const { moduleId } = useParams();
  const { status, data, error, retry } = useLasakData(() => getModuleBoss(moduleId), [moduleId]);
  if (status === 'loading') return <AppShell><LoadingSkeleton rows={3} label="Loading boss challenge" /></AppShell>;
  if (status === 'error') return <AppShell><ErrorState message={error?.message} onRetry={retry} /></AppShell>;

  const { boss } = data;
  const codeMatch = String(moduleId).match(/^(?:module-)?(\d{1,2})$/i);
  const moduleCode = codeMatch ? codeMatch[1].padStart(2, '0') : null;
  const isSimulation = boss.kind === 'simulation' || boss.simulationMode || moduleCode === '06';
  const available = boss.state === 'available' || boss.state === 'current' || boss.state === 'unlocked';

  return (
    <AppShell>
      <Button to="/map" variant="ghost" className="tw-mb-4">
        <i className="bi bi-arrow-left" aria-hidden="true" /> Back to World Map
      </Button>
      <GlassCard aria-label="Boss challenge" className="tw-text-center tw-py-10 tw-px-6">
        <i className={`bi ${available ? 'bi-trophy' : boss.state === 'locked' ? 'bi-lock-fill' : 'bi-hourglass-split'} tw-text-5xl ${available ? 'tw-text-gold' : 'tw-text-muted'}`} aria-hidden="true" />
        <p className="tw-font-mono tw-text-xs tw-text-secondary tw-uppercase tw-mt-4">
          {moduleCode ? `Module ${moduleCode} · ` : ''}Boss challenge
        </p>
        <h1 className="tw-font-display tw-text-3xl sm:tw-text-4xl tw-font-bold tw-mt-1">
          {available ? 'The boss is ready' : boss.state === 'locked' ? 'Boss locked' : 'Boss in preparation'}
        </h1>
        <div className="tw-flex tw-flex-wrap tw-justify-center tw-gap-2 tw-mt-4">
          <StatusChip status={available ? 'available' : boss.state} />
          {boss.passingScore != null && (
            <Chip icon="bi-check2-circle">Pass mark <span className="tw-font-mono tw-tabular-nums">{boss.passingScore}%</span></Chip>
          )}
          {isSimulation && <Chip icon="bi-bullseye">Google Ads simulator · simulated data</Chip>}
          <DataSourceBadge simulated={data.simulated} fallbackReason={data.fallbackReason} />
        </div>
        <p className="tw-text-muted tw-mt-4 tw-max-w-xl tw-mx-auto">
          {boss.message
            || (available
              ? 'Prove what you have learned in one scored challenge. Take your time and plan before you submit.'
              : boss.state === 'locked'
                ? 'Complete the earlier modules to unlock this boss challenge.'
                : 'This boss challenge has not been published yet. It will appear here when it is ready.')}
        </p>
        <div className="tw-flex tw-flex-wrap tw-justify-center tw-gap-3 tw-mt-6">
          {available && isSimulation && (
            <Button to="/simulate/google-ads?mode=boss">
              <i className="bi bi-bullseye" aria-hidden="true" /> Start boss simulation
            </Button>
          )}
          {available && !isSimulation && boss.activityId && (
            <Button to={`/challenge/${boss.activityId}`}>
              <i className="bi bi-controller" aria-hidden="true" /> Start boss challenge
            </Button>
          )}
          {available && !isSimulation && !boss.activityId && (
            <p className="tw-text-sm tw-text-muted" role="status">
              The boss is marked available but no challenge was linked yet — check back soon.
            </p>
          )}
          <Button to={`/learn/${moduleId}`} variant="ghost">
            <i className="bi bi-book" aria-hidden="true" /> Review the module
          </Button>
          <Button to="/map" variant="ghost">World Map</Button>
        </div>
      </GlassCard>
    </AppShell>
  );
}
