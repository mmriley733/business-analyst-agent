/**
 * Task API endpoints
 */

import { apiClient } from './client';
import type { Task, TaskStats, TaskPriority } from '../types';

export interface CreateTaskRequest {
  name: string;
  requiredCapabilities: string[];
  priority?: TaskPriority;
  payload?: Record<string, unknown>;
  dependsOn?: string[];
}

export const tasksApi = {
  /**
   * List all tasks
   */
  list: async (): Promise<Task[]> => {
    return apiClient.get<Task[]>('/tasks');
  },

  /**
   * Get task by ID
   */
  get: async (taskId: string): Promise<Task> => {
    return apiClient.get<Task>(`/tasks/${taskId}`);
  },

  /**
   * Create a new task
   */
  create: async (data: CreateTaskRequest): Promise<Task> => {
    return apiClient.post<Task>('/tasks', data);
  },

  /**
   * Cancel a task
   */
  cancel: async (taskId: string): Promise<void> => {
    return apiClient.delete(`/tasks/${taskId}`);
  },

  /**
   * Get task queue statistics
   */
  getStats: async (): Promise<TaskStats> => {
    return apiClient.get<TaskStats>('/tasks/stats');
  },

  /**
   * List tasks by status
   */
  listByStatus: async (status: string): Promise<Task[]> => {
    return apiClient.get<Task[]>('/tasks', { status });
  },
};

export default tasksApi;
