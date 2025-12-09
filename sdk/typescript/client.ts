/**
 * SDK Client
 * Owner: Dev (Coder Agent)
 *
 * Main client for the TypeScript SDK.
 */

import {
  Workflow,
  WorkflowStep,
  Execution,
  ExecutionStatus,
  Agent,
  AgentConfig,
  Task,
  TaskResult,
  WorkflowBuilder,
  isExecutionComplete,
} from './models';
import {
  AgentSuiteError,
  APIError,
  AuthenticationError,
  AuthorizationError,
  ExecutionNotFoundError,
  ExecutionTimeoutError,
  RateLimitError,
  WorkflowNotFoundError,
} from './exceptions';

export interface ClientConfig {
  apiKey?: string;
  apiUrl?: string;
  timeout?: number;
  maxRetries?: number;
  retryDelay?: number;
}

export interface ListOptions {
  limit?: number;
  offset?: number;
}

export interface WorkflowListOptions extends ListOptions {
  status?: string;
}

export interface ExecutionListOptions extends ListOptions {
  workflowId?: string;
  status?: ExecutionStatus;
}

export interface AgentListOptions {
  type?: string;
  status?: string;
}

export interface RunOptions {
  wait?: boolean;
  timeout?: number;
}

type FetchFn = typeof fetch;

export class AgentSuiteClient {
  private apiKey?: string;
  private apiUrl: string;
  private timeout: number;
  private maxRetries: number;
  private retryDelay: number;
  private fetchFn: FetchFn;

  constructor(config: ClientConfig = {}) {
    this.apiKey = config.apiKey;
    this.apiUrl = (config.apiUrl || 'http://localhost:8000').replace(/\/$/, '');
    this.timeout = config.timeout || 30000;
    this.maxRetries = config.maxRetries || 3;
    this.retryDelay = config.retryDelay || 1000;
    this.fetchFn = fetch;
  }

  private getHeaders(): Record<string, string> {
    const headers: Record<string, string> = {
      'Content-Type': 'application/json',
      Accept: 'application/json',
    };
    if (this.apiKey) {
      headers['Authorization'] = `Bearer ${this.apiKey}`;
    }
    return headers;
  }

  private async request<T>(
    method: string,
    path: string,
    options: {
      body?: unknown;
      params?: Record<string, string | number | undefined>;
    } = {}
  ): Promise<T> {
    let url = `${this.apiUrl}${path}`;

    // Add query params
    if (options.params) {
      const searchParams = new URLSearchParams();
      for (const [key, value] of Object.entries(options.params)) {
        if (value !== undefined) {
          searchParams.append(key, String(value));
        }
      }
      const queryString = searchParams.toString();
      if (queryString) {
        url += `?${queryString}`;
      }
    }

    let lastError: Error | null = null;

    for (let attempt = 0; attempt < this.maxRetries; attempt++) {
      try {
        const controller = new AbortController();
        const timeoutId = setTimeout(() => controller.abort(), this.timeout);

        const response = await this.fetchFn(url, {
          method,
          headers: this.getHeaders(),
          body: options.body ? JSON.stringify(options.body) : undefined,
          signal: controller.signal,
        });

        clearTimeout(timeoutId);

        return await this.handleResponse<T>(response);
      } catch (error) {
        if (error instanceof RateLimitError && error.retryAfter) {
          if (attempt < this.maxRetries - 1) {
            await this.sleep(error.retryAfter * 1000);
            continue;
          }
        }

        lastError = error as Error;

        if (attempt < this.maxRetries - 1) {
          await this.sleep(this.retryDelay * (attempt + 1));
          continue;
        }

        throw error;
      }
    }

    throw lastError || new Error('Request failed');
  }

  private async handleResponse<T>(response: Response): Promise<T> {
    const status = response.status;

    if (status === 401) {
      throw new AuthenticationError();
    }
    if (status === 403) {
      throw new AuthorizationError();
    }
    if (status === 404) {
      throw new APIError(404, 'Not found');
    }
    if (status === 429) {
      const retryAfter = response.headers.get('Retry-After');
      throw new RateLimitError(
        'Rate limit exceeded',
        retryAfter ? parseFloat(retryAfter) : undefined
      );
    }
    if (status >= 400) {
      let message: string;
      try {
        const errorData = await response.json();
        message = errorData.detail || JSON.stringify(errorData);
      } catch {
        message = await response.text();
      }
      throw new APIError(status, message);
    }

    const contentType = response.headers.get('content-type') || '';
    if (contentType.includes('application/json')) {
      return response.json();
    }
    return response.text() as unknown as T;
  }

  private sleep(ms: number): Promise<void> {
    return new Promise((resolve) => setTimeout(resolve, ms));
  }

  // Workflow methods

  async listWorkflows(options: WorkflowListOptions = {}): Promise<Workflow[]> {
    const result = await this.request<{ items: Workflow[] } | Workflow[]>(
      'GET',
      '/api/workflows',
      {
        params: {
          limit: options.limit || 20,
          offset: options.offset || 0,
          status: options.status,
        },
      }
    );
    const items = Array.isArray(result) ? result : result.items;
    return items;
  }

  async getWorkflow(workflowId: string): Promise<Workflow> {
    try {
      return await this.request<Workflow>('GET', `/api/workflows/${workflowId}`);
    } catch (error) {
      if (error instanceof APIError && error.statusCode === 404) {
        throw new WorkflowNotFoundError(workflowId);
      }
      throw error;
    }
  }

  async createWorkflow(workflow: Workflow | Partial<Workflow>): Promise<Workflow> {
    return await this.request<Workflow>('POST', '/api/workflows', {
      body: workflow,
    });
  }

  async updateWorkflow(
    workflowId: string,
    updates: Partial<Workflow>
  ): Promise<Workflow> {
    return await this.request<Workflow>('PATCH', `/api/workflows/${workflowId}`, {
      body: updates,
    });
  }

  async deleteWorkflow(workflowId: string): Promise<void> {
    await this.request<void>('DELETE', `/api/workflows/${workflowId}`);
  }

  workflow(name: string): WorkflowBuilder {
    return new WorkflowBuilder(name);
  }

  // Execution methods

  async runWorkflow(
    workflowId: string,
    inputs?: Record<string, unknown>,
    options: RunOptions = {}
  ): Promise<Execution> {
    const result = await this.request<Execution>(
      'POST',
      `/api/workflows/${workflowId}/run`,
      {
        body: { inputs: inputs || {} },
      }
    );

    if (options.wait) {
      return await this.waitForExecution(result.id, options.timeout || 300);
    }

    return result;
  }

  async getExecution(executionId: string): Promise<Execution> {
    try {
      return await this.request<Execution>('GET', `/api/executions/${executionId}`);
    } catch (error) {
      if (error instanceof APIError && error.statusCode === 404) {
        throw new ExecutionNotFoundError(executionId);
      }
      throw error;
    }
  }

  async listExecutions(options: ExecutionListOptions = {}): Promise<Execution[]> {
    const result = await this.request<{ items: Execution[] } | Execution[]>(
      'GET',
      '/api/executions',
      {
        params: {
          limit: options.limit || 20,
          offset: options.offset || 0,
          workflow_id: options.workflowId,
          status: options.status,
        },
      }
    );
    const items = Array.isArray(result) ? result : result.items;
    return items;
  }

  async cancelExecution(executionId: string): Promise<Execution> {
    await this.request<void>('POST', `/api/executions/${executionId}/cancel`);
    return await this.getExecution(executionId);
  }

  async waitForExecution(
    executionId: string,
    timeout: number = 300,
    pollInterval: number = 2000,
    onStatusChange?: (execution: Execution) => void
  ): Promise<Execution> {
    const startTime = Date.now();
    let lastStatus: ExecutionStatus | undefined;

    while (true) {
      const execution = await this.getExecution(executionId);

      if (onStatusChange && execution.status !== lastStatus) {
        onStatusChange(execution);
        lastStatus = execution.status;
      }

      if (isExecutionComplete(execution)) {
        return execution;
      }

      const elapsed = (Date.now() - startTime) / 1000;
      if (elapsed >= timeout) {
        throw new ExecutionTimeoutError(executionId, timeout);
      }

      await this.sleep(pollInterval);
    }
  }

  async getExecutionLogs(executionId: string, tail: number = 100): Promise<string[]> {
    const result = await this.request<{ logs: string[] } | string[]>(
      'GET',
      `/api/executions/${executionId}/logs`,
      {
        params: { tail },
      }
    );
    return Array.isArray(result) ? result : result.logs;
  }

  // Agent methods

  async listAgents(options: AgentListOptions = {}): Promise<Agent[]> {
    const result = await this.request<{ items: Agent[] } | Agent[]>(
      'GET',
      '/api/agents',
      {
        params: {
          type: options.type,
          status: options.status,
        },
      }
    );
    const items = Array.isArray(result) ? result : result.items;
    return items;
  }

  async getAgent(agentId: string): Promise<Agent> {
    return await this.request<Agent>('GET', `/api/agents/${agentId}`);
  }

  async createAgent(
    name: string,
    type: string,
    config?: AgentConfig
  ): Promise<Agent> {
    return await this.request<Agent>('POST', '/api/agents', {
      body: {
        name,
        type,
        config: config || {},
      },
    });
  }

  async submitTask(
    agentId: string,
    taskType: string,
    input: Record<string, unknown>,
    priority: number = 0
  ): Promise<Task> {
    return await this.request<Task>('POST', `/api/agents/${agentId}/tasks`, {
      body: {
        type: taskType,
        input,
        priority,
      },
    });
  }

  // Health check

  async healthCheck(): Promise<Record<string, unknown>> {
    return await this.request<Record<string, unknown>>('GET', '/health');
  }
}

// Factory function for easy client creation
export function createClient(config: ClientConfig = {}): AgentSuiteClient {
  return new AgentSuiteClient(config);
}
