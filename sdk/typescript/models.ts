/**
 * SDK Models
 * Owner: Dev (Coder Agent)
 *
 * Data models for the TypeScript SDK.
 */

export enum ExecutionStatus {
  PENDING = 'pending',
  RUNNING = 'running',
  COMPLETED = 'completed',
  FAILED = 'failed',
  CANCELLED = 'cancelled',
  PAUSED = 'paused',
}

export enum AgentType {
  RESEARCHER = 'researcher',
  WRITER = 'writer',
  CODER = 'coder',
  REVIEWER = 'reviewer',
  PLANNER = 'planner',
  EXECUTOR = 'executor',
  CUSTOM = 'custom',
}

export interface WorkflowStep {
  id: string;
  name: string;
  type: string;
  config?: Record<string, unknown>;
  inputs?: Record<string, unknown>;
  outputs?: string[];
  dependencies?: string[];
  retryConfig?: {
    maxRetries?: number;
    retryDelay?: number;
  };
  timeout?: number;
}

export interface Workflow {
  id: string;
  name: string;
  description?: string;
  version?: string;
  steps: WorkflowStep[];
  inputs?: Record<string, unknown>;
  outputs?: Record<string, unknown>;
  metadata?: Record<string, unknown>;
  createdAt?: Date;
  updatedAt?: Date;
}

export interface StepResult {
  stepId: string;
  status: ExecutionStatus;
  output?: unknown;
  error?: string;
  startedAt?: Date;
  completedAt?: Date;
  durationMs?: number;
}

export interface Execution {
  id: string;
  workflowId: string;
  status: ExecutionStatus;
  inputs?: Record<string, unknown>;
  outputs?: Record<string, unknown>;
  stepResults?: StepResult[];
  error?: string;
  startedAt?: Date;
  completedAt?: Date;
  metadata?: Record<string, unknown>;
}

export interface AgentConfig {
  model?: string;
  temperature?: number;
  maxTokens?: number;
  systemPrompt?: string;
  tools?: string[];
  memoryEnabled?: boolean;
}

export interface Agent {
  id: string;
  name: string;
  type: AgentType;
  config: AgentConfig;
  status?: string;
  currentTaskId?: string;
  metadata?: Record<string, unknown>;
  createdAt?: Date;
}

export interface Task {
  id: string;
  agentId: string;
  type: string;
  input: Record<string, unknown>;
  status?: string;
  priority?: number;
  metadata?: Record<string, unknown>;
}

export interface TaskResult {
  taskId: string;
  status: string;
  output?: unknown;
  error?: string;
  tokenUsage?: {
    promptTokens: number;
    completionTokens: number;
    totalTokens: number;
  };
  durationMs?: number;
}

/**
 * Workflow Builder for fluent API
 */
export class WorkflowBuilder {
  private _name: string;
  private _description?: string;
  private _steps: WorkflowStep[] = [];
  private _inputs: Record<string, unknown> = {};
  private _outputs: Record<string, unknown> = {};
  private _metadata: Record<string, unknown> = {};

  constructor(name: string) {
    this._name = name;
  }

  description(desc: string): WorkflowBuilder {
    this._description = desc;
    return this;
  }

  step(
    id: string,
    name: string,
    type: string,
    config?: Record<string, unknown>
  ): WorkflowBuilder {
    this._steps.push({
      id,
      name,
      type,
      config: config || {},
    });
    return this;
  }

  agentStep(
    id: string,
    agentType: string,
    task: string,
    config?: Record<string, unknown>
  ): WorkflowBuilder {
    this._steps.push({
      id,
      name: `${agentType}_step`,
      type: 'agent',
      config: {
        agentType,
        task,
        ...config,
      },
    });
    return this;
  }

  input(name: string, type: string, defaultValue?: unknown): WorkflowBuilder {
    this._inputs[name] = { type, default: defaultValue };
    return this;
  }

  output(name: string, fromStep: string, key: string): WorkflowBuilder {
    this._outputs[name] = { fromStep, key };
    return this;
  }

  metadata(key: string, value: unknown): WorkflowBuilder {
    this._metadata[key] = value;
    return this;
  }

  build(): Workflow {
    return {
      id: crypto.randomUUID(),
      name: this._name,
      description: this._description,
      steps: this._steps,
      inputs: this._inputs,
      outputs: this._outputs,
      metadata: this._metadata,
    };
  }
}

// Helper functions

export function isExecutionComplete(execution: Execution): boolean {
  return [
    ExecutionStatus.COMPLETED,
    ExecutionStatus.FAILED,
    ExecutionStatus.CANCELLED,
  ].includes(execution.status);
}

export function isExecutionSuccessful(execution: Execution): boolean {
  return execution.status === ExecutionStatus.COMPLETED;
}

export function getExecutionDuration(execution: Execution): number | null {
  if (execution.startedAt && execution.completedAt) {
    return (
      new Date(execution.completedAt).getTime() -
      new Date(execution.startedAt).getTime()
    );
  }
  return null;
}

// Type guards

export function isWorkflow(obj: unknown): obj is Workflow {
  return (
    typeof obj === 'object' &&
    obj !== null &&
    'id' in obj &&
    'name' in obj &&
    'steps' in obj &&
    Array.isArray((obj as Workflow).steps)
  );
}

export function isExecution(obj: unknown): obj is Execution {
  return (
    typeof obj === 'object' &&
    obj !== null &&
    'id' in obj &&
    'workflowId' in obj &&
    'status' in obj
  );
}
