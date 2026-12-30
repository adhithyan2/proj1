import React, { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Button, Chip, EmptyState, GlassCard, LoadingSkeleton, Notice, SimulatedDataBadge,
} from './primitives';
import { addBookmark, getBookmarks, removeBookmark } from '../services/lasakApi';

// Increment 7 student polish widgets: bookmarks, weak-skill recommendations,
// streak calendar, achievement history. All data comes from lasakApi
// normalizers; demo fallbacks arrive simulated:true and are labelled, and
// bookmark writes never fake success (errors surface, state unchanged).

export function useBookmarks() {
  const [state, setState] = useState({
    status: 'loading', bookmarks: [], simulated: false, fallbackReason: null, error: null,
  });
  const load = useCallback(async () => {
    setState((s) => ({ ...s, status: 'loading', error: null }));
    try {
      const result = await getBookmarks();
      setState({
        status: 'ready', bookmarks: result.bookmarks,
        simulated: Boolean(result.simulated), fallbackReason: result.fallbackReason || null,
        error: null,
      });
    } catch (error) {
      setState((s) => ({ ...s, status: 'error', error }));
    }
  }, []);
  useEffect(() => { load(); }, [load]);
  return { ...state, retry: load, setBookmarks: (bookmarks) => setState((s) => ({ ...s, bookmarks })) };
}

const sameTopic = (a, b) => a != null && b != null && String(a) === String(b);

export function BookmarkToggle({ topicId, topicTitle, bookmarksState, compact = false }) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);
  if (topicId == null) return null;
  const { bookmarks, simulated, status, setBookmarks } = bookmarksState;
  const saved = bookmarks.some((b) => sameTopic(b.topicId, topicId));

  const toggle = async () => {
    if (busy) return;
    setError(null);
    if (simulated) {
      setError('Demo preview — bookmarks are not saved here. Sign in with live data to bookmark topics.');
      return;
    }
    setBusy(true);
    try {
      if (saved) {
        await removeBookmark(topicId);
        setBookmarks(bookmarks.filter((b) => !sameTopic(b.topicId, topicId)));
      } else {
        const { bookmark } = await addBookmark(topicId);
        setBookmarks([bookmark, ...bookmarks.filter((b) => !sameTopic(b.topicId, topicId))]);
      }
    } catch (toggleError) {
      setError(`Bookmark could not be ${saved ? 'removed' : 'saved'}: ${toggleError?.message || 'something went wrong.'} Nothing was changed.`);
    } finally {
      setBusy(false);
    }
  };

  return (
    <span className="tw-inline-grid tw-gap-1.5 tw-justify-items-start">
      <button type="button" onClick={toggle} disabled={busy || status === 'loading'}
        aria-pressed={saved}
        aria-label={saved
          ? `Remove bookmark for ${topicTitle || 'this topic'}`
          : `Bookmark ${topicTitle || 'this topic'} for later`}
        title={simulated ? 'Demo preview — bookmarks are not saved here' : undefined}
        className={`tw-inline-flex tw-items-center tw-gap-1.5 tw-min-h-[44px] ${compact ? 'tw-px-2.5' : 'tw-px-3.5'} tw-rounded-lasak tw-border tw-border-solid tw-text-sm tw-font-semibold tw-transition-colors tw-duration-state disabled:tw-opacity-50 ${saved ? 'tw-border-gold tw-text-gold tw-bg-container' : 'tw-border-outlineVariant tw-text-muted hover:tw-text-ink hover:tw-border-gold'}`}>
        <i className={`bi ${busy ? 'bi-arrow-repeat tw-animate-spin' : saved ? 'bi-bookmark-fill' : 'bi-bookmark'}`} aria-hidden="true" />
        {busy ? 'Saving…' : saved ? 'Bookmarked' : 'Bookmark'}
      </button>
      {error && <span role="alert" className="tw-text-xs tw-font-semibold tw-text-error">{error}</span>}
    </span>
  );
}

export function BookmarksCard({ limit = null }) {
  const bookmarksState = useBookmarks();
  const { status, bookmarks, simulated, fallbackReason, error, retry } = bookmarksState;
  const shown = limit ? bookmarks.slice(0, limit) : bookmarks;
  return (
    <GlassCard aria-label="Bookmarked topics" id="bookmarks">
      <div className="tw-flex tw-flex-wrap tw-items-center tw-gap-3 tw-mb-3">
        <h2 className="tw-font-display tw-text-xl tw-font-bold tw-flex-1">
          <i className="bi bi-bookmark tw-text-gold tw-mr-2" aria-hidden="true" />Bookmarks
        </h2>
        {simulated && status === 'ready' && <SimulatedDataBadge fallbackReason={fallbackReason} />}
      </div>
      {status === 'loading' ? (
        <LoadingSkeleton rows={1} label="Loading bookmarks" />
      ) : status === 'error' ? (
        <div className="tw-grid tw-gap-3 tw-justify-items-start" role="alert">
          <Notice>Bookmarks could not be loaded: {error?.message || 'something went wrong.'}</Notice>
          <Button variant="ghost" onClick={retry}>
            <i className="bi bi-arrow-clockwise" aria-hidden="true" /> Try again
          </Button>
        </div>
      ) : bookmarks.length === 0 ? (
        <EmptyState icon="bi-bookmark" title="No bookmarks yet"
          message="Tap Bookmark on any topic on the World Map or in a lesson to save it here."
          action={<Button to="/map" variant="ghost"><i className="bi bi-map" aria-hidden="true" /> Open World Map</Button>} />
      ) : (
        <>
          <ul className="tw-grid tw-gap-2">
            {shown.map((bookmark) => (
              <li key={bookmark.id}
                className="tw-flex tw-flex-wrap tw-items-center tw-gap-3 tw-rounded-lasak tw-border tw-border-solid tw-border-outlineVariant tw-bg-containerLow tw-p-3">
                <span className="tw-flex-1 tw-min-w-[180px]">
                  <Link to={bookmark.path}
                    className="tw-font-semibold tw-text-sm tw-text-primary hover:tw-underline">
                    {bookmark.topicTitle}
                  </Link>
                  <span className="tw-block tw-text-xs tw-text-muted">
                    {bookmark.moduleNumber != null
                      ? `Module ${String(bookmark.moduleNumber).padStart(2, '0')}${bookmark.moduleTitle ? ` · ${bookmark.moduleTitle}` : ''}`
                      : bookmark.moduleTitle}
                    {bookmark.when ? ` · saved ${bookmark.when}` : ''}
                  </span>
                </span>
                <BookmarkToggle topicId={bookmark.topicId} topicTitle={bookmark.topicTitle}
                  bookmarksState={bookmarksState} compact />
              </li>
            ))}
          </ul>
          {limit && bookmarks.length > limit && (
            <p className="tw-text-sm tw-text-muted tw-mt-3">
              Showing {limit} of {bookmarks.length} — see all on your{' '}
              <Link to="/profile#bookmarks" className="tw-text-primary tw-underline">profile</Link>.
            </p>
          )}
          {simulated && (
            <p className="tw-text-xs tw-text-muted tw-mt-3">
              Simulated demo bookmarks — sign in with live data for your real saved topics.
            </p>
          )}
        </>
      )}
    </GlassCard>
  );
}

export function WeakSkillRecommendations({ recommendations = [] }) {
  return (
    <GlassCard aria-label="Recommended practice for weak skills">
      <h2 className="tw-font-display tw-text-xl tw-font-bold tw-mb-1">Recommended Practice</h2>
      <p className="tw-text-sm tw-text-muted tw-mb-4">
        Targeted activities for the skills that need the most work.
      </p>
      {recommendations.length === 0 ? (
        <EmptyState icon="bi-bullseye" title="No recommendations right now"
          message="When a skill needs attention, a targeted practice activity will appear here." />
      ) : (
        <ul className="tw-grid tw-gap-3">
          {recommendations.map((rec) => (
            <li key={rec.id}
              className="tw-rounded-lasak tw-border tw-border-solid tw-border-outlineVariant tw-bg-containerLow tw-p-4">
              <p className="tw-flex tw-flex-wrap tw-items-center tw-gap-2">
                <span className="tw-font-semibold tw-flex-1 tw-min-w-[160px]">{rec.activityTitle}</span>
                <Chip icon="bi-bullseye" tone="tw-text-gold tw-border-gold">{rec.label}</Chip>
                {rec.moduleNumber != null && (
                  <Chip icon="bi-collection">Module {String(rec.moduleNumber).padStart(2, '0')}</Chip>
                )}
              </p>
              {rec.reason && <p className="tw-text-sm tw-text-muted tw-mt-1.5">{rec.reason}</p>}
              <div className="tw-mt-3">
                <Button to={rec.path} variant="ghost"
                  aria-label={`Start recommended practice: ${rec.activityTitle}`}>
                  <i className="bi bi-pencil-square" aria-hidden="true" /> Start practice
                </Button>
              </div>
            </li>
          ))}
        </ul>
      )}
    </GlassCard>
  );
}

export function StreakCalendar({ calendar = [], streakDays = null }) {
  const activeDays = calendar.filter((d) => d.active).length;
  return (
    <GlassCard aria-label="Learning streak calendar">
      <div className="tw-flex tw-flex-wrap tw-items-center tw-gap-3 tw-mb-1">
        <h2 className="tw-font-display tw-text-xl tw-font-bold tw-flex-1">
          <i className="bi bi-fire tw-text-gold tw-mr-2" aria-hidden="true" />Streak Calendar
        </h2>
        {streakDays != null && (
          <Chip icon="bi-fire" tone="tw-text-gold tw-border-outlineVariant">
            <span className="tw-font-mono tw-tabular-nums">{streakDays}</span>-day streak
          </Chip>
        )}
      </div>
      {calendar.length === 0 ? (
        <EmptyState icon="bi-calendar3" title="No streak history yet"
          message="Your daily learning activity will appear here once the API reports it." />
      ) : (
        <>
          <p className="tw-text-sm tw-text-muted tw-mb-3">
            Active on <span className="tw-font-mono tw-tabular-nums">{activeDays}</span> of the
            last <span className="tw-font-mono tw-tabular-nums">{calendar.length}</span> days.
            Darker cells earned more XP.
          </p>
          <ol className="tw-grid tw-grid-cols-7 tw-gap-1.5" aria-label="Daily activity, oldest to newest">
            {calendar.map((day) => {
              const intensity = !day.active ? 'tw-bg-containerHigh'
                : day.xp >= 150 ? 'tw-bg-gold'
                  : day.xp >= 80 ? 'tw-bg-secondaryContainer'
                    : 'tw-bg-primaryContainer';
              const label = `${day.date}: ${day.active ? `active, ${day.xp} XP` : 'no activity'}`;
              return (
                <li key={day.date} title={label} aria-label={label}
                  className={`tw-aspect-square tw-min-h-[28px] tw-rounded-lasakSm tw-border tw-border-solid tw-border-outlineVariant ${intensity}`} />
              );
            })}
          </ol>
          <p className="tw-flex tw-items-center tw-gap-2 tw-text-xs tw-text-muted tw-mt-3" aria-hidden="true">
            Less
            <span className="tw-w-4 tw-h-4 tw-rounded-lasakSm tw-bg-containerHigh tw-border tw-border-solid tw-border-outlineVariant" />
            <span className="tw-w-4 tw-h-4 tw-rounded-lasakSm tw-bg-primaryContainer" />
            <span className="tw-w-4 tw-h-4 tw-rounded-lasakSm tw-bg-secondaryContainer" />
            <span className="tw-w-4 tw-h-4 tw-rounded-lasakSm tw-bg-gold" />
            More XP
          </p>
        </>
      )}
    </GlassCard>
  );
}

const ACHIEVEMENT_ICONS = {
  badge: 'bi-award', streak: 'bi-fire', module: 'bi-collection',
  topic: 'bi-check-circle', simulation: 'bi-joystick', boss: 'bi-trophy',
  certificate: 'bi-patch-check', level: 'bi-stars',
};

export function AchievementHistory({ history = [], limit = null }) {
  const shown = limit ? history.slice(0, limit) : history;
  return (
    <GlassCard aria-label="Achievement history">
      <h2 className="tw-font-display tw-text-xl tw-font-bold tw-mb-3">
        <i className="bi bi-trophy tw-text-gold tw-mr-2" aria-hidden="true" />Achievement History
      </h2>
      {history.length === 0 ? (
        <EmptyState icon="bi-trophy" title="No achievements yet"
          message="Badges, streaks and module completions will be recorded here." />
      ) : (
        <ul className="tw-grid tw-gap-2">
          {shown.map((item) => (
            <li key={item.id}
              className="tw-flex tw-items-start tw-gap-3 tw-py-2 tw-border-b tw-border-solid tw-border-outlineVariant last:tw-border-b-0">
              <span className="tw-flex tw-items-center tw-justify-center tw-w-10 tw-h-10 tw-shrink-0 tw-rounded-lasak tw-bg-containerHigh tw-text-gold" aria-hidden="true">
                <i className={`bi ${ACHIEVEMENT_ICONS[item.type] || 'bi-award'}`} />
              </span>
              <span className="tw-flex-1 tw-min-w-0">
                <span className="tw-block tw-font-semibold tw-text-sm">{item.title}</span>
                {item.detail && <span className="tw-block tw-text-xs tw-text-muted">{item.detail}</span>}
                {item.when && <span className="tw-block tw-text-xs tw-text-muted">{item.when}</span>}
              </span>
              {item.xp > 0 && (
                <Chip icon="bi-stars">+<span className="tw-font-mono tw-tabular-nums">{item.xp}</span> XP</Chip>
              )}
            </li>
          ))}
        </ul>
      )}
    </GlassCard>
  );
}
