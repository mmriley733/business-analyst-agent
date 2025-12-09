import { test, expect } from '@playwright/test';

test.describe('Authentication Flow', () => {
  test.beforeEach(async ({ page }) => {
    // Clear localStorage before each test
    await page.goto('/');
    await page.evaluate(() => localStorage.clear());
  });

  test('redirects to login page when not authenticated', async ({ page }) => {
    await page.goto('/');

    // Should redirect to login
    await expect(page).toHaveURL(/\/login/);
    await expect(page.getByRole('heading', { name: /sign in/i })).toBeVisible();
  });

  test('displays login form with API key input', async ({ page }) => {
    await page.goto('/login');

    await expect(page.getByLabel(/api key/i)).toBeVisible();
    await expect(page.getByRole('button', { name: /sign in/i })).toBeVisible();
  });

  test('shows error for invalid API key', async ({ page }) => {
    await page.goto('/login');

    // Enter invalid key
    await page.getByLabel(/api key/i).fill('invalid-key');
    await page.getByRole('button', { name: /sign in/i }).click();

    // Should show error message
    await expect(page.getByText(/invalid|unauthorized|error/i)).toBeVisible();
  });

  test('successful login redirects to dashboard', async ({ page }) => {
    await page.goto('/login');

    // Mock successful API response
    await page.route('**/api/auth/validate', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({ valid: true, role: 'admin' }),
      });
    });

    // Enter valid key
    await page.getByLabel(/api key/i).fill('valid-api-key');
    await page.getByRole('button', { name: /sign in/i }).click();

    // Should redirect to dashboard
    await expect(page).toHaveURL('/');
    await expect(page.getByText(/dashboard/i)).toBeVisible();
  });

  test('persists authentication across page reloads', async ({ page }) => {
    // Set up authenticated state
    await page.goto('/login');

    await page.route('**/api/**', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({ valid: true }),
      });
    });

    await page.evaluate(() => {
      localStorage.setItem('apiKey', 'test-api-key');
    });

    await page.goto('/');

    // Should stay on dashboard, not redirect to login
    await expect(page.getByText(/dashboard|agents|workflows/i)).toBeVisible();
  });

  test('logout clears authentication and redirects to login', async ({ page }) => {
    // Set up authenticated state
    await page.evaluate(() => {
      localStorage.setItem('apiKey', 'test-api-key');
    });

    await page.route('**/api/**', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify([]),
      });
    });

    await page.goto('/');

    // Click user menu and sign out
    await page.getByRole('button', { name: /open user menu/i }).click();
    await page.getByRole('button', { name: /sign out/i }).click();

    // Should redirect to login
    await expect(page).toHaveURL(/\/login/);

    // API key should be cleared
    const apiKey = await page.evaluate(() => localStorage.getItem('apiKey'));
    expect(apiKey).toBeNull();
  });
});
