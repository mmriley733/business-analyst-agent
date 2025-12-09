/**
 * Workflow API endpoints
 */

import { apiClient } from './client';
import type { Workflow, WorkflowExecution, ExecutionProgress, WorkflowStep } from '../types';

export interface CreateWorkflowRequest {
  name: string;
  description?: string;
  steps: WorkflowStep[];
  metadata?: Record<string, unknown>;
}

export interface WorkflowGraph {
  nodes: Array<{ id: string; label: string; agent: string }>;
  edges: Array<{ from: string; to: string }>;
}

export const workflowsApi = {
  /**
   * List all workflows
   */
  list: async (): Promise<Workflow[]> => {
    return apiClient.get<Workflow[]>('/workflows');
  },

  /**
   * Get workflow by name
   */
  get: async (name: string): Promise<Workflow> => {
    return apiClient.get<Workflow>(`/workflows/${name}`);
  },

  /**
   * Create a new workflow
   */
  create: async (data: CreateWorkflowRequest): Promise<Workflow> => {
    return apiClient.post<Workflow>('/workflows', data);
  },

  /**
   * Delete a workflow
   */
  delete: async (name: string): Promise<void> => {
    return apiClient.delete(`/workflows/${name}`);
  },

  /**
   * Start a workflow execution
   */
  start: async (name: string, context?: Record<string, unknown>): Promise<{ executionId: string }> => {
    return apiClient.post<{ executionId: string }>(`/workflows/${name}/start`, { context });
  },

  /**
   * Get workflow graph visualization data
   */
  getGraph: async (name: string): Promise<WorkflowGraph> => {
    return apiClient.get<WorkflowGraph>(`/workflows/${name}/graph`);
  },
};

export const executionsApi = {
  /**
   * List all executions
   */
  list: async (): Promise<WorkflowExecution[]> => {
    return apiClient.get<WorkflowExecution[]>('/executions');
  },

  /**
   * Get execution by ID
   */
  get: async (executionId: string): Promise<WorkflowExecution> => {
    return apiClient.get<WorkflowExecution>(`/executions/${executionId}`);
  },

  /**
   * Get execution progress
   */
  getProgress: async (executionId: string): Promise<ExecutionProgress> => {
    return apiClient.get<ExecutionProgress>(`/executions/${executionId}/progress`);
  },

  /**
   * Get execution results
   */
  getResults: async (executionId: string): Promise<Record<string, unknown>> => {
    return apiClient.get<Record<string, unknown>>(`/executions/${executionId}/results`);
  },

  /**
   * Cancel an execution
   */
  cancel: async (executionId: string): Promise<void> => {
    return apiClient.post(`/executions/${executionId}/cancel`);
  },

  /**
   * List executions by workflow
   */
  listByWorkflow: async (workflowName: string): Promise<WorkflowExecution[]> => {
    return apiClient.get<WorkflowExecution[]>('/executions', { workflow: workflowName });
  },
};

export default workflowsApi;
