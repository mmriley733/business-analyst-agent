import React, { ReactElement } from 'react';
import { render, RenderOptions } from '@testing-library/react';
import { BrowserRouter } from 'react-router-dom';
import { AuthProvider } from '../hooks';

// Wrapper component for testing
const AllProviders: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  return (
    <BrowserRouter>
      <AuthProvider>{children}</AuthProvider>
    </BrowserRouter>
  );
};

// Custom render function
const customRender = (ui: ReactElement, options?: Omit<RenderOptions, 'wrapper'>) =>
  render(ui, { wrapper: AllProviders, ...options });

// Re-export everything from testing-library
export * from '@testing-library/react';
export { customRender as render };

// Mock API responses
export const mockApiResponse = <T,>(data: T) => {
  return Promise.resolve({
    ok: true,
    json: () => Promise.resolve(data),
  } as Response);
};

export const mockApiError = (status: number, message: string) => {
  return Promise.resolve({
    ok: false,
    status,
    statusText: message,
    json: () => Promise.resolve({ detail: message }),
  } as Response);
};

// Sample test data
export const mockAgent = {
  id: 'agent-1',
  name: 'Test Agent',
  role: 'Code Reviewer',
  capabilities: ['code-review', 'testing'],
  model: 'gpt-4',
  status: 'available' as const,
  currentTasks: 0,
  maxConcurrentTasks: 5,
  createdAt: '2024-01-01T00:00:00Z',
  updatedAt: '2024-01-01T00:00:00Z',
};

export const mockTask = {
  taskId: 'task-1',
  name: 'Test Task',
  description: 'A test task',
  requiredCapabilities: ['code-review'],
  priority: 'medium' as const,
  status: 'pending' as const,
  input: {},
  createdAt: '2024-01-01T00:00:00Z',
  updatedAt: '2024-01-01T00:00:00Z',
};

export const mockWorkflow = {
  id: 'workflow-1',
  name: 'Test Workflow',
  description: 'A test workflow',
  steps: [],
  status: 'draft' as const,
  createdAt: '2024-01-01T00:00:00Z',
  updatedAt: '2024-01-01T00:00:00Z',
};

export const mockExecution = {
  executionId: 'exec-1',
  workflowId: 'workflow-1',
  workflowName: 'Test Workflow',
  status: 'running' as const,
  currentStep: 1,
  totalSteps: 3,
  startedAt: '2024-01-01T00:00:00Z',
  steps: [],
};
