/**
 * System API endpoints (health, metrics, settings)
 */

import { apiClient } from './client';
import type { HealthResponse, SystemMetrics } from '../types';

export const healthApi = {
  /**
   * Get system health status
   */
  check: async (): Promise<HealthResponse> => {
    return apiClient.get<HealthResponse>('/health');
  },
};

export interface PrometheusMetrics {
  raw: string;
  parsed: Record<string, number>;
}

export interface SystemSettings {
  apiRateLimit: number;
  maxConcurrentExecutions: number;
  taskTimeout: number;
  retryAttempts: number;
  logLevel: string;
}

export const metricsApi = {
  /**
   * Get Prometheus metrics
   */
  get: async (): Promise<PrometheusMetrics> => {
    return apiClient.get<PrometheusMetrics>('/metrics');
  },

  /**
   * Get dashboard metrics summary
   */
  getDashboardSummary: async (): Promise<{
    totalAgents: number;
    activeAgents: number;
    totalTasks: number;
    pendingTasks: number;
    completedTasks: number;
    failedTasks: number;
    totalWorkflows: number;
    activeExecutions: number;
  }> => {
    return apiClient.get('/metrics/summary');
  },
};

export const systemApi = {
  /**
   * Get system metrics for observability dashboard
   */
  getMetrics: async (): Promise<SystemMetrics> => {
    return apiClient.get<SystemMetrics>('/system/metrics');
  },

  /**
   * Get system settings
   */
  getSettings: async (): Promise<SystemSettings> => {
    return apiClient.get<SystemSettings>('/system/settings');
  },

  /**
   * Update system settings
   */
  updateSettings: async (settings: SystemSettings): Promise<SystemSettings> => {
    return apiClient.put<SystemSettings>('/system/settings', settings);
  },

  /**
   * Clear all data (danger zone)
   */
  clearAllData: async (): Promise<void> => {
    return apiClient.delete('/system/data');
  },

  /**
   * Reset system to defaults
   */
  resetSystem: async (): Promise<void> => {
    return apiClient.post('/system/reset');
  },
};

export default healthApi;
