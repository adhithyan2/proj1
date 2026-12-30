// Feature flags. VITE_LEGACY_NAV defaults to false: legacy PadiMate surfaces
// (StudyVerse, CodeArena, quizzes, videos, tutor, coach, college) are hidden
// from navigation. Their routes still exist and work when visited directly.
// Set VITE_LEGACY_NAV=true in frontend/.env.local to restore legacy nav links.
export const LEGACY_NAV = import.meta.env.VITE_LEGACY_NAV === 'true';
