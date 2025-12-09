// Agent Types
export type AgentStatus = 'available' | 'busy' | 'unavailable' | 'offline' | 'paused' | 'unknown';

export interface Agent {
  id: string;
  name: string;
  role: string;
  status: AgentStatus;
  capabilities: string[];
  model: string;
  currentTasks: number;
  maxConcurrentTasks: number;
  metadata?: Record<string, unknown>;
  lastHeartbeat?: string;
  createdAt: string;
  updatedAt: string;
}

// Task Types
export type TaskPriority = 'low' | 'medium' | 'high' | 'critical';
export type TaskStatus = 'pending' | 'assigned' | 'running' | 'completed' | 'failed' | 'cancelled' | 'blocked';

export interface Task {
  taskId: string;
  name: string;
  description?: string;
  status: TaskStatus;
  priority: TaskPriority;
  requiredCapabilities: string[];
  input?: Record<string, unknown>;
  output?: Record<string, unknown>;
  dependsOn?: string[];
  assignedAgentId?: string;
  createdAt: string;
  updatedAt: string;
  completedAt?: string;
  error?: string;
  attempts?: number;
  maxRetries?: number;
}

export interface TaskStats {
  pending: number;
  inProgress: number;
  completed: number;
  failed: number;
  total: number;
}

// Workflow Types
export type WorkflowStatus = 'pending' | 'running' | 'completed' | 'failed' | 'cancelled' | 'paused';
export type StepStatus = 'pending' | 'running' | 'completed' | 'failed' | 'skipped';

export interface WorkflowStep {
  name: string;
  agent: string;
  task: string;
  requiredCapabilities: string[];
  dependsOn: string[];
  timeout: number;
}

export interface Workflow {
  id: string;
  name: string;
  description?: string;
  steps: WorkflowStep[];
  status: 'draft' | 'active' | 'archived';
  metadata?: Record<string, unknown>;
  createdAt: string;
  updatedAt: string;
}

export interface StepExecution {
  stepId: string;
  stepName: string;
  status: StepStatus;
  agentId?: string;
  startedAt?: string;
  completedAt?: string;
  output?: Record<string, unknown>;
  error?: string;
}

export interface WorkflowExecution {
  executionId: string;
  workflowId: string;
  workflowName: string;
  status: WorkflowStatus;
  currentStep: number;
  totalSteps: number;
  context?: Record<string, unknown>;
  steps?: StepExecution[];
  startedAt: string;
  completedAt?: string;
  error?: string;
}

export interface ExecutionProgress {
  total: number;
  completed: number;
  running: number;
  pending: number;
  failed: number;
  percentage: number;
}

// Auth Types
export interface APIKey {
  key: string;
  name: string;
  owner: string;
  createdAt: string;
  expiresAt?: string;
  revoked: boolean;
}

export interface Role {
  name: string;
  permissions: string[];
  description: string;
}

// Metrics Types
export interface MetricPoint {
  timestamp: string;
  value: number;
}

export interface MetricValue {
  name: string;
  value: number;
  labels?: Record<string, string>;
  timestamp: string;
}

export interface AgentMetric {
  agentId: string;
  name: string;
  tasksCompleted: number;
  avgDuration: number;
  successRate: number;
  status: AgentStatus;
}

export interface SystemAlert {
  severity: AlertSeverity;
  title: string;
  message: string;
  timestamp: string;
}

export interface SystemMetrics {
  cpu?: number;
  memory?: number;
  connections?: number;
  uptime?: number;
  requestRate?: MetricPoint[];
  responseTime?: MetricPoint[];
  errorRate?: MetricPoint[];
  taskThroughput?: MetricPoint[];
  agentMetrics?: AgentMetric[];
  alerts?: SystemAlert[];
}

export interface AgentMetrics {
  totalExecutions: number;
  successful: number;
  failed: number;
  successRate: number;
  avgDuration: number;
}

// Alert Types
export type AlertSeverity = 'info' | 'warning' | 'critical';

export interface Alert {
  ruleName: string;
  severity: AlertSeverity;
  triggeredAt: string;
  metrics: Record<string, unknown>;
}

// API Response Types
export interface HealthResponse {
  status: string;
  version: string;
  components: Record<string, string>;
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  pageSize: number;
}
