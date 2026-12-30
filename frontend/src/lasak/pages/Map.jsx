import React, { useState } from 'react';
import AppShell from '../components/AppShell';
import { PhaseCard, TopicPanel } from '../components/mapComponents';
import { DataSourceBadge, EmptyState, ErrorState, GlassCard, LoadingSkeleton } from '../components/primitives';
import { useLasakData } from '../hooks/useLasakData';
import { getMap } from '../services/lasakApi';

export default function Map() {
  const { status, data, error, retry } = useLasakData(getMap);
  const [selected, setSelected] = useState(null);
  if (status === 'loading') return <AppShell><LoadingSkeleton rows={4} label="Loading world map" /></AppShell>;
  if (status === 'error') return <AppShell><ErrorState message={error?.message} onRetry={retry} /></AppShell>;

  return (
    <AppShell student={data.student}>
      <div className="tw-flex tw-flex-wrap tw-items-center tw-gap-3 tw-mb-6">
        <div className="tw-flex-1 tw-min-w-[220px]">
          <h1 className="tw-font-display tw-text-3xl sm:tw-text-4xl tw-font-bold">World Map</h1>
          <p className="tw-text-muted tw-mt-1">Four phases, eighteen modules. Select an unlocked module to preview its topics.</p>
        </div>
        <DataSourceBadge simulated={data.simulated} fallbackReason={data.fallbackReason} />
      </div>

      <div className="tw-grid tw-gap-4 lg:tw-grid-cols-[minmax(0,1fr)_380px] tw-items-start">
        <div className="tw-grid tw-gap-4">
          {(!data.phases || data.phases.length === 0) && (
            <GlassCard><EmptyState icon="bi-map" title="No course map yet" message="Phases and modules will appear here once the course is published." /></GlassCard>
          )}
          {(data.phases || []).map((phase) => (
            <PhaseCard key={phase.id} phase={phase} selectedId={selected?.id} onSelect={setSelected} />
          ))}
        </div>
        {/* Desktop: sticky side panel. Below lg: bottom sheet drawer when a module is selected. */}
        <div className={selected
          ? 'tw-fixed tw-inset-x-3 tw-bottom-3 tw-z-40 tw-max-h-[72vh] tw-overflow-y-auto lg:tw-static lg:tw-max-h-none lg:tw-overflow-visible lg:tw-sticky lg:tw-top-24'
          : 'tw-hidden lg:tw-block lg:tw-sticky lg:tw-top-24'}>
          <TopicPanel module={selected} onClose={selected ? () => setSelected(null) : undefined} />
        </div>
      </div>
    </AppShell>
  );
}
