import { test, expect } from '@playwright/test';

test.describe('Navigation', () => {
  test.beforeEach(async ({ page }) => {
    await page.evaluate(() => {
      localStorage.setItem('apiKey', 'test-api-key');
    });

    // Mock all API endpoints
    await page.route('**/api/**', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify([]),
      });
    });
  });

  test('sidebar contains all navigation links', async ({ page }) => {
    await page.goto('/');

    await expect(page.getByRole('link', { name: /dashboard/i })).toBeVisible();
    await expect(page.getByRole('link', { name: /agents/i })).toBeVisible();
    await expect(page.getByRole('link', { name: /workflows/i })).toBeVisible();
    await expect(page.getByRole('link', { name: /executions/i })).toBeVisible();
    await expect(page.getByRole('link', { name: /tasks/i })).toBeVisible();
    await expect(page.getByRole('link', { name: /metrics/i })).toBeVisible();
    await expect(page.getByRole('link', { name: /settings/i })).toBeVisible();
  });

  test('navigates to Dashboard', async ({ page }) => {
    await page.goto('/agents');
    await page.getByRole('link', { name: /dashboard/i }).click();

    await expect(page).toHaveURL('/');
  });

  test('navigates to Agents page', async ({ page }) => {
    await page.goto('/');
    await page.getByRole('link', { name: /agents/i }).click();

    await expect(page).toHaveURL('/agents');
    await expect(page.getByRole('heading', { name: /agents/i })).toBeVisible();
  });

  test('navigates to Workflows page', async ({ page }) => {
    await page.goto('/');
    await page.getByRole('link', { name: /workflows/i }).click();

    await expect(page).toHaveURL('/workflows');
    await expect(page.getByRole('heading', { name: /workflows/i })).toBeVisible();
  });

  test('navigates to Executions page', async ({ page }) => {
    await page.goto('/');
    await page.getByRole('link', { name: /executions/i }).click();

    await expect(page).toHaveURL('/executions');
    await expect(page.getByRole('heading', { name: /executions/i })).toBeVisible();
  });

  test('navigates to Tasks page', async ({ page }) => {
    await page.goto('/');
    await page.getByRole('link', { name: /tasks/i }).click();

    await expect(page).toHaveURL('/tasks');
    await expect(page.getByRole('heading', { name: /tasks/i })).toBeVisible();
  });

  test('navigates to Metrics page', async ({ page }) => {
    await page.goto('/');
    await page.getByRole('link', { name: /metrics/i }).click();

    await expect(page).toHaveURL('/metrics');
    await expect(page.getByRole('heading', { name: /metrics/i })).toBeVisible();
  });

  test('navigates to Settings page', async ({ page }) => {
    await page.goto('/');
    await page.getByRole('link', { name: /settings/i }).click();

    await expect(page).toHaveURL('/settings');
    await expect(page.getByRole('heading', { name: /settings/i })).toBeVisible();
  });

  test('highlights active navigation item', async ({ page }) => {
    await page.goto('/agents');

    const agentsLink = page.getByRole('link', { name: /agents/i });
    await expect(agentsLink).toHaveClass(/active|bg-gray-900|text-white/);
  });

  test('displays Agent Suite logo', async ({ page }) => {
    await page.goto('/');

    await expect(page.getByText('Agent Suite')).toBeVisible();
  });

  test('displays version info in sidebar', async ({ page }) => {
    await page.goto('/');

    await expect(page.getByText(/v1\.0\.0|version/i)).toBeVisible();
  });

  test('search input is accessible from all pages', async ({ page }) => {
    const pages = ['/', '/agents', '/workflows', '/executions'];

    for (const path of pages) {
      await page.goto(path);
      await expect(page.getByPlaceholder(/search/i)).toBeVisible();
    }
  });

  test('handles 404 for unknown routes', async ({ page }) => {
    await page.goto('/unknown-page');

    await expect(page.getByText(/not found|404|doesn't exist/i)).toBeVisible();
  });

  test('breadcrumb navigation works', async ({ page }) => {
    await page.goto('/workflows');

    // Navigate to workflow detail (if breadcrumbs exist)
    const breadcrumb = page.locator('nav[aria-label="Breadcrumb"]');
    if (await breadcrumb.isVisible()) {
      await expect(breadcrumb).toContainText(/workflows/i);
    }
  });
});

test.describe('Responsive Navigation', () => {
  test.beforeEach(async ({ page }) => {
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
  });

  test('sidebar is hidden on mobile', async ({ page }) => {
    await page.setViewportSize({ width: 375, height: 667 });
    await page.goto('/');

    const sidebar = page.locator('.md\\:flex.md\\:w-64');
    await expect(sidebar).toHaveClass(/hidden/);
  });

  test('mobile menu button is visible on small screens', async ({ page }) => {
    await page.setViewportSize({ width: 375, height: 667 });
    await page.goto('/');

    const mobileMenuButton = page.locator('.md\\:hidden button');
    await expect(mobileMenuButton).toBeVisible();
  });

  test('sidebar is visible on desktop', async ({ page }) => {
    await page.setViewportSize({ width: 1280, height: 800 });
    await page.goto('/');

    await expect(page.getByRole('link', { name: /dashboard/i })).toBeVisible();
  });
});
