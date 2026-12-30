import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import AppShell from '../components/AppShell';
import {
  Button, Chip, DataSourceBadge, EmptyState, ErrorState, GlassCard,
  LoadingSkeleton, Notice,
} from '../components/primitives';
import { useLasakData } from '../hooks/useLasakData';
import {
  getLeaderboard, getNotifications, markAllNotificationsRead,
  markNotificationRead, updateLeaderboardOptIn,
} from '../services/lasakApi';

// Increment 5: notifications centre + leaderboard.
// Backend notification reads are POST /notifications/<id>/read and
// POST /notifications/read-all. Mutations are real-API only; demo data is
// labelled and never pretends a write succeeded.

const NOTIFICATION_TYPES = {
  assignment: ['Assignment', 'bi-journal-check'],
  review: ['Review', 'bi-clipboard-check'],
  submission: ['Submission', 'bi-send-check'],
  capstone: ['Capstone', 'bi-kanban'],
  certificate: ['Certificate', 'bi-award'],
  badge: ['Badge', 'bi-award'],
  xp: ['XP', 'bi-stars'],
  streak: ['Streak', 'bi-fire'],
  simulation: ['Simulation', 'bi-joystick'],
  boss: ['Boss challenge', 'bi-trophy'],
  deadline: ['Deadline', 'bi-alarm'],
  staff: ['Staff message', 'bi-person-badge'],
  system: ['System', 'bi-info-circle'],
  info: ['Update', 'bi-bell'],
};
const typeMeta = (type) => NOTIFICATION_TYPES[String(type || 'info').toLowerCase()]
  || [String(type).replace(/_/g, ' '), 'bi-bell'];

export function NotificationsCentre() {
  const { status, data, error, retry } = useLasakData(getNotifications);
  const [readIds, setReadIds] = useState([]);
  const [allRead, setAllRead] = useState(false);
  const [busy, setBusy] = useState('');
  const [notice, setNotice] = useState(null);

  if (status === 'loading') return <AppShell><LoadingSkeleton rows={4} label="Loading notifications" /></AppShell>;
  if (status === 'error') return <AppShell><ErrorState message={error?.message} onRetry={retry} /></AppShell>;

  const demo = data.simulated;
  const notifications = data.notifications.map((n) => ({
    ...n, read: n.read || allRead || readIds.includes(n.id),
  }));
  const unread = notifications.filter((n) => !n.read).length;

  const handleRead = async (notification) => {
    if (notification.read || busy) return;
    if (demo) {
      setNotice({ tone: 'error', message: 'Demo preview: nothing was marked read. Sign in with live data for your real inbox.' });
      return;
    }
    setBusy(`read-${notification.id}`);
    setNotice(null);
    try {
      await markNotificationRead(notification.id);
      setReadIds((ids) => [...ids, notification.id]);
    } catch (readError) {
      setNotice({ tone: 'error', message: `Could not mark as read: ${readError?.message || 'something went wrong.'}` });
    } finally {
      setBusy('');
    }
  };

  const handleReadAll = async () => {
    if (busy || unread === 0) return;
    if (demo) {
      setNotice({ tone: 'error', message: 'Demo preview: nothing was marked read. Sign in with live data for your real inbox.' });
      return;
    }
    setBusy('read-all');
    setNotice(null);
    try {
      await markAllNotificationsRead();
      setAllRead(true);
      setNotice({ tone: 'success', message: 'All notifications marked as read.' });
    } catch (readError) {
      setNotice({ tone: 'error', message: `Could not mark all as read: ${readError?.message || 'something went wrong.'}` });
    } finally {
      setBusy('');
    }
  };

  return (
    <AppShell>
      <div className="tw-flex tw-flex-wrap tw-items-start tw-gap-3 tw-mb-6">
        <div className="tw-flex-1 tw-min-w-[220px]">
          <h1 className="tw-font-display tw-text-3xl sm:tw-text-4xl tw-font-bold">Notifications</h1>
          <p className="tw-text-muted tw-mt-1">
            {unread > 0 ? `${unread} unread notification${unread === 1 ? '' : 's'}.` : 'You are all caught up.'}
          </p>
        </div>
        <DataSourceBadge simulated={demo} fallbackReason={data.fallbackReason} />
        <Button variant="ghost" onClick={handleReadAll} disabled={Boolean(busy) || unread === 0}>
          <i className={`bi ${busy === 'read-all' ? 'bi-arrow-repeat tw-animate-spin' : 'bi-check2-all'}`} aria-hidden="true" />
          {busy === 'read-all' ? 'Marking…' : 'Mark all read'}
        </Button>
      </div>
      {demo && (
        <div className="tw-mb-4">
          <Notice tone="info">
            Simulated demo preview — live notifications appear here once you sign in and the API is reachable.
          </Notice>
        </div>
      )}
      {notice && <div className="tw-mb-4"><Notice tone={notice.tone}>{notice.message}</Notice></div>}

      {notifications.length === 0 ? (
        <GlassCard>
          <EmptyState icon="bi-bell-slash" title="No notifications"
            message="Reviews, badges, deadlines and capstone updates will land here." />
        </GlassCard>
      ) : (
        <GlassCard aria-label="Notification list" className="tw-p-2 sm:tw-p-3">
          <ul className="tw-grid">
            {notifications.map((notification) => {
              const [typeLabel, typeIcon] = typeMeta(notification.type);
              const content = (
                <>
                  <span className="tw-flex tw-items-center tw-justify-center tw-w-10 tw-h-10 tw-rounded-lasak tw-bg-containerHigh tw-text-primary tw-shrink-0" aria-hidden="true">
                    <i className={`bi ${typeIcon}`} />
                  </span>
                  <span className="tw-flex-1 tw-min-w-0">
                    <span className="tw-flex tw-flex-wrap tw-items-center tw-gap-2">
                      {!notification.read && (
                        <span className="tw-w-2 tw-h-2 tw-rounded-full tw-bg-primary tw-shrink-0" aria-hidden="true" />
                      )}
                      <span className={`tw-text-sm ${notification.read ? 'tw-font-semibold tw-opacity-80' : 'tw-font-bold'}`}>
                        {notification.title}
                      </span>
                      <Chip icon={typeIcon}>{typeLabel}</Chip>
                      {notification.when && <span className="tw-text-xs tw-text-muted">{notification.when}</span>}
                    </span>
                    {notification.message && (
                      <span className="tw-block tw-text-sm tw-text-muted tw-mt-0.5">{notification.message}</span>
                    )}
                  </span>
                  {!notification.read && (
                    <span className="tw-text-xs tw-font-semibold tw-text-primary tw-shrink-0">
                      {busy === `read-${notification.id}` ? 'Marking…' : 'Mark read'}
                    </span>
                  )}
                </>
              );
              const cls = `tw-w-full tw-text-left tw-flex tw-items-start tw-gap-3 tw-rounded-lasak tw-px-3 tw-py-3 tw-min-h-[44px] hover:tw-bg-container ${notification.read ? 'tw-opacity-75' : ''}`;
              return (
                <li key={notification.id} className="tw-border-b tw-border-solid tw-border-outlineVariant/60 last:tw-border-b-0">
                  {notification.url && notification.url.startsWith('/') ? (
                    <Link to={notification.url} className={cls} onClick={() => handleRead(notification)}
                      aria-label={`${notification.title}${notification.read ? '' : ' (unread)'}`}>
                      {content}
                    </Link>
                  ) : (
                    <button type="button" className={cls} onClick={() => handleRead(notification)}
                      disabled={notification.read || Boolean(busy)}
                      aria-label={`${notification.title}${notification.read ? ' (read)' : ' (unread — activate to mark read)'}`}>
                      {content}
                    </button>
                  )}
                </li>
              );
            })}
          </ul>
        </GlassCard>
      )}
    </AppShell>
  );
}

// --- Leaderboard -----------------------------------------------------------------

export function LeaderboardOptInToggle({ optedIn, demo, onChange }) {
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState(null);
  const [value, setValue] = useState(optedIn);

  const handleToggle = async (next) => {
    if (busy) return;
    if (demo) {
      setNotice('Demo preview: your preference was not saved. Sign in with live data to change leaderboard visibility.');
      return;
    }
    setBusy(true);
    setNotice(null);
    try {
      const result = await updateLeaderboardOptIn(next);
      setValue(result.optedIn);
      if (onChange) onChange(result.optedIn);
    } catch (error) {
      setNotice(`Could not save: ${error?.message || 'something went wrong.'}`);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div>
      <label className="tw-flex tw-items-start tw-gap-3 tw-min-h-[44px] tw-cursor-pointer">
        <input type="checkbox" className="tw-w-5 tw-h-5 tw-mt-0.5" checked={Boolean(value)}
          disabled={busy}
          onChange={(e) => handleToggle(e.target.checked)}
          aria-label="Show me on the leaderboard" />
        <span>
          <span className="tw-block tw-text-sm tw-font-semibold">Show me on the leaderboard</span>
          <span className="tw-block tw-text-xs tw-text-muted">
            {value == null
              ? 'Your current visibility is not reported by the API — tick to opt in, or tick then untick to opt out explicitly.'
              : value
                ? 'Your name and XP are visible to other students.'
                : 'You are hidden from the leaderboard. Your XP still counts for your own progress.'}
            {busy ? ' Saving…' : ''}
          </span>
        </span>
      </label>
      {notice && <p role="alert" className="tw-text-sm tw-text-error tw-mt-2">{notice}</p>}
    </div>
  );
}

export function LeaderboardPage() {
  const { status, data, error, retry } = useLasakData(getLeaderboard);
  const [optedInOverride, setOptedInOverride] = useState(null);

  if (status === 'loading') return <AppShell><LoadingSkeleton rows={4} label="Loading leaderboard" /></AppShell>;
  if (status === 'error') return <AppShell><ErrorState message={error?.message} onRetry={retry} /></AppShell>;

  const demo = data.simulated;
  const optedIn = optedInOverride != null ? optedInOverride : data.optedIn;
  const medal = (rank) => (rank === 1 ? 'bi-trophy-fill tw-text-gold'
    : rank === 2 ? 'bi-award-fill tw-text-muted'
      : rank === 3 ? 'bi-award-fill tw-text-secondary' : null);

  return (
    <AppShell>
      <div className="tw-flex tw-flex-wrap tw-items-start tw-gap-3 tw-mb-6">
        <div className="tw-flex-1 tw-min-w-[220px]">
          <h1 className="tw-font-display tw-text-3xl sm:tw-text-4xl tw-font-bold">Leaderboard</h1>
          <p className="tw-text-muted tw-mt-1">Top XP earners across LASAK EDU. Visibility is opt-in.</p>
        </div>
        <DataSourceBadge simulated={demo} fallbackReason={data.fallbackReason} />
      </div>
      {demo && (
        <div className="tw-mb-4">
          <Notice tone="info">Simulated demo preview — sign in with live data to see the real leaderboard.</Notice>
        </div>
      )}

      <div className="tw-grid tw-gap-4 lg:tw-grid-cols-[1fr_minmax(260px,340px)] tw-items-start">
        <GlassCard aria-label="Leaderboard rankings">
          {data.entries.length === 0 ? (
            <EmptyState icon="bi-trophy" title="No one on the board yet"
              message="Opt in and earn XP to claim the first spot." />
          ) : (
            <ol className="tw-grid">
              {data.entries.map((entry) => (
                <li key={entry.studentId}
                  className={`tw-flex tw-items-center tw-gap-3 tw-rounded-lasak tw-px-3 tw-py-3 tw-border-b tw-border-solid tw-border-outlineVariant/60 last:tw-border-b-0 ${entry.isCurrentUser ? 'tw-bg-container tw-border tw-border-primary' : ''}`}>
                  <span className="tw-font-mono tw-font-bold tw-tabular-nums tw-w-10 tw-text-center">
                    {medal(entry.rank)
                      ? <i className={`bi ${medal(entry.rank)} tw-text-xl`} aria-hidden="true" />
                      : `#${entry.rank}`}
                    <span className="tw-sr-only">Rank {entry.rank}</span>
                  </span>
                  <span className="tw-flex-1 tw-min-w-0">
                    <span className="tw-block tw-font-semibold tw-truncate">
                      {entry.name}{entry.isCurrentUser ? ' (you)' : ''}
                    </span>
                    {entry.level != null && (
                      <span className="tw-block tw-text-xs tw-text-muted">Level {entry.level}</span>
                    )}
                  </span>
                  <Chip icon="bi-stars">
                    <span className="tw-font-mono tw-tabular-nums">{entry.xp.toLocaleString()}</span> XP
                  </Chip>
                </li>
              ))}
            </ol>
          )}
          {data.currentUser && !data.entries.some((e) => e.isCurrentUser) && (
            <p className="tw-text-sm tw-text-muted tw-mt-3">
              Your rank: #{data.currentUser.rank} · {data.currentUser.xp.toLocaleString()} XP
              {optedIn === false ? ' (hidden — opt in to appear above)' : ''}
            </p>
          )}
        </GlassCard>

        <GlassCard aria-label="Leaderboard visibility">
          <h2 className="tw-font-display tw-text-xl tw-font-bold tw-mb-3">Your visibility</h2>
          <LeaderboardOptInToggle key={String(optedIn)} optedIn={optedIn} demo={demo}
            onChange={setOptedInOverride} />
          <p className="tw-text-xs tw-text-muted tw-mt-3">
            You can change this any time here or on your{' '}
            <Link to="/profile" className="tw-text-primary tw-font-semibold">profile</Link>.
          </p>
        </GlassCard>
      </div>
    </AppShell>
  );
}
