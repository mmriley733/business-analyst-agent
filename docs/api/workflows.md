# Workflows API

The Workflows API allows you to create, manage, and execute multi-agent workflows.

## List Workflows

Retrieve all defined workflows.

```http
GET /api/workflows
```

### Response

```json
[
  {
    "id": "workflow-1",
    "name": "Code Review Pipeline",
    "description": "Automated code review with testing",
    "status": "active",
    "steps": [
      {
        "name": "review",
        "agent": "dev-coder",
        "task": "Review code changes",
        "requiredCapabilities": ["code-review"]
      },
      {
        "name": "test",
        "agent": "quinn-qa",
        "task": "Run test suite",
        "dependsOn": ["review"]
      }
    ],
    "createdAt": "2024-01-01T00:00:00Z",
    "updatedAt": "2024-01-01T00:00:00Z"
  }
]
```

---

## Get Workflow

Retrieve a specific workflow by name.

```http
GET /api/workflows/{name}
```

### Path Parameters

| Parameter | Type | Description |
|-----------|------|-------------|
| `name` | string | Workflow name |

### Example

```bash
curl -H "X-API-Key: your-key" \
  http://localhost:8000/api/workflows/Code%20Review%20Pipeline
```

---

## Create Workflow

Define a new workflow.

```http
POST /api/workflows
```

### Request Body

```json
{
  "name": "Feature Development",
  "description": "End-to-end feature development workflow",
  "steps": [
    {
      "name": "analyze",
      "agent": "max-ba",
      "task": "Analyze requirements and create specifications",
      "requiredCapabilities": ["business-analysis"],
      "timeout": 600
    },
    {
      "name": "implement",
      "agent": "dev-coder",
      "task": "Implement the feature based on specifications",
      "dependsOn": ["analyze"],
      "requiredCapabilities": ["coding"],
      "timeout": 1800
    },
    {
      "name": "test",
      "agent": "quinn-qa",
      "task": "Test the implementation",
      "dependsOn": ["implement"],
      "requiredCapabilities": ["testing"],
      "timeout": 900
    },
    {
      "name": "review",
      "agent": "dev-coder",
      "task": "Code review and final polish",
      "dependsOn": ["test"],
      "timeout": 600
    }
  ],
  "metadata": {
    "category": "development",
    "priority": "high"
  }
}
```

### Step Configuration

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `name` | string | Yes | Step identifier |
| `agent` | string | No | Assigned agent ID |
| `task` | string | Yes | Task description |
| `dependsOn` | string[] | No | Previous steps that must complete |
| `requiredCapabilities` | string[] | No | Capabilities needed for this step |
| `timeout` | integer | No | Max execution time (seconds) |
| `retries` | integer | No | Retry count on failure |

### Response

```json
{
  "id": "workflow-new",
  "name": "Feature Development",
  "status": "draft",
  "steps": [...],
  "createdAt": "2024-01-01T12:00:00Z"
}
```

---

## Delete Workflow

Remove a workflow definition.

```http
DELETE /api/workflows/{name}
```

### Response

```
HTTP/1.1 204 No Content
```

**Note:** Cannot delete workflows with active executions.

---

## Start Workflow

Begin execution of a workflow.

```http
POST /api/workflows/{name}/start
```

### Request Body (Optional)

```json
{
  "context": {
    "prNumber": "123",
    "branch": "feature/new-feature",
    "files": ["src/main.ts", "src/utils.ts"]
  }
}
```

### Context Object

The context object is passed to all workflow steps and can contain any data needed for execution.

### Response

```json
{
  "executionId": "exec-abc123",
  "workflowName": "Feature Development",
  "status": "running",
  "startedAt": "2024-01-01T12:00:00Z"
}
```

### Example

```bash
# Start without context
curl -X POST \
  -H "X-API-Key: your-key" \
  http://localhost:8000/api/workflows/Feature%20Development/start

# Start with context
curl -X POST \
  -H "X-API-Key: your-key" \
  -H "Content-Type: application/json" \
  -d '{"context": {"prNumber": "123"}}' \
  http://localhost:8000/api/workflows/Feature%20Development/start
```

---

## Get Workflow Graph

Get visualization data for workflow structure.

```http
GET /api/workflows/{name}/graph
```

### Response

```json
{
  "nodes": [
    {"id": "start", "label": "Start", "type": "start"},
    {"id": "analyze", "label": "Analyze", "agent": "max-ba", "type": "step"},
    {"id": "implement", "label": "Implement", "agent": "dev-coder", "type": "step"},
    {"id": "test", "label": "Test", "agent": "quinn-qa", "type": "step"},
    {"id": "end", "label": "End", "type": "end"}
  ],
  "edges": [
    {"from": "start", "to": "analyze"},
    {"from": "analyze", "to": "implement"},
    {"from": "implement", "to": "test"},
    {"from": "test", "to": "end"}
  ]
}
```

Use this data to render workflow diagrams in the UI.

---

## Workflow Best Practices

### 1. Use Clear Step Names

```json
{
  "steps": [
    {"name": "validate-input", ...},
    {"name": "process-data", ...},
    {"name": "generate-output", ...}
  ]
}
```

### 2. Define Dependencies Explicitly

```json
{
  "steps": [
    {"name": "step-a", ...},
    {"name": "step-b", "dependsOn": ["step-a"], ...},
    {"name": "step-c", "dependsOn": ["step-a", "step-b"], ...}
  ]
}
```

### 3. Set Appropriate Timeouts

```json
{
  "steps": [
    {"name": "quick-check", "timeout": 60, ...},
    {"name": "long-analysis", "timeout": 1800, ...}
  ]
}
```

### 4. Use Required Capabilities for Flexibility

Instead of hardcoding agents:
```json
{
  "steps": [
    {
      "name": "review",
      "requiredCapabilities": ["code-review", "security"],
      "task": "Review code for security issues"
    }
  ]
}
```

The system will assign the best available agent.

---

## Workflow Templates

### Code Review Workflow

```json
{
  "name": "Code Review",
  "steps": [
    {"name": "lint", "task": "Run linting", "requiredCapabilities": ["coding"]},
    {"name": "security", "task": "Security scan", "requiredCapabilities": ["security"], "dependsOn": ["lint"]},
    {"name": "review", "task": "Code review", "requiredCapabilities": ["code-review"], "dependsOn": ["security"]}
  ]
}
```

### Deployment Workflow

```json
{
  "name": "Deploy to Production",
  "steps": [
    {"name": "build", "task": "Build application", "requiredCapabilities": ["coding"]},
    {"name": "test", "task": "Run tests", "requiredCapabilities": ["testing"], "dependsOn": ["build"]},
    {"name": "deploy", "task": "Deploy to production", "requiredCapabilities": ["deployment"], "dependsOn": ["test"]}
  ]
}
```
