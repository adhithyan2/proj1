import { test, expect } from './fixtures.js';
import {
  expectNoHorizontalOverflow, loginAsAdmin, loginAsStudent,
} from './helpers.js';

// Increment 7 frontend polish: shell search, bookmarks, dashboard widgets,
// two-row nav, and admin Content sub-tabs. Runs at both project viewports
// (1280 + 390). Bookmark toggling restores its starting state so the spec
// is re-runnable against the seeded backend; in demo fallback the toggle
// must explain instead of faking a save.

test('student: shell search finds course content', async ({ page }) => {
  await loginAsStudent(page);
  await expectNoHorizontalOverflow(page);

  // Primary nav is one scrollable row: links exist without page overflow.
  const nav = page.getByRole('navigation', { name: 'Primary' });
  await expect(nav.getByRole('link', { name: /Dashboard/ })).toBeVisible();
  await expect(nav.getByRole('link', { name: /Search/ })).toBeVisible();

  await page.getByLabel('Search the course').fill('Google Ads');
  await page.getByLabel('Search the course').press('Enter');
  await expect(page).toHaveURL(/\/search\?q=Google(%20|\+)Ads/);
  await expect(page.getByRole('heading', { name: 'Search the Course' })).toBeVisible();
  await expect(page.getByRole('heading', { name: /results? for/ })).toBeVisible();
  await expectNoHorizontalOverflow(page);

  // A result links into the lesson shell.
  const resultLink = page.locator('a[href^="/learn/"]').first();
  await expect(resultLink).toBeVisible();
  await resultLink.click();
  await expect(page).toHaveURL(/\/learn\//);
  await expect(page.getByRole('heading', { level: 1 })).toBeVisible();
  await expectNoHorizontalOverflow(page);
});

test('student: search with no matches shows an empty state', async ({ page }) => {
  await loginAsStudent(page);
  await page.goto('/search?q=zzzz-no-such-topic');
  await expect(page.getByText('No matches found')).toBeVisible();
  await expect(page.getByRole('link', { name: /Open World Map/ })).toBeVisible();
});

test('student: bookmark toggle on the map and dashboard widgets', async ({ page }) => {
  await loginAsStudent(page);

  // Dashboard polish widgets render (live or labelled demo).
  await expect(page.getByRole('heading', { name: /Recommended Practice/ })).toBeVisible();
  await expect(page.getByRole('heading', { name: /Streak Calendar/ })).toBeVisible();
  await expect(page.getByRole('heading', { name: /Bookmarks/ })).toBeVisible();
  await expect(page.getByRole('heading', { name: /Achievement History/ })).toBeVisible();
  await expectNoHorizontalOverflow(page);

  await page.goto('/map');
  await expect(page.getByRole('heading', { name: 'World Map' })).toBeVisible();
  await page.getByRole('button', { name: /Module 01:.*(Current module|Completed)/ }).click();

  const toggle = page.getByRole('button', { name: /bookmark/i }).first();
  await expect(toggle).toBeVisible();
  const wasPressed = (await toggle.getAttribute('aria-pressed')) === 'true';
  await toggle.click();

  // Live: state flips (then flip back to restore). Demo: an honest notice
  // appears and the pressed state must NOT change (no fake save).
  const demoNotice = page.getByText(/Demo preview — bookmarks are not saved/);
  await expect(async () => {
    const pressed = (await toggle.getAttribute('aria-pressed')) === 'true';
    expect(pressed !== wasPressed || await demoNotice.isVisible()).toBe(true);
  }).toPass();
  const nowPressed = (await toggle.getAttribute('aria-pressed')) === 'true';
  if (nowPressed !== wasPressed) {
    await toggle.click();
    await expect(toggle).toHaveAttribute('aria-pressed', String(wasPressed));
  }
  await expectNoHorizontalOverflow(page);

  await page.goto('/profile');
  await expect(page.getByRole('heading', { name: /Bookmarks/ })).toBeVisible();
  await expectNoHorizontalOverflow(page);
});

test('admin: content sub-tabs keep the tab short', async ({ page }) => {
  await loginAsAdmin(page);
  await page.goto('/lasak-admin');
  await expect(page.getByRole('heading', { name: 'LASAK Admin' })).toBeVisible();
  await page.getByRole('tab', { name: /Content/ }).click();

  // Overview sub-tab is the landing view (completeness + review queue).
  await expect(page.getByRole('heading', { name: 'Content completeness' })).toBeVisible();
  await expect(page.getByRole('heading', { name: /Review queue/ })).toBeVisible();
  await expect(page.getByLabel('Search queue')).toBeVisible();

  await page.getByRole('tab', { name: /Lessons/ }).click();
  await expect(page.getByRole('heading', { name: /Lessons \(\d+\)/ })).toBeVisible();
  await expect(page.getByLabel('Search lessons')).toBeVisible();
  await expectNoHorizontalOverflow(page);

  await page.getByRole('tab', { name: /Questions/ }).click();
  await expect(page.getByRole('heading', { name: /Questions \(\d+\)/ })).toBeVisible();
  await expect(page.getByLabel('Search questions')).toBeVisible();

  await page.getByRole('tab', { name: /Completeness & review/ }).click();
  await expect(page.getByRole('heading', { name: 'Content completeness' })).toBeVisible();
  await expectNoHorizontalOverflow(page);
});
