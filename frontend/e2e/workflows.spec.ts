import { test, expect } from '@playwright/test';

test.describe('Workflow Management', () => {
  test.beforeEach(async ({ page }) => {
    // Set up authenticated state
    await page.evaluate(() => {
      localStorage.setItem('apiKey', 'test-api-key');
    });

    // Mock API responses
    await page.route('**/api/workflows', async (route) => {
      if (route.request().method() === 'GET') {
        await route.fulfill({
          status: 200,
          contentType: 'application/json',
          body: JSON.stringify([
            {
              id: 'workflow-1',
              name: 'Code Review',
              description: 'Automated code review workflow',
              status: 'active',
              steps: [
                { name: 'review', agent: 'dev-agent' },
                { name: 'test', agent: 'qa-agent' },
              ],
              createdAt: '2024-01-01T00:00:00Z',
              updatedAt: '2024-01-01T00:00:00Z',
            },
            {
              id: 'workflow-2',
              name: 'Deployment',
              description: 'Deploy to production',
              status: 'draft',
              steps: [],
              createdAt: '2024-01-02T00:00:00Z',
              updatedAt: '2024-01-02T00:00:00Z',
            },
          ]),
        });
      } else if (route.request().method() === 'POST') {
        const body = route.request().postDataJSON();
        await route.fulfill({
          status: 201,
          contentType: 'application/json',
          body: JSON.stringify({
            id: 'workflow-new',
            ...body,
            createdAt: new Date().toISOString(),
            updatedAt: new Date().toISOString(),
          }),
        });
      }
    });

    await page.route('**/api/agents', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify([
          { id: 'dev-agent', name: 'Dev', role: 'Developer', status: 'available', capabilities: ['coding'] },
          { id: 'qa-agent', name: 'Quinn', role: 'QA', status: 'available', capabilities: ['testing'] },
        ]),
      });
    });
  });

  test('displays workflow list', async ({ page }) => {
    await page.goto('/workflows');

    await expect(page.getByText('Code Review')).toBeVisible();
    await expect(page.getByText('Deployment')).toBeVisible();
    await expect(page.getByText('Automated code review workflow')).toBeVisible();
  });

  test('filters workflows by status', async ({ page }) => {
    await page.goto('/workflows');

    // Click on active filter
    await page.getByRole('button', { name: /active/i }).click();

    await expect(page.getByText('Code Review')).toBeVisible();
    await expect(page.getByText('Deployment')).not.toBeVisible();
  });

  test('navigates to workflow builder', async ({ page }) => {
    await page.goto('/workflows');

    await page.getByRole('button', { name: /create|new/i }).click();

    await expect(page).toHaveURL(/\/workflows\/new|\/workflow-builder/);
  });

  test('workflow builder shows canvas and step editor', async ({ page }) => {
    await page.goto('/workflows/new');

    // Canvas should be visible
    await expect(page.getByText(/drag to move|shift.*connect/i)).toBeVisible();

    // Should have Start and End nodes by default
    await expect(page.getByText('Start')).toBeVisible();
    await expect(page.getByText('End')).toBeVisible();
  });

  test('can add a step to workflow', async ({ page }) => {
    await page.goto('/workflows/new');

    // Click add step button
    await page.getByRole('button', { name: /add step/i }).click();

    // New step should appear
    await expect(page.getByText(/new step|step 1/i)).toBeVisible();
  });

  test('can configure workflow step', async ({ page }) => {
    await page.goto('/workflows/new');

    // Add a step
    await page.getByRole('button', { name: /add step/i }).click();

    // Click on the step to select it
    await page.getByText(/new step|step 1/i).click();

    // Step editor should appear
    await expect(page.getByLabel(/step name/i)).toBeVisible();
    await expect(page.getByLabel(/assigned agent/i)).toBeVisible();
  });

  test('can save workflow', async ({ page }) => {
    await page.goto('/workflows/new');

    // Fill workflow name
    await page.getByLabel(/workflow name/i).fill('My New Workflow');

    // Save workflow
    await page.getByRole('button', { name: /save/i }).click();

    // Should show success or redirect
    await expect(page.getByText(/saved|success/i).or(page.locator('text=/workflows/'))).toBeVisible();
  });

  test('can start workflow execution', async ({ page }) => {
    await page.route('**/api/workflows/*/start', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({ executionId: 'exec-123' }),
      });
    });

    await page.goto('/workflows');

    // Click on workflow
    await page.getByText('Code Review').click();

    // Click start/run button
    await page.getByRole('button', { name: /start|run|execute/i }).click();

    // Should show execution started or redirect to execution page
    await expect(
      page.getByText(/started|running|execution/i).or(page.locator('[href*="execution"]'))
    ).toBeVisible();
  });

  test('can delete workflow', async ({ page }) => {
    await page.route('**/api/workflows/*', async (route) => {
      if (route.request().method() === 'DELETE') {
        await route.fulfill({ status: 204 });
      }
    });

    await page.goto('/workflows');

    // Click delete on Deployment workflow
    await page.getByText('Deployment').hover();
    await page.getByRole('button', { name: /delete/i }).first().click();

    // Confirm deletion
    await page.getByRole('button', { name: /confirm|delete|yes/i }).click();

    // Workflow should be removed
    await expect(page.getByText('Deployment')).not.toBeVisible();
  });
});
