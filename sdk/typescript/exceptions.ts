/**
 * SDK Exceptions
 * Owner: Dev (Coder Agent)
 *
 * Custom exceptions for the TypeScript SDK.
 */

export interface ErrorDetails {
  [key: string]: unknown;
}

export class AgentSuiteError extends Error {
  code?: string;
  details?: ErrorDetails;

  constructor(message: string, code?: string, details?: ErrorDetails) {
    super(message);
    this.name = 'AgentSuiteError';
    this.code = code;
    this.details = details;
    Object.setPrototypeOf(this, AgentSuiteError.prototype);
  }

  toString(): string {
    if (this.code) {
      return `[${this.code}] ${this.message}`;
    }
    return this.message;
  }
}

export class AuthenticationError extends AgentSuiteError {
  constructor(message: string = 'Authentication failed', details?: ErrorDetails) {
    super(message, 'AUTH_ERROR', details);
    this.name = 'AuthenticationError';
    Object.setPrototypeOf(this, AuthenticationError.prototype);
  }
}

export class AuthorizationError extends AgentSuiteError {
  constructor(message: string = 'Access denied', details?: ErrorDetails) {
    super(message, 'AUTHZ_ERROR', details);
    this.name = 'AuthorizationError';
    Object.setPrototypeOf(this, AuthorizationError.prototype);
  }
}

export class WorkflowError extends AgentSuiteError {
  workflowId?: string;

  constructor(
    message: string,
    workflowId?: string,
    details?: ErrorDetails
  ) {
    const fullDetails = { ...details };
    if (workflowId) {
      fullDetails.workflowId = workflowId;
    }
    super(message, 'WORKFLOW_ERROR', fullDetails);
    this.name = 'WorkflowError';
    this.workflowId = workflowId;
    Object.setPrototypeOf(this, WorkflowError.prototype);
  }
}

export class WorkflowNotFoundError extends WorkflowError {
  constructor(workflowId: string) {
    super(`Workflow not found: ${workflowId}`, workflowId);
    this.name = 'WorkflowNotFoundError';
    Object.setPrototypeOf(this, WorkflowNotFoundError.prototype);
  }
}

export class WorkflowValidationError extends WorkflowError {
  validationErrors?: string[];

  constructor(message: string, errors?: string[]) {
    super(message, undefined, { validationErrors: errors || [] });
    this.name = 'WorkflowValidationError';
    this.validationErrors = errors;
    Object.setPrototypeOf(this, WorkflowValidationError.prototype);
  }
}

export class ExecutionError extends AgentSuiteError {
  executionId?: string;

  constructor(
    message: string,
    executionId?: string,
    details?: ErrorDetails
  ) {
    const fullDetails = { ...details };
    if (executionId) {
      fullDetails.executionId = executionId;
    }
    super(message, 'EXECUTION_ERROR', fullDetails);
    this.name = 'ExecutionError';
    this.executionId = executionId;
    Object.setPrototypeOf(this, ExecutionError.prototype);
  }
}

export class ExecutionNotFoundError extends ExecutionError {
  constructor(executionId: string) {
    super(`Execution not found: ${executionId}`, executionId);
    this.name = 'ExecutionNotFoundError';
    Object.setPrototypeOf(this, ExecutionNotFoundError.prototype);
  }
}

export class ExecutionFailedError extends ExecutionError {
  stepId?: string;

  constructor(executionId: string, error: string, stepId?: string) {
    const details: ErrorDetails = { error };
    if (stepId) {
      details.stepId = stepId;
    }
    super(`Execution failed: ${error}`, executionId, details);
    this.name = 'ExecutionFailedError';
    this.stepId = stepId;
    Object.setPrototypeOf(this, ExecutionFailedError.prototype);
  }
}

export class ExecutionTimeoutError extends ExecutionError {
  timeout: number;

  constructor(executionId: string, timeout: number) {
    super(
      `Execution timed out after ${timeout}s`,
      executionId,
      { timeout }
    );
    this.name = 'ExecutionTimeoutError';
    this.timeout = timeout;
    Object.setPrototypeOf(this, ExecutionTimeoutError.prototype);
  }
}

export class RateLimitError extends AgentSuiteError {
  retryAfter?: number;
  limit?: number;
  remaining?: number;

  constructor(
    message: string = 'Rate limit exceeded',
    retryAfter?: number,
    limit?: number,
    remaining?: number
  ) {
    const details: ErrorDetails = {};
    if (retryAfter !== undefined) details.retryAfter = retryAfter;
    if (limit !== undefined) details.limit = limit;
    if (remaining !== undefined) details.remaining = remaining;

    super(message, 'RATE_LIMIT', details);
    this.name = 'RateLimitError';
    this.retryAfter = retryAfter;
    this.limit = limit;
    this.remaining = remaining;
    Object.setPrototypeOf(this, RateLimitError.prototype);
  }
}

export class QuotaExceededError extends AgentSuiteError {
  resourceType: string;
  limit: number;
  used: number;
  resetAt?: string;

  constructor(
    resourceType: string,
    limit: number,
    used: number,
    resetAt?: string
  ) {
    super(
      `Quota exceeded for ${resourceType}: ${used}/${limit}`,
      'QUOTA_EXCEEDED',
      { resourceType, limit, used, resetAt }
    );
    this.name = 'QuotaExceededError';
    this.resourceType = resourceType;
    this.limit = limit;
    this.used = used;
    this.resetAt = resetAt;
    Object.setPrototypeOf(this, QuotaExceededError.prototype);
  }
}

export class APIError extends AgentSuiteError {
  statusCode: number;

  constructor(
    statusCode: number,
    message: string,
    details?: ErrorDetails
  ) {
    super(message, `API_ERROR_${statusCode}`, { statusCode, ...details });
    this.name = 'APIError';
    this.statusCode = statusCode;
    Object.setPrototypeOf(this, APIError.prototype);
  }
}

export class ConnectionError extends AgentSuiteError {
  constructor(message: string = 'Connection failed') {
    super(message, 'CONNECTION_ERROR');
    this.name = 'ConnectionError';
    Object.setPrototypeOf(this, ConnectionError.prototype);
  }
}

export class TimeoutError extends AgentSuiteError {
  constructor(message: string = 'Request timed out') {
    super(message, 'TIMEOUT');
    this.name = 'TimeoutError';
    Object.setPrototypeOf(this, TimeoutError.prototype);
  }
}

export class ValidationError extends AgentSuiteError {
  field?: string;
  value?: unknown;

  constructor(message: string, field?: string, value?: unknown) {
    const details: ErrorDetails = {};
    if (field) details.field = field;
    if (value !== undefined) details.value = value;

    super(message, 'VALIDATION_ERROR', details);
    this.name = 'ValidationError';
    this.field = field;
    this.value = value;
    Object.setPrototypeOf(this, ValidationError.prototype);
  }
}
