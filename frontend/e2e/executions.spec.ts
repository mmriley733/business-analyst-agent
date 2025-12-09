import { test, expect } from '@playwright/test';

test.describe('Execution Monitoring', () => {
  const mockExecutions = [
    {
      executionId: 'exec-1',
      workflowId: 'workflow-1',
      workflowName: 'Code Review',
      status: 'running',
      currentStep: 1,
      totalSteps: 3,
      startedAt: '2024-01-01T10:00:00Z',
      steps: [
        { name: 'init', status: 'completed', duration: 1000 },
        { name: 'review', status: 'running', duration: null },
        { name: 'finalize', status: 'pending', duration: null },
      ],
    },
    {
      executionId: 'exec-2',
      workflowId: 'workflow-1',
      workflowName: 'Code Review',
      status: 'completed',
      currentStep: 3,
      totalSteps: 3,
      startedAt: '2024-01-01T09:00:00Z',
      completedAt: '2024-01-01T09:30:00Z',
      steps: [
        { name: 'init', status: 'completed', duration: 1000 },
        { name: 'review', status: 'completed', duration: 15000 },
        { name: 'finalize', status: 'completed', duration: 2000 },
      ],
    },
    {
      executionId: 'exec-3',
      workflowId: 'workflow-2',
      workflowName: 'Deployment',
      status: 'failed',
      currentStep: 2,
      totalSteps: 4,
      startedAt: '2024-01-01T08:00:00Z',
      error: 'Deployment failed: timeout exceeded',
      steps: [
        { name: 'build', status: 'completed', duration: 5000 },
        { name: 'deploy', status: 'failed', duration: 30000, error: 'Timeout' },
      ],
    },
  ];

  test.beforeEach(async ({ page }) => {
    await page.evaluate(() => {
      localStorage.setItem('apiKey', 'test-api-key');
    });

    await page.route('**/api/executions', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify(mockExecutions),
      });
    });

    await page.route('**/api/executions/*', async (route) => {
      const id = route.request().url().split('/').pop();
      const execution = mockExecutions.find((e) => e.executionId === id);
      if (execution) {
        await route.fulfill({
          status: 200,
          contentType: 'application/json',
          body: JSON.stringify(execution),
        });
      } else {
        await route.fulfill({ status: 404 });
      }
    });
  });

  test('displays execution list', async ({ page }) => {
    await page.goto('/executions');

    await expect(page.getByText('exec-1').or(page.getByText('Code Review'))).toBeVisible();
    await expect(page.getByText(/running/i)).toBeVisible();
    await expect(page.getByText(/completed/i)).toBeVisible();
    await expect(page.getByText(/failed/i)).toBeVisible();
  });

  test('shows execution status badges', async ({ page }) => {
    await page.goto('/executions');

    // Check for status indicators
    const runningBadge = page.locator('[class*="running"], [class*="yellow"], [class*="warning"]');
    const completedBadge = page.locator('[class*="completed"], [class*="green"], [class*="success"]');
    const failedBadge = page.locator('[class*="failed"], [class*="red"], [class*="danger"]');

    await expect(runningBadge.or(page.getByText(/running/i))).toBeVisible();
    await expect(completedBadge.or(page.getByText(/completed/i))).toBeVisible();
    await expect(failedBadge.or(page.getByText(/failed/i))).toBeVisible();
  });

  test('filters executions by status', async ({ page }) => {
    await page.goto('/executions');

    // Filter by running
    await page.getByRole('button', { name: /running/i }).click();

    await expect(page.getByText('exec-1').or(page.locator('tr').filter({ hasText: 'running' }))).toBeVisible();
  });

  test('shows execution details on click', async ({ page }) => {
    await page.goto('/executions');

    // Click on an execution
    await page.getByText('exec-1').or(page.locator('tr').filter({ hasText: 'running' }).first()).click();

    // Should show execution details
    await expect(page.getByText(/step|progress|timeline/i)).toBeVisible();
  });

  test('displays step-by-step timeline', async ({ page }) => {
    await page.goto('/executions');

    // Click on running execution
    await page.getByText('exec-1').or(page.locator('tr').filter({ hasText: 'running' }).first()).click();

    // Should show steps
    await expect(page.getByText('init').or(page.getByText(/step 1/i))).toBeVisible();
    await expect(page.getByText('review').or(page.getByText(/step 2/i))).toBeVisible();
  });

  test('can cancel running execution', async ({ page }) => {
    await page.route('**/api/executions/*/cancel', async (route) => {
      await route.fulfill({ status: 200 });
    });

    await page.goto('/executions');

    // Click on running execution
    await page.getByText('exec-1').or(page.locator('tr').filter({ hasText: 'running' }).first()).click();

    // Click cancel button
    await page.getByRole('button', { name: /cancel/i }).click();

    // Confirm cancellation
    await page.getByRole('button', { name: /confirm|yes/i }).click();

    // Should show cancelled status or success message
    await expect(page.getByText(/cancelled|canceled|success/i)).toBeVisible();
  });

  test('can retry failed execution', async ({ page }) => {
    await page.route('**/api/executions/*/retry', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({ executionId: 'exec-4' }),
      });
    });

    await page.goto('/executions');

    // Click on failed execution
    await page.getByText('exec-3').or(page.locator('tr').filter({ hasText: 'failed' }).first()).click();

    // Click retry button
    await page.getByRole('button', { name: /retry/i }).click();

    // Should show new execution or success message
    await expect(page.getByText(/retry|started|exec-4/i)).toBeVisible();
  });

  test('shows error details for failed execution', async ({ page }) => {
    await page.goto('/executions');

    // Click on failed execution
    await page.getByText('exec-3').or(page.locator('tr').filter({ hasText: 'failed' }).first()).click();

    // Should show error message
    await expect(page.getByText(/timeout|error|failed/i)).toBeVisible();
  });

  test('auto-refreshes running executions', async ({ page }) => {
    let callCount = 0;
    await page.route('**/api/executions/exec-1', async (route) => {
      callCount++;
      const updatedExecution = {
        ...mockExecutions[0],
        currentStep: callCount > 1 ? 2 : 1,
      };
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify(updatedExecution),
      });
    });

    await page.goto('/executions');
    await page.getByText('exec-1').or(page.locator('tr').filter({ hasText: 'running' }).first()).click();

    // Wait for auto-refresh (assuming 5-second interval)
    await page.waitForTimeout(6000);

    // Should have made multiple calls
    expect(callCount).toBeGreaterThan(1);
  });

  test('displays execution progress indicator', async ({ page }) => {
    await page.goto('/executions');

    // Click on running execution
    await page.getByText('exec-1').or(page.locator('tr').filter({ hasText: 'running' }).first()).click();

    // Should show progress (1/3 = 33%)
    await expect(
      page.getByText(/33%|1.*3|step 1.*3/i).or(page.locator('[role="progressbar"]'))
    ).toBeVisible();
  });
});
