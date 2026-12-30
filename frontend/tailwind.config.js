/** LASAK EDU design tokens (Stitch design system, dark theme primary).
 * Prefix decision: 'tw-' — Bootstrap 5 is still loaded for legacy routes and
 * defines colliding utilities (.container, .flex helpers, .text-*, spacing).
 * Prefixing every Tailwind utility (tw-flex, lg:tw-grid, ...) makes collisions
 * impossible during coexistence, at the cost of slightly longer class names.
 * Preflight is disabled so Tailwind's reset cannot disturb legacy Bootstrap pages.
 */
/** @type {import('tailwindcss').Config} */
export default {
  prefix: 'tw-',
  content: ['./index.html', './src/**/*.{js,jsx}'],
  corePlugins: { preflight: false },
  theme: {
    extend: {
      colors: {
        canvas: '#0B1120',
        surface: '#0F172A',
        containerLow: '#111A2E',
        container: '#162038',
        containerHigh: '#1E293B',
        containerHighest: '#293548',
        ink: '#F1F5F9',
        muted: '#CBD5E1',
        outline: '#64748B',
        outlineVariant: '#334155',
        primary: '#60A5FA',
        primaryContainer: '#2563EB',
        secondary: '#C084FC',
        secondaryContainer: '#6D28D9',
        tertiary: '#2DD4BF',
        tertiaryContainer: '#0F766E',
        gold: '#FBBF24',
        success: '#10B981',
        error: '#FFB4AB',
      },
      fontFamily: {
        display: ['"Red Hat Text"', 'system-ui', 'sans-serif'],
        body: ['"Instrument Sans"', 'system-ui', '-apple-system', 'sans-serif'],
        mono: ['"Source Code Pro"', 'ui-monospace', 'monospace'],
      },
      borderRadius: { lasakSm: '4px', lasak: '12px', lasakLg: '16px', lasakXl: '24px' },
      boxShadow: {
        glow: '0 0 0 1px rgba(96,165,250,.55), 0 0 24px rgba(37,99,235,.45)',
        goldGlow: '0 0 0 1px rgba(251,191,36,.55), 0 0 24px rgba(251,191,36,.35)',
        glass: '0 8px 32px rgba(0,0,0,.35)',
      },
      transitionDuration: { state: '150ms', enter: '240ms', exit: '160ms' },
      transitionTimingFunction: { enter: 'cubic-bezier(0.2,0,0,1)' },
      keyframes: {
        lasakEnter: { from: { opacity: '0', transform: 'translateY(8px)' }, to: { opacity: '1', transform: 'none' } },
        lasakPulse: { '0%,100%': { boxShadow: '0 0 0 1px rgba(96,165,250,.55),0 0 18px rgba(37,99,235,.35)' }, '50%': { boxShadow: '0 0 0 2px rgba(96,165,250,.8),0 0 32px rgba(37,99,235,.6)' } },
      },
      animation: { lasakEnter: 'lasakEnter 240ms cubic-bezier(0.2,0,0,1) both', lasakPulse: 'lasakPulse 2.4s ease-in-out infinite' },
      maxWidth: { shell: '1440px' },
    },
  },
  plugins: [],
};
