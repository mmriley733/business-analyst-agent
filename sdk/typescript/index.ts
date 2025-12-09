/**
 * Agent Suite TypeScript SDK
 * Owner: Dev (Coder Agent)
 *
 * TypeScript SDK for interacting with Agent Suite API.
 */

export { AgentSuiteClient, ClientConfig } from './client';
export {
  Workflow,
  WorkflowStep,
  Execution,
  ExecutionStatus,
  Agent,
  AgentConfig,
  AgentType,
  Task,
  TaskResult,
  WorkflowBuilder,
} from './models';
export {
  AgentSuiteError,
  AuthenticationError,
  AuthorizationError,
  WorkflowError,
  WorkflowNotFoundError,
  ExecutionError,
  ExecutionNotFoundError,
  ExecutionTimeoutError,
  RateLimitError,
  APIError,
} from './exceptions';

export const VERSION = '0.1.0';
