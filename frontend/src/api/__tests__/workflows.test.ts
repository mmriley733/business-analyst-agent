import { workflowsApi, executionsApi } from '../workflows';
import { apiClient } from '../client';

jest.mock('../client', () => ({
  apiClient: {
    get: jest.fn(),
    post: jest.fn(),
    put: jest.fn(),
    delete: jest.fn(),
  },
}));

const mockWorkflow = {
  id: 'workflow-1',
  name: 'Code Review Workflow',
  description: 'Automated code review process',
  steps: [
    { name: 'review', agent: 'dev-agent', task: 'Review code' },
    { name: 'test', agent: 'qa-agent', task: 'Run tests' },
  ],
  status: 'active',
  createdAt: '2024-01-01',
  updatedAt: '2024-01-01',
};

const mockExecution = {
  executionId: 'exec-1',
  workflowId: 'workflow-1',
  workflowName: 'Code Review Workflow',
  status: 'running',
  currentStep: 1,
  totalSteps: 2,
  startedAt: '2024-01-01T10:00:00Z',
  steps: [],
};

describe('workflowsApi', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  describe('list', () => {
    it('fetches all workflows', async () => {
      (apiClient.get as jest.Mock).mockResolvedValueOnce([mockWorkflow]);

      const result = await workflowsApi.list();

      expect(apiClient.get).toHaveBeenCalledWith('/workflows');
      expect(result).toEqual([mockWorkflow]);
    });
  });

  describe('get', () => {
    it('fetches workflow by name', async () => {
      (apiClient.get as jest.Mock).mockResolvedValueOnce(mockWorkflow);

      const result = await workflowsApi.get('Code Review Workflow');

      expect(apiClient.get).toHaveBeenCalledWith('/workflows/Code Review Workflow');
      expect(result).toEqual(mockWorkflow);
    });
  });

  describe('create', () => {
    it('creates a new workflow', async () => {
      const newWorkflow = {
        name: 'New Workflow',
        description: 'A new workflow',
        steps: [{ name: 'step1', agent: 'agent-1', task: 'Do something' }],
      };
      (apiClient.post as jest.Mock).mockResolvedValueOnce({ ...mockWorkflow, ...newWorkflow });

      const result = await workflowsApi.create(newWorkflow);

      expect(apiClient.post).toHaveBeenCalledWith('/workflows', newWorkflow);
      expect(result.name).toBe('New Workflow');
    });
  });

  describe('delete', () => {
    it('deletes a workflow', async () => {
      (apiClient.delete as jest.Mock).mockResolvedValueOnce(undefined);

      await workflowsApi.delete('Code Review Workflow');

      expect(apiClient.delete).toHaveBeenCalledWith('/workflows/Code Review Workflow');
    });
  });

  describe('start', () => {
    it('starts a workflow execution', async () => {
      (apiClient.post as jest.Mock).mockResolvedValueOnce({ executionId: 'exec-123' });

      const result = await workflowsApi.start('Code Review Workflow');

      expect(apiClient.post).toHaveBeenCalledWith('/workflows/Code Review Workflow/start', {
        context: undefined,
      });
      expect(result.executionId).toBe('exec-123');
    });

    it('starts workflow with context', async () => {
      const context = { prId: '123', branch: 'feature' };
      (apiClient.post as jest.Mock).mockResolvedValueOnce({ executionId: 'exec-123' });

      await workflowsApi.start('Code Review Workflow', context);

      expect(apiClient.post).toHaveBeenCalledWith('/workflows/Code Review Workflow/start', {
        context,
      });
    });
  });

  describe('getGraph', () => {
    it('fetches workflow graph data', async () => {
      const mockGraph = {
        nodes: [{ id: 'n1', label: 'Step 1', agent: 'agent-1' }],
        edges: [{ from: 'n1', to: 'n2' }],
      };
      (apiClient.get as jest.Mock).mockResolvedValueOnce(mockGraph);

      const result = await workflowsApi.getGraph('Code Review Workflow');

      expect(apiClient.get).toHaveBeenCalledWith('/workflows/Code Review Workflow/graph');
      expect(result).toEqual(mockGraph);
    });
  });
});

describe('executionsApi', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  describe('list', () => {
    it('fetches all executions', async () => {
      (apiClient.get as jest.Mock).mockResolvedValueOnce([mockExecution]);

      const result = await executionsApi.list();

      expect(apiClient.get).toHaveBeenCalledWith('/executions');
      expect(result).toEqual([mockExecution]);
    });
  });

  describe('get', () => {
    it('fetches execution by ID', async () => {
      (apiClient.get as jest.Mock).mockResolvedValueOnce(mockExecution);

      const result = await executionsApi.get('exec-1');

      expect(apiClient.get).toHaveBeenCalledWith('/executions/exec-1');
      expect(result).toEqual(mockExecution);
    });
  });

  describe('getProgress', () => {
    it('fetches execution progress', async () => {
      const mockProgress = {
        executionId: 'exec-1',
        percentage: 50,
        currentStep: 'review',
        status: 'running',
      };
      (apiClient.get as jest.Mock).mockResolvedValueOnce(mockProgress);

      const result = await executionsApi.getProgress('exec-1');

      expect(apiClient.get).toHaveBeenCalledWith('/executions/exec-1/progress');
      expect(result).toEqual(mockProgress);
    });
  });

  describe('getResults', () => {
    it('fetches execution results', async () => {
      const mockResults = { output: 'Success', metrics: { duration: 1000 } };
      (apiClient.get as jest.Mock).mockResolvedValueOnce(mockResults);

      const result = await executionsApi.getResults('exec-1');

      expect(apiClient.get).toHaveBeenCalledWith('/executions/exec-1/results');
      expect(result).toEqual(mockResults);
    });
  });

  describe('cancel', () => {
    it('cancels an execution', async () => {
      (apiClient.post as jest.Mock).mockResolvedValueOnce(undefined);

      await executionsApi.cancel('exec-1');

      expect(apiClient.post).toHaveBeenCalledWith('/executions/exec-1/cancel');
    });
  });

  describe('listByWorkflow', () => {
    it('fetches executions for a specific workflow', async () => {
      (apiClient.get as jest.Mock).mockResolvedValueOnce([mockExecution]);

      const result = await executionsApi.listByWorkflow('Code Review Workflow');

      expect(apiClient.get).toHaveBeenCalledWith('/executions', {
        workflow: 'Code Review Workflow',
      });
      expect(result).toEqual([mockExecution]);
    });
  });
});
