import { test, expect } from './fixtures.js';
import {
  expectNoHorizontalOverflow, loginAsAdmin, loginAsStudent,
} from './helpers.js';

// Increment 8: trainer verification workspace + lesson VideoPlayer.
// Tolerant by design: the seeded backend may or may not have a trainer
// account / published videos yet, so these specs assert the honest states
// (live data OR clearly labelled simulated demo with disabled mutations;
// a real player OR the "No video yet" empty state) rather than assuming
// specific seeded content. No mutation is performed, so the spec is
// re-runnable against any seed.

test('admin: trainer workspace renders progress, queue and packs', async ({ page }) => {
  await loginAsAdmin(page);
  await page.goto('/trainer');

  await expect(page.getByRole('heading', { name: 'Trainer Verification' })).toBeVisible();
  await expect(page.getByRole('heading', { name: 'Verification Progress' })).toBeVisible();
  await expect(page.getByRole('heading', { name: 'Review Queue' })).toBeVisible();
  await expect(page.getByRole('heading', { name: 'Content Packs' })).toBeVisible();
  await expect(page.getByRole('heading', { name: 'Trainer Assignments' })).toBeVisible();
  await expectNoHorizontalOverflow(page);

  // Filters are present and labelled.
  await expect(page.getByLabel('Module', { exact: true }).first()).toBeVisible();
  await expect(page.getByLabel('Status', { exact: true })).toBeVisible();
  await expect(page.getByLabel('Type', { exact: true })).toBeVisible();
  await expect(page.getByLabel('Assigned to me')).toBeVisible();

  // Either live queue rows, a clear-queue empty state, or the labelled demo
  // preview — in demo, export must be disabled (no fake pack download).
  const demoBadge = page.getByText('Simulated demo data');
  if (await demoBadge.isVisible().catch(() => false)) {
    await expect(page.getByRole('button', { name: /Download JSON/ })).toBeDisabled();
    await expect(page.getByRole('button', { name: /Download CSV/ })).toBeDisabled();
  }

  // Selecting a queue item (when one exists) opens the draft-vs-published
  // detail with verification actions; in demo those actions are disabled.
  const reviewButton = page.getByRole('button', { name: /^Review / }).first();
  if (await reviewButton.isVisible().catch(() => false)) {
    await reviewButton.click();
    await expect(page.getByRole('heading', { name: 'Draft', exact: true })).toBeVisible();
    await expect(page.getByRole('heading', { name: 'Published', exact: true })).toBeVisible();
    await expect(page.getByRole('heading', { name: 'Version history' })).toBeVisible();
    if (await demoBadge.isVisible().catch(() => false)) {
      await expect(page.getByRole('button', { name: /^Verify / })).toBeDisabled();
      await expect(page.getByRole('button', { name: /^Publish / })).toBeDisabled();
    }
    await expectNoHorizontalOverflow(page);
  }
});

test('student: trainer workspace is denied for student role', async ({ page }) => {
  await loginAsStudent(page);
  await page.goto('/trainer');
  await expect(page.getByText(/cannot use trainer verification tools/)).toBeVisible();
  await expectNoHorizontalOverflow(page);
});

test('student: watch step shows a player or the honest no-video state', async ({ page }) => {
  await loginAsStudent(page);
  await page.goto('/search?q=Google%20Ads');
  const resultLink = page.locator('a[href^="/learn/"]').first();
  await expect(resultLink).toBeVisible();
  await resultLink.click();
  await expect(page).toHaveURL(/\/learn\//);

  const watchTab = page.getByRole('tab', { name: /Watch/ }).first();
  await expect(watchTab).toBeVisible();
  await watchTab.click();

  // Published video -> embed/file player; none yet -> labelled empty state
  // with lesson text. Either is correct depending on seed/trainer progress.
  const player = page.locator('iframe[title], video').first();
  const emptyState = page.getByText('No video yet', { exact: true }).first();
  await expect(async () => {
    expect(await player.isVisible().catch(() => false)
      || await emptyState.isVisible().catch(() => false)).toBe(true);
  }).toPass();
  await expectNoHorizontalOverflow(page);
});
