import { test, expect } from './fixtures.js';
import {
  API_BASE, STUDENT, expectNoHorizontalOverflow, loginAsAdmin, loginAsStudent,
} from './helpers.js';

// Critical student/admin flow against a seeded local backend (e2e/README.md).
// Registration uses a unique email per run so the spec is re-runnable.

test('register a new student, then log in to the dashboard', async ({ page, request }) => {
  const colleges = await (await request.get(`${API_BASE}/college/public-colleges`)).json();
  test.skip(!colleges.colleges?.length, 'No college seeded — run seed_lasak.py first');
  const college = colleges.colleges[0];
  const email = `e2e.${Date.now()}@example.com`;

  await page.goto('/register');
  await page.getByPlaceholder('Enter your first name').fill('E2E');
  await page.getByPlaceholder('Enter your last name').fill('Student');
  await page.getByPlaceholder('Enter your email').fill(email);
  await page.locator('select[name="college_id"]').selectOption(String(college.id));
  const department = page.locator('select[name="department"]');
  const options = await department.locator('option').all();
  test.skip(options.length < 2, 'Seeded college has no departments');
  await department.selectOption({ index: 1 });
  await page.getByPlaceholder('Min 8 characters').fill(STUDENT.password);
  await page.getByPlaceholder('Confirm your password').fill(STUDENT.password);
  await page.getByRole('button', { name: /register|sign up|create/i }).click();
  await expect(page).toHaveURL(/\/login/, { timeout: 15_000 });

  await page.getByPlaceholder('Enter your email').fill(email);
  await page.getByPlaceholder('Enter your password').fill(STUDENT.password);
  await page.getByRole('button', { name: 'Sign In' }).click();
  await expect(page).toHaveURL(/\/dashboard/);
  await expect(page.getByRole('heading', { level: 1 })).toContainText(/Welcome back/);
});

test('student: dashboard, map, topic, practice, simulations, assignments', async ({ page }) => {
  await loginAsStudent(page);
  await expect(page.getByRole('heading', { level: 1 })).toContainText(/Welcome back/);
  await expectNoHorizontalOverflow(page);

  await page.goto('/map');
  await expect(page.getByRole('heading', { name: 'World Map' })).toBeVisible();
  await expectNoHorizontalOverflow(page);

  // Select the current module, then its preview link leads to the topic shell.
  await page.getByRole('button', { name: /Module 01:.*Current module/ }).click();
  const moduleLink = page.locator('a[href^="/learn/"]').first();
  await expect(moduleLink).toBeVisible();
  await moduleLink.click();
  await expect(page).toHaveURL(/\/learn\//);
  await expect(page.getByRole('heading', { level: 1 })).toBeVisible();

  // Practice activity if the topic exposes one; otherwise the topic shell
  // itself is the assertion (locked/first topics may have none yet).
  const practiceLink = page.locator('a[href^="/practice/"]').first();
  if (await practiceLink.count()) {
    await practiceLink.click();
    await expect(page).toHaveURL(/\/practice\//);
    await expect(page.getByRole('heading', { level: 1 })).toBeVisible();
  }

  await page.goto('/simulations');
  await expect(page.getByRole('heading', { name: 'Simulations' })).toBeVisible();
  await expectNoHorizontalOverflow(page);

  await page.goto('/assignments');
  await expect(page.getByRole('heading', { name: 'Assignments' })).toBeVisible();

  await page.goto('/profile');
  await expect(page.getByRole('heading', { level: 1 })).toBeVisible();
  await expectNoHorizontalOverflow(page);
});

test('protected routes redirect to login when signed out', async ({ page }) => {
  await page.goto('/dashboard');
  await expect(page).toHaveURL(/\/login/);
  await page.goto('/lasak-admin');
  await expect(page).toHaveURL(/\/login/);
});

test('admin: login, LASAK admin content verification tab', async ({ page }) => {
  await loginAsAdmin(page);
  await page.goto('/lasak-admin');
  await expect(page.getByRole('heading', { name: 'LASAK Admin' })).toBeVisible();
  await page.getByRole('tab', { name: /Content/ }).click();
  await expect(page.getByRole('heading', { name: 'Content completeness' })).toBeVisible();
  await expect(page.getByRole('heading', { name: /Review queue/ })).toBeVisible();
  await expectNoHorizontalOverflow(page);
});

test('staff page renders for admin (staff dashboard or access state)', async ({ page }) => {
  await loginAsAdmin(page);
  await page.goto('/staff');
  await expect(
    page.getByRole('heading', { name: /Staff Dashboard|Staff access only/ }),
  ).toBeVisible();
});

test('admin: verify a draft item from the review queue (live mutation)', async ({ page }) => {
  await loginAsAdmin(page);
  await page.goto('/lasak-admin');
  await page.getByRole('tab', { name: /Content/ }).click();
  await expect(page.getByRole('heading', { name: /Review queue/ })).toBeVisible();
  const verifyButton = page.getByRole('button', { name: /^Verify (lesson|question|activity|assignment) / }).first();
  await expect(verifyButton).toBeVisible();
  await verifyButton.click();
  await expect(page.getByText(/verified\./)).toBeVisible();
});
