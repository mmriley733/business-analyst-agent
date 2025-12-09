import { agentsApi } from '../agents';
import { apiClient } from '../client';

// Mock the apiClient
jest.mock('../client', () => ({
  apiClient: {
    get: jest.fn(),
    post: jest.fn(),
    put: jest.fn(),
    delete: jest.fn(),
  },
}));

const mockAgent = {
  id: 'agent-1',
  name: 'Dev',
  role: 'Developer',
  capabilities: ['coding', 'testing'],
  model: 'gpt-4',
  status: 'available',
  currentTasks: 0,
  maxConcurrentTasks: 5,
  createdAt: '2024-01-01',
  updatedAt: '2024-01-01',
};

const mockAgents = [
  mockAgent,
  {
    id: 'agent-2',
    name: 'Quinn',
    role: 'QA Engineer',
    capabilities: ['testing', 'qa'],
    model: 'gpt-4',
    status: 'available',
    currentTasks: 1,
    maxConcurrentTasks: 3,
    createdAt: '2024-01-01',
    updatedAt: '2024-01-01',
  },
];

describe('agentsApi', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  describe('list', () => {
    it('fetches all agents', async () => {
      (apiClient.get as jest.Mock).mockResolvedValueOnce(mockAgents);

      const result = await agentsApi.list();

      expect(apiClient.get).toHaveBeenCalledWith('/agents');
      expect(result).toEqual(mockAgents);
    });

    it('returns empty array when no agents', async () => {
      (apiClient.get as jest.Mock).mockResolvedValueOnce([]);

      const result = await agentsApi.list();

      expect(result).toEqual([]);
    });
  });

  describe('get', () => {
    it('fetches agent by ID', async () => {
      (apiClient.get as jest.Mock).mockResolvedValueOnce(mockAgent);

      const result = await agentsApi.get('agent-1');

      expect(apiClient.get).toHaveBeenCalledWith('/agents/agent-1');
      expect(result).toEqual(mockAgent);
    });
  });

  describe('getCapabilities', () => {
    it('fetches agent capabilities', async () => {
      const capabilities = ['coding', 'testing'];
      (apiClient.get as jest.Mock).mockResolvedValueOnce(capabilities);

      const result = await agentsApi.getCapabilities('agent-1');

      expect(apiClient.get).toHaveBeenCalledWith('/agents/agent-1/capabilities');
      expect(result).toEqual(capabilities);
    });
  });

  describe('listByCapability', () => {
    it('fetches agents with specific capability', async () => {
      (apiClient.get as jest.Mock).mockResolvedValueOnce([mockAgent]);

      const result = await agentsApi.listByCapability('coding');

      expect(apiClient.get).toHaveBeenCalledWith('/agents', { capability: 'coding' });
      expect(result).toEqual([mockAgent]);
    });
  });

  describe('getAllCapabilities', () => {
    it('aggregates all unique capabilities from agents', async () => {
      (apiClient.get as jest.Mock).mockResolvedValueOnce(mockAgents);

      const result = await agentsApi.getAllCapabilities();

      expect(apiClient.get).toHaveBeenCalledWith('/agents');
      expect(result).toEqual(['coding', 'qa', 'testing']);
    });

    it('returns sorted capabilities', async () => {
      (apiClient.get as jest.Mock).mockResolvedValueOnce([
        { ...mockAgent, capabilities: ['z-cap', 'a-cap'] },
      ]);

      const result = await agentsApi.getAllCapabilities();

      expect(result).toEqual(['a-cap', 'z-cap']);
    });

    it('returns empty array when no agents', async () => {
      (apiClient.get as jest.Mock).mockResolvedValueOnce([]);

      const result = await agentsApi.getAllCapabilities();

      expect(result).toEqual([]);
    });
  });

  describe('getMetrics', () => {
    it('fetches agent metrics', async () => {
      const mockMetrics = {
        agentId: 'agent-1',
        tasksCompleted: 10,
        tasksActive: 2,
        avgExecutionTime: 1500,
        successRate: 0.95,
      };
      (apiClient.get as jest.Mock).mockResolvedValueOnce(mockMetrics);

      const result = await agentsApi.getMetrics('agent-1');

      expect(apiClient.get).toHaveBeenCalledWith('/agents/agent-1/metrics');
      expect(result).toEqual(mockMetrics);
    });
  });
});
