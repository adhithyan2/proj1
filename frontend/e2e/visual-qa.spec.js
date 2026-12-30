import { test, expect } from './fixtures.js';
import { mkdirSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { expectNoHorizontalOverflow, loginAsAdmin, loginAsStudent } from './helpers.js';

// Visual QA screenshots at 1280px + 390px (project viewport) into
// ~/workspace/lasak-edu/visual-qa/ (override with VISUAL_QA_DIR).
const here = dirname(fileURLToPath(import.meta.url));
const OUT_DIR = process.env.VISUAL_QA_DIR || resolve(here, '../../../../visual-qa');

async function shoot(page, name, testInfo, { fullPage = true } = {}) {
  mkdirSync(OUT_DIR, { recursive: true });
  const suffix = testInfo.project.name === 'mobile-390' ? '390' : '1280';
  await page.screenshot({ path: resolve(OUT_DIR, `${name}-${suffix}.png`), fullPage });
  await expectNoHorizontalOverflow(page);
}

test('visual QA: student pages', async ({ page }, testInfo) => {
  await loginAsStudent(page);
  await expect(page.getByRole('heading', { level: 1 })).toContainText(/Welcome back/);
  await shoot(page, 'dashboard', testInfo);

  await page.goto('/map');
  await expect(page.getByRole('heading', { name: 'World Map' })).toBeVisible();
  await shoot(page, 'map', testInfo);

  await page.goto('/profile');
  await expect(page.getByRole('heading', { level: 1 })).toBeVisible();
  await shoot(page, 'profile', testInfo);

  await page.goto('/simulations');
  await expect(page.getByRole('heading', { name: 'Simulations' })).toBeVisible();
  await shoot(page, 'simulations', testInfo);
});

test('visual QA: admin content + staff', async ({ page }, testInfo) => {
  await loginAsAdmin(page);
  await page.goto('/lasak-admin');
  await expect(page.getByRole('heading', { name: 'LASAK Admin' })).toBeVisible();
  await page.getByRole('tab', { name: /Content/ }).click();
  await expect(page.getByRole('heading', { name: 'Content completeness' })).toBeVisible();
  await expect(page.getByRole('table')).toBeVisible();
  // Viewport only: the full Content tab (queue + 50 lessons + 50 questions)
  // is tens of thousands of px tall as a full-page capture.
  await shoot(page, 'admin-content', testInfo, { fullPage: false });

  await page.goto('/staff');
  await expect(
    page.getByRole('heading', { name: /Staff Dashboard|Staff access only/ }),
  ).toBeVisible();
  await shoot(page, 'staff', testInfo);
});
