import React, { useEffect, useRef, useState } from 'react';
import { Link, NavLink, useLocation, useNavigate } from 'react-router-dom';
import { logout } from '../../services/auth';
import { Chip } from './primitives';
import { getNotifications, getStoredRole, isAdminRole, isStaffRole, isTrainerRole, markNotificationRead } from '../services/lasakApi';

// LASAK navigation. Unbuilt areas are omitted entirely (no dead buttons);
// legacy PadiMate surfaces are gated behind VITE_LEGACY_NAV (see ../config.js).
// Staff link only appears for staff roles; Admin is role-aware (see below).
const NAV = [
  { to: '/dashboard', label: 'Dashboard', icon: 'bi-speedometer2' },
  { to: '/map', label: 'World Map', icon: 'bi-map' },
  { to: '/search', label: 'Search', icon: 'bi-search' },
  { to: '/assignments', label: 'Assignments', icon: 'bi-journal-check' },
  { to: '/simulations', label: 'Simulations', icon: 'bi-joystick' },
  { to: '/capstone', label: 'Capstone', icon: 'bi-kanban' },
  { to: '/certificates', label: 'Certificates', icon: 'bi-award' },
  { to: '/leaderboard', label: 'Leaderboard', icon: 'bi-trophy' },
  { to: '/notifications', label: 'Notifications', icon: 'bi-bell' },
  { to: '/tutor', label: 'Tutor', icon: 'bi-chat-dots' },
  { to: '/workflows', label: 'Workflows', icon: 'bi-diagram-3' },
  { to: '/prompts', label: 'Prompts', icon: 'bi-journal-text' },
];
const STAFF_NAV = { to: '/staff', label: 'Staff', icon: 'bi-people' };
const ADMIN_NAV = { to: '/lasak-admin', label: 'Admin', icon: 'bi-shield-lock' };
const TRAINER_NAV = { to: '/trainer', label: 'Trainer', icon: 'bi-patch-check' };
const PROFILE_NAV = { to: '/profile', label: 'Profile', icon: 'bi-person-circle' };

function NotificationsBell() {
  const [state, setState] = useState({ notifications: [], unreadCount: 0, simulated: true });
  const [open, setOpen] = useState(false);
  const [error, setError] = useState(null);
  const wrapRef = useRef(null);

  useEffect(() => {
    let cancelled = false;
    getNotifications()
      .then((data) => { if (!cancelled) setState(data); })
      .catch(() => { /* demo-safe: bell simply shows an empty inbox */ });
    return () => { cancelled = true; };
  }, []);

  useEffect(() => {
    if (!open) return undefined;
    const onKey = (e) => { if (e.key === 'Escape') setOpen(false); };
    const onClick = (e) => { if (wrapRef.current && !wrapRef.current.contains(e.target)) setOpen(false); };
    document.addEventListener('keydown', onKey);
    document.addEventListener('mousedown', onClick);
    return () => {
      document.removeEventListener('keydown', onKey);
      document.removeEventListener('mousedown', onClick);
    };
  }, [open]);

  const handleRead = async (notification) => {
    if (notification.read || state.simulated) return;
    setError(null);
    try {
      await markNotificationRead(notification.id);
      setState((s) => ({
        ...s,
        notifications: s.notifications.map((n) => (n.id === notification.id ? { ...n, read: true } : n)),
        unreadCount: Math.max(0, s.unreadCount - 1),
      }));
    } catch (readError) {
      setError(readError?.message || 'Could not mark that notification as read.');
    }
  };

  return (
    <div className="tw-relative" ref={wrapRef}>
      <button type="button" onClick={() => setOpen((v) => !v)}
        aria-expanded={open} aria-haspopup="true"
        aria-label={state.unreadCount > 0 ? `Notifications, ${state.unreadCount} unread` : 'Notifications'}
        className="tw-relative tw-inline-flex tw-items-center tw-justify-center tw-w-11 tw-h-11 tw-rounded-lasak tw-text-muted hover:tw-text-ink hover:tw-bg-container">
        <i className="bi bi-bell" aria-hidden="true" />
        {state.unreadCount > 0 && (
          <span className="tw-absolute tw-top-1 tw-right-1 tw-min-w-[18px] tw-h-[18px] tw-px-1 tw-rounded-full tw-bg-secondaryContainer tw-text-white tw-text-[11px] tw-font-bold tw-flex tw-items-center tw-justify-center" aria-hidden="true">
            {state.unreadCount > 9 ? '9+' : state.unreadCount}
          </span>
        )}
      </button>
      {open && (
        <div role="menu" aria-label="Notifications"
          className="lasak-glass tw-absolute tw-right-0 tw-top-12 tw-z-40 tw-w-[320px] tw-max-w-[90vw] tw-rounded-lasakLg tw-shadow-glass tw-p-3">
          <p className="tw-flex tw-items-center tw-px-1 tw-mb-2">
            <span className="tw-font-display tw-font-bold tw-flex-1">Notifications</span>
            <Link to="/notifications" onClick={() => setOpen(false)}
              className="tw-text-xs tw-font-semibold tw-text-primary">View all</Link>
          </p>
          {error && <p role="alert" className="tw-text-sm tw-text-error tw-px-1 tw-mb-2">{error}</p>}
          {state.notifications.length === 0 ? (
            <p className="tw-text-sm tw-text-muted tw-px-1 tw-py-2">
              No notifications{state.simulated ? ' — live notifications appear here once the API is reachable' : ''}.
            </p>
          ) : (
            <ul className="tw-grid tw-gap-1 tw-max-h-[360px] tw-overflow-auto">
              {state.notifications.map((n) => (
                <li key={n.id}>
                  <button type="button" onClick={() => handleRead(n)}
                    aria-label={`${n.title}${n.read ? '' : ' (unread — activate to mark read)'}`}
                    className={`tw-w-full tw-text-left tw-rounded-lasak tw-px-3 tw-py-2 hover:tw-bg-container ${n.read ? 'tw-opacity-70' : ''}`}>
                    <span className="tw-flex tw-items-center tw-gap-2">
                      {!n.read && <span className="tw-w-2 tw-h-2 tw-rounded-full tw-bg-primary tw-shrink-0" aria-hidden="true" />}
                      <span className="tw-font-semibold tw-text-sm tw-flex-1">{n.title}</span>
                      {n.when && <span className="tw-text-xs tw-text-muted">{n.when}</span>}
                    </span>
                    {n.message && <span className="tw-block tw-text-sm tw-text-muted tw-mt-0.5">{n.message}</span>}
                  </button>
                </li>
              ))}
            </ul>
          )}
        </div>
      )}
    </div>
  );
}

export default function AppShell({ student, children }) {
  const navigate = useNavigate();
  const location = useLocation();
  const [unreadCount, setUnreadCount] = useState(0);
  const [searchDraft, setSearchDraft] = useState('');
  useEffect(() => {
    let cancelled = false;
    getNotifications()
      .then((data) => { if (!cancelled) setUnreadCount(data.unreadCount || 0); })
      .catch(() => { /* demo-safe: no badge */ });
    return () => { cancelled = true; };
  }, []);
  // Keep the shell search box in sync when arriving via /search?q=...
  useEffect(() => {
    if (location.pathname === '/search') {
      setSearchDraft(new URLSearchParams(location.search).get('q') || '');
    }
  }, [location.pathname, location.search]);
  const handleLogout = () => { logout(); navigate('/login'); };
  const submitSearch = (event) => {
    event.preventDefault();
    const q = searchDraft.trim();
    navigate(q ? `/search?q=${encodeURIComponent(q)}` : '/search');
  };
  const role = getStoredRole() || student?.role;
  // Admin link: shown for admin roles, and when no role is stored (the admin
  // page itself handles the resulting 401/403 gracefully). Hidden only when a
  // known non-admin role is stored.
  const nav = [
    ...NAV,
    ...(isStaffRole(role) ? [STAFF_NAV] : []),
    ...(!role || isTrainerRole(role) ? [TRAINER_NAV] : []),
    ...(!role || isAdminRole(role) ? [ADMIN_NAV] : []),
    PROFILE_NAV,
  ];
  return (
    <div className="lasak-root">
      <header className="tw-sticky tw-top-0 tw-z-30 tw-border-b tw-border-solid tw-border-outlineVariant tw-bg-surface/90 tw-backdrop-blur">
        {/* Row 1: brand, course search, XP/streak, bell, logout. */}
        <div className="tw-max-w-shell tw-mx-auto tw-px-4 sm:tw-px-6 tw-pt-3 tw-flex tw-items-center tw-gap-3">
          <Link to="/dashboard" className="tw-font-display tw-font-bold tw-text-lg tw-tracking-tight tw-shrink-0 tw-min-h-[44px] tw-inline-flex tw-items-center" aria-label="LASAK EDU home">
            <span className="tw-text-primary">LASAK</span>&nbsp;EDU
          </Link>
          <form role="search" onSubmit={submitSearch}
            className="tw-flex-1 tw-min-w-0 tw-max-w-md">
            <label htmlFor="shell-course-search" className="tw-sr-only">Search the course</label>
            <span className="tw-relative tw-block">
              <i className="bi bi-search tw-absolute tw-left-3 tw-top-1/2 tw--translate-y-1/2 tw-text-muted tw-pointer-events-none" aria-hidden="true" />
              <input id="shell-course-search" type="search" value={searchDraft}
                onChange={(e) => setSearchDraft(e.target.value)}
                placeholder="Search topics…"
                className="tw-w-full tw-min-h-[44px] tw-pl-9 tw-pr-3 tw-py-2 tw-rounded-lasak tw-border tw-border-solid tw-border-outlineVariant tw-bg-containerLow tw-text-ink tw-text-sm" />
            </span>
          </form>
          <div className="tw-ml-auto tw-flex tw-items-center tw-gap-2 tw-shrink-0">
            {student && (
              <>
                <span className="tw-hidden lg:tw-inline-flex">
                  <Chip icon="bi-fire" tone="tw-text-gold tw-border-outlineVariant"><span className="tw-font-mono tw-tabular-nums">{student.streakDays}</span>-day streak</Chip>
                </span>
                <span className="tw-hidden sm:tw-inline-flex">
                  <Chip icon="bi-stars"><span className="tw-font-mono tw-tabular-nums">{student.xp.toLocaleString()}</span> XP · Lv <span className="tw-font-mono tw-tabular-nums">{student.level}</span></Chip>
                </span>
              </>
            )}
            <NotificationsBell />
            <button type="button" onClick={handleLogout} aria-label="Log out"
              className="tw-inline-flex tw-items-center tw-gap-1.5 tw-min-h-[44px] tw-px-2.5 sm:tw-px-3 tw-rounded-lasak tw-text-sm tw-text-muted hover:tw-text-ink hover:tw-bg-container">
              <i className="bi bi-box-arrow-right" aria-hidden="true" /><span className="tw-hidden md:tw-inline">Log out</span>
            </button>
          </div>
        </div>
        {/* Row 2: primary nav as one intentional scrollable row — compact
            items, no wrapping/overlap at 1280, 1024 or 390px. */}
        <div className="tw-max-w-shell tw-mx-auto tw-px-4 sm:tw-px-6">
          <nav aria-label="Primary" className="lasak-nav-scroll tw-flex tw-flex-nowrap tw-gap-1 tw-py-1.5">
            {nav.map((item) => (
              <NavLink key={item.to} to={item.to}
                className={({ isActive }) => `tw-inline-flex tw-items-center tw-gap-1.5 tw-shrink-0 tw-whitespace-nowrap tw-min-h-[44px] tw-px-2.5 tw-py-2 tw-rounded-lasak tw-text-[13px] tw-font-semibold tw-transition-colors tw-duration-state ${isActive ? 'tw-bg-primaryContainer tw-text-white' : 'tw-text-muted hover:tw-text-ink hover:tw-bg-container'}`}>
                <i className={`bi ${item.icon}`} aria-hidden="true" />{item.label}
                {item.to === '/notifications' && unreadCount > 0 && (
                  <span className="tw-min-w-[18px] tw-h-[18px] tw-px-1 tw-rounded-full tw-bg-secondaryContainer tw-text-white tw-text-[11px] tw-font-bold tw-flex tw-items-center tw-justify-center"
                    aria-label={`${unreadCount} unread`}>
                    {unreadCount > 9 ? '9+' : unreadCount}
                  </span>
                )}
              </NavLink>
            ))}
          </nav>
        </div>
      </header>
      <main className="tw-max-w-shell tw-mx-auto tw-px-4 sm:tw-px-6 tw-py-6 tw-animate-lasakEnter">{children}</main>
    </div>
  );
}
