# Executions API

The Executions API allows you to monitor and control workflow executions.

## List Executions

Retrieve all workflow executions.

```http
GET /api/executions
```

### Query Parameters

| Parameter | Type | Description |
|-----------|------|-------------|
| `workflow` | string | Filter by workflow name |
| `status` | string | Filter by status |
| `limit` | integer | Max results (default: 50) |
| `offset` | integer | Pagination offset |

### Response

```json
[
  {
    "executionId": "exec-abc123",
    "workflowId": "workflow-1",
    "workflowName": "Code Review Pipeline",
    "status": "running",
    "currentStep": 2,
    "totalSteps": 4,
    "startedAt": "2024-01-01T10:00:00Z",
    "steps": [
      {
        "name": "lint",
        "status": "completed",
        "startedAt": "2024-01-01T10:00:00Z",
        "completedAt": "2024-01-01T10:01:00Z",
        "duration": 60000
      },
      {
        "name": "review",
        "status": "running",
        "startedAt": "2024-01-01T10:01:00Z"
      }
    ]
  }
]
```

### Status Values

| Status | Description |
|--------|-------------|
| `pending` | Waiting to start |
| `running` | Currently executing |
| `completed` | Successfully finished |
| `failed` | Terminated with error |
| `cancelled` | Manually cancelled |

### Example

```bash
# Get all executions
curl -H "X-API-Key: your-key" http://localhost:8000/api/executions

# Filter by workflow
curl -H "X-API-Key: your-key" \
  "http://localhost:8000/api/executions?workflow=Code%20Review%20Pipeline"

# Filter by status
curl -H "X-API-Key: your-key" \
  "http://localhost:8000/api/executions?status=running"
```

---

## Get Execution

Retrieve details of a specific execution.

```http
GET /api/executions/{execution_id}
```

### Response

```json
{
  "executionId": "exec-abc123",
  "workflowId": "workflow-1",
  "workflowName": "Code Review Pipeline",
  "status": "running",
  "currentStep": 2,
  "totalSteps": 4,
  "startedAt": "2024-01-01T10:00:00Z",
  "context": {
    "prNumber": "123",
    "branch": "feature/new-feature"
  },
  "steps": [
    {
      "name": "lint",
      "agent": "dev-coder",
      "status": "completed",
      "startedAt": "2024-01-01T10:00:00Z",
      "completedAt": "2024-01-01T10:01:00Z",
      "duration": 60000,
      "result": {
        "issues": 0,
        "warnings": 2
      }
    },
    {
      "name": "review",
      "agent": "dev-coder",
      "status": "running",
      "startedAt": "2024-01-01T10:01:00Z"
    },
    {
      "name": "test",
      "status": "pending"
    },
    {
      "name": "deploy",
      "status": "pending"
    }
  ]
}
```

---

## Get Execution Progress

Get real-time progress information.

```http
GET /api/executions/{execution_id}/progress
```

### Response

```json
{
  "executionId": "exec-abc123",
  "percentage": 50,
  "currentStep": "review",
  "currentStepIndex": 2,
  "totalSteps": 4,
  "status": "running",
  "estimatedTimeRemaining": 120,
  "elapsedTime": 180
}
```

### Fields

| Field | Type | Description |
|-------|------|-------------|
| `percentage` | integer | Completion percentage (0-100) |
| `estimatedTimeRemaining` | integer | Estimated seconds remaining |
| `elapsedTime` | integer | Seconds since start |

---

## Get Execution Results

Retrieve the final results of a completed execution.

```http
GET /api/executions/{execution_id}/results
```

### Response

```json
{
  "executionId": "exec-abc123",
  "status": "completed",
  "duration": 300000,
  "steps": {
    "lint": {
      "success": true,
      "output": {
        "issues": 0,
        "warnings": 2
      }
    },
    "review": {
      "success": true,
      "output": {
        "approved": true,
        "comments": 3
      }
    },
    "test": {
      "success": true,
      "output": {
        "passed": 45,
        "failed": 0,
        "coverage": 87.5
      }
    }
  },
  "summary": {
    "success": true,
    "totalDuration": 300000,
    "stepsCompleted": 4,
    "stepsFailed": 0
  }
}
```

---

## Cancel Execution

Stop a running execution.

```http
POST /api/executions/{execution_id}/cancel
```

### Request Body (Optional)

```json
{
  "reason": "Manual cancellation by operator"
}
```

### Response

```json
{
  "executionId": "exec-abc123",
  "status": "cancelled",
  "cancelledAt": "2024-01-01T10:15:00Z",
  "reason": "Manual cancellation by operator"
}
```

### Notes

- Only `running` or `pending` executions can be cancelled
- In-progress steps may take time to terminate gracefully
- Completed steps are not rolled back

### Example

```bash
curl -X POST \
  -H "X-API-Key: your-key" \
  -H "Content-Type: application/json" \
  -d '{"reason": "Deployment blocked"}' \
  http://localhost:8000/api/executions/exec-abc123/cancel
```

---

## Retry Execution

Retry a failed execution.

```http
POST /api/executions/{execution_id}/retry
```

### Request Body (Optional)

```json
{
  "fromStep": "test",
  "context": {
    "retryCount": 1
  }
}
```

### Parameters

| Field | Type | Description |
|-------|------|-------------|
| `fromStep` | string | Step to restart from (default: failed step) |
| `context` | object | Additional context for retry |

### Response

```json
{
  "executionId": "exec-xyz789",
  "originalExecutionId": "exec-abc123",
  "status": "running",
  "startedAt": "2024-01-01T10:20:00Z",
  "retryFromStep": "test"
}
```

### Notes

- Creates a new execution linked to the original
- Completed steps from original execution are skipped
- Only `failed` executions can be retried

---

## Real-time Updates (SSE)

Subscribe to execution updates via Server-Sent Events.

```http
GET /api/executions/{execution_id}/stream
```

### Event Types

```
event: step_started
data: {"step": "review", "agent": "dev-coder", "timestamp": "..."}

event: step_completed
data: {"step": "review", "duration": 60000, "result": {...}}

event: step_failed
data: {"step": "test", "error": "Test timeout", "timestamp": "..."}

event: execution_completed
data: {"executionId": "exec-abc123", "status": "completed", "duration": 300000}
```

### Example (JavaScript)

```javascript
const eventSource = new EventSource(
  '/api/executions/exec-abc123/stream',
  { headers: { 'X-API-Key': 'your-key' } }
);

eventSource.onmessage = (event) => {
  const data = JSON.parse(event.data);
  console.log('Update:', data);
};

eventSource.addEventListener('execution_completed', (event) => {
  console.log('Execution finished!');
  eventSource.close();
});
```

---

## Execution Metrics

Get aggregated metrics for executions.

```http
GET /api/executions/metrics
```

### Query Parameters

| Parameter | Type | Description |
|-----------|------|-------------|
| `workflow` | string | Filter by workflow |
| `since` | string | Start date (ISO 8601) |
| `until` | string | End date (ISO 8601) |

### Response

```json
{
  "total": 150,
  "completed": 140,
  "failed": 8,
  "cancelled": 2,
  "successRate": 0.933,
  "avgDuration": 245000,
  "p95Duration": 480000,
  "byWorkflow": {
    "Code Review Pipeline": {
      "total": 100,
      "successRate": 0.95,
      "avgDuration": 180000
    }
  }
}
```
