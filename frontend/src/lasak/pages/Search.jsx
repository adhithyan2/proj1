import React, { useCallback, useEffect, useRef, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import AppShell from '../components/AppShell';
import {
  Button, Chip, EmptyState, Field, GlassCard, LoadingSkeleton, Notice,
  SimulatedDataBadge, TextInput,
} from '../components/primitives';
import { searchCourse } from '../services/lasakApi';

// Course search (Increment 7): GET /api/lasak/search?q= via lasakApi, with a
// labelled demo fallback over the fixture catalogue when the API/endpoint is
// unreachable. Query lives in the URL (?q=) so shell search and deep links
// land here with results already loading.

const TYPE_META = {
  module: { label: 'Module', icon: 'bi-collection' },
  topic: { label: 'Topic', icon: 'bi-journal-text' },
  lesson: { label: 'Lesson', icon: 'bi-book' },
};

export default function Search() {
  const [searchParams, setSearchParams] = useSearchParams();
  const query = searchParams.get('q') || '';
  const [draft, setDraft] = useState(query);
  const [state, setState] = useState({ status: 'idle', results: [], simulated: false, fallbackReason: null, error: null });
  const requestRef = useRef(0);

  useEffect(() => { setDraft(query); }, [query]);

  const runSearch = useCallback(async (q) => {
    const trimmed = q.trim();
    if (!trimmed) {
      setState({ status: 'idle', results: [], simulated: false, fallbackReason: null, error: null });
      return;
    }
    const requestId = ++requestRef.current;
    setState((s) => ({ ...s, status: 'loading', error: null }));
    try {
      const result = await searchCourse(trimmed);
      if (requestRef.current !== requestId) return; // stale response
      setState({
        status: 'ready', results: result.results,
        simulated: Boolean(result.simulated), fallbackReason: result.fallbackReason || null,
        error: null,
      });
    } catch (error) {
      if (requestRef.current !== requestId) return;
      setState({ status: 'error', results: [], simulated: false, fallbackReason: null, error });
    }
  }, []);

  useEffect(() => { runSearch(query); }, [query, runSearch]);

  const submit = (event) => {
    event.preventDefault();
    const trimmed = draft.trim();
    if (trimmed === query) runSearch(trimmed);
    else setSearchParams(trimmed ? { q: trimmed } : {});
  };

  return (
    <AppShell>
      <div className="tw-flex tw-flex-wrap tw-items-start tw-gap-3 tw-mb-6">
        <div className="tw-flex-1 tw-min-w-[220px]">
          <h1 className="tw-font-display tw-text-3xl sm:tw-text-4xl tw-font-bold">Search the Course</h1>
          <p className="tw-text-muted tw-mt-1">Find modules, topics and lessons across all eighteen modules.</p>
        </div>
        {state.status === 'ready' && state.simulated && (
          <SimulatedDataBadge fallbackReason={state.fallbackReason} />
        )}
      </div>

      <GlassCard aria-label="Course search" className="tw-mb-4">
        <form role="search" onSubmit={submit} className="tw-grid tw-gap-3 sm:tw-grid-cols-[1fr_auto] sm:tw-items-end">
          <Field label="Search modules, topics and lessons" htmlFor="course-search-input"
            hint="Try “keywords”, “SEO”, “agent” or a module number.">
            <TextInput id="course-search-input" type="search" value={draft} autoFocus
              onChange={(e) => setDraft(e.target.value)}
              placeholder="e.g. Google Ads keywords" />
          </Field>
          <Button type="submit" disabled={state.status === 'loading'}>
            <i className={`bi ${state.status === 'loading' ? 'bi-arrow-repeat tw-animate-spin' : 'bi-search'}`} aria-hidden="true" />
            {state.status === 'loading' ? 'Searching…' : 'Search'}
          </Button>
        </form>
      </GlassCard>

      {state.status === 'loading' && <LoadingSkeleton rows={3} label={`Searching for ${query}`} />}

      {state.status === 'error' && (
        <GlassCard className="tw-text-center tw-py-10" role="alert">
          <i className="bi bi-exclamation-triangle tw-text-3xl tw-text-error" aria-hidden="true" />
          <h2 className="tw-font-display tw-text-xl tw-font-bold tw-mt-2">Search could not run</h2>
          <p className="tw-text-sm tw-text-muted tw-mt-2 tw-mb-5">
            {state.error?.message || 'Something went wrong.'}
          </p>
          <Button onClick={() => runSearch(query)}>
            <i className="bi bi-arrow-clockwise" aria-hidden="true" /> Try again
          </Button>
        </GlassCard>
      )}

      {state.status === 'idle' && (
        <GlassCard>
          <EmptyState icon="bi-search" title="What are you looking for?"
            message="Type a topic, skill or module above — results link straight into the lesson." />
        </GlassCard>
      )}

      {state.status === 'ready' && (
        <GlassCard aria-label="Search results">
          <h2 className="tw-font-display tw-text-xl tw-font-bold tw-mb-1">
            {state.results.length} result{state.results.length === 1 ? '' : 's'} for “{query}”
          </h2>
          {state.simulated && (
            <div className="tw-mb-3">
              <Notice tone="info">
                Simulated demo search over the sample catalogue — live search appears once the API is reachable.
              </Notice>
            </div>
          )}
          {state.results.length === 0 ? (
            <EmptyState icon="bi-search" title="No matches found"
              message={`Nothing matched “${query}”. Try a shorter term, a skill name, or browse the World Map.`}
              action={<Button to="/map" variant="ghost"><i className="bi bi-map" aria-hidden="true" /> Open World Map</Button>} />
          ) : (
            <ul className="tw-grid tw-gap-3 tw-mt-3">
              {state.results.map((result) => {
                const meta = TYPE_META[result.type] || TYPE_META.topic;
                return (
                  <li key={result.id}
                    className="tw-rounded-lasak tw-border tw-border-solid tw-border-outlineVariant tw-bg-containerLow tw-p-4">
                    <p className="tw-flex tw-flex-wrap tw-items-center tw-gap-2">
                      <Link to={result.path}
                        className="tw-font-display tw-font-bold tw-flex-1 tw-min-w-[180px] tw-text-primary hover:tw-underline">
                        {result.title}
                      </Link>
                      <Chip icon={meta.icon}>{meta.label}{result.lessonKind ? ` · ${result.lessonKind}` : ''}</Chip>
                      {result.moduleNumber != null && (
                        <Chip icon="bi-collection">
                          Module {String(result.moduleNumber).padStart(2, '0')}
                        </Chip>
                      )}
                    </p>
                    {(result.moduleTitle || result.topicTitle) && (
                      <p className="tw-text-xs tw-text-muted tw-mt-1">
                        {[result.moduleTitle, result.type === 'lesson' ? result.topicTitle : '']
                          .filter(Boolean).join(' · ')}
                      </p>
                    )}
                    {result.snippet && <p className="tw-text-sm tw-text-muted tw-mt-1.5">{result.snippet}</p>}
                  </li>
                );
              })}
            </ul>
          )}
        </GlassCard>
      )}
    </AppShell>
  );
}
