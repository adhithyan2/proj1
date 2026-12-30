import { expect } from '@playwright/test';

// Shared E2E helpers. Credentials come from the environment with local-dev
// defaults matching e2e/README.md seeding instructions. Never point these at
// a real deployment.
export const STUDENT = {
  email: process.env.E2E_STUDENT_EMAIL || 'e2e.student@example.com',
  password: process.env.E2E_STUDENT_PASSWORD || 'E2eStudentPass123',
};
export const ADMIN = {
  email: process.env.E2E_ADMIN_EMAIL || 'e2e.admin@example.com',
  password: process.env.E2E_ADMIN_PASSWORD || 'E2eAdminPass12345',
};
export const API_BASE = process.env.E2E_API_URL || 'http://127.0.0.1:5000/api';

export async function loginAsStudent(page) {
  await page.goto('/login');
  await page.getByPlaceholder('Enter your email').fill(STUDENT.email);
  await page.getByPlaceholder('Enter your password').fill(STUDENT.password);
  await page.getByRole('button', { name: 'Sign In' }).click();
  await expect(page).toHaveURL(/\/dashboard/);
}

export async function loginAsAdmin(page) {
  await page.goto('/admin/login');
  await page.getByPlaceholder('Enter admin email').fill(ADMIN.email);
  await page.getByPlaceholder('Enter password').fill(ADMIN.password);
  await page.getByRole('button', { name: 'Sign In' }).click();
  await expect(page).toHaveURL(/\/admin\/dashboard/);
}

// Fail if the page scrolls horizontally (layout overflow) at this viewport.
export async function expectNoHorizontalOverflow(page) {
  const overflow = await page.evaluate(() => {
    const el = document.documentElement;
    return { scrollWidth: el.scrollWidth, clientWidth: el.clientWidth };
  });
  expect(overflow.scrollWidth, `horizontal overflow: ${JSON.stringify(overflow)}`)
    .toBeLessThanOrEqual(overflow.clientWidth + 1);
}
