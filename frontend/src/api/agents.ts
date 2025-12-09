/**
 * Agent API endpoints
 */

import { apiClient } from './client';
import type { Agent, AgentMetrics } from '../types';

export const agentsApi = {
  /**
   * List all agents
   */
  list: async (): Promise<Agent[]> => {
    return apiClient.get<Agent[]>('/agents');
  },

  /**
   * Get agent by ID
   */
  get: async (agentId: string): Promise<Agent> => {
    return apiClient.get<Agent>(`/agents/${agentId}`);
  },

  /**
   * Get agent capabilities
   */
  getCapabilities: async (agentId: string): Promise<string[]> => {
    return apiClient.get<string[]>(`/agents/${agentId}/capabilities`);
  },

  /**
   * List agents by capability
   */
  listByCapability: async (capability: string): Promise<Agent[]> => {
    return apiClient.get<Agent[]>('/agents', { capability });
  },

  /**
   * Get all unique capabilities
   */
  getAllCapabilities: async (): Promise<string[]> => {
    const agents = await apiClient.get<Agent[]>('/agents');
    const capabilities = new Set<string>();
    agents.forEach((agent) => {
      agent.capabilities.forEach((cap) => capabilities.add(cap));
    });
    return Array.from(capabilities).sort();
  },

  /**
   * Get agent metrics
   */
  getMetrics: async (agentId: string): Promise<AgentMetrics> => {
    return apiClient.get<AgentMetrics>(`/agents/${agentId}/metrics`);
  },
};

export default agentsApi;
