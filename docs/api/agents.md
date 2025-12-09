# Agents API

The Agents API allows you to manage AI agents in the system.

## List Agents

Retrieve all registered agents.

```http
GET /api/agents
```

### Query Parameters

| Parameter | Type | Description |
|-----------|------|-------------|
| `capability` | string | Filter by capability |
| `status` | string | Filter by status (available, busy, offline) |

### Response

```json
[
  {
    "id": "dev-coder",
    "name": "Dev",
    "role": "Coder Agent",
    "capabilities": ["coding", "testing", "debugging"],
    "model": "claude-3-opus",
    "status": "available",
    "currentTasks": 0,
    "maxConcurrentTasks": 5,
    "createdAt": "2024-01-01T00:00:00Z",
    "updatedAt": "2024-01-01T00:00:00Z"
  }
]
```

### Example

```bash
# List all agents
curl -H "X-API-Key: your-key" http://localhost:8000/api/agents

# Filter by capability
curl -H "X-API-Key: your-key" "http://localhost:8000/api/agents?capability=coding"
```

---

## Get Agent

Retrieve a specific agent by ID.

```http
GET /api/agents/{agent_id}
```

### Path Parameters

| Parameter | Type | Description |
|-----------|------|-------------|
| `agent_id` | string | The agent's unique identifier |

### Response

```json
{
  "id": "dev-coder",
  "name": "Dev",
  "role": "Coder Agent",
  "capabilities": ["coding", "testing", "debugging"],
  "model": "claude-3-opus",
  "status": "available",
  "currentTasks": 0,
  "maxConcurrentTasks": 5,
  "metadata": {
    "description": "TDD-focused developer agent",
    "collaborates_with": ["quinn-qa", "felix-frontend"]
  },
  "createdAt": "2024-01-01T00:00:00Z",
  "updatedAt": "2024-01-01T00:00:00Z"
}
```

### Example

```bash
curl -H "X-API-Key: your-key" http://localhost:8000/api/agents/dev-coder
```

---

## Create Agent

Register a new agent in the system.

```http
POST /api/agents
```

### Request Body

```json
{
  "name": "Felix",
  "role": "Frontend Developer",
  "capabilities": ["react", "typescript", "css", "accessibility"],
  "metadata": {
    "description": "Pixel-perfect UI specialist"
  }
}
```

### Required Fields

| Field | Type | Description |
|-------|------|-------------|
| `name` | string | Agent display name |
| `role` | string | Agent role description |

### Optional Fields

| Field | Type | Description |
|-------|------|-------------|
| `agent_id` | string | Custom ID (auto-generated if not provided) |
| `capabilities` | string[] | List of agent capabilities |
| `metadata` | object | Additional agent metadata |

### Response

```json
{
  "id": "felix-frontend",
  "name": "Felix",
  "role": "Frontend Developer",
  "capabilities": ["react", "typescript", "css", "accessibility"],
  "status": "available",
  "createdAt": "2024-01-01T12:00:00Z"
}
```

### Example

```bash
curl -X POST \
  -H "X-API-Key: your-key" \
  -H "Content-Type: application/json" \
  -d '{"name": "Felix", "role": "Frontend Developer", "capabilities": ["react"]}' \
  http://localhost:8000/api/agents
```

---

## Update Agent

Update an existing agent's configuration.

```http
PUT /api/agents/{agent_id}
```

### Request Body

```json
{
  "name": "Felix Updated",
  "capabilities": ["react", "typescript", "vue", "css"],
  "metadata": {
    "description": "Updated description"
  }
}
```

All fields are optional. Only provided fields will be updated.

### Response

Returns the updated agent object.

### Example

```bash
curl -X PUT \
  -H "X-API-Key: your-key" \
  -H "Content-Type: application/json" \
  -d '{"capabilities": ["react", "typescript", "vue"]}' \
  http://localhost:8000/api/agents/felix-frontend
```

---

## Delete Agent

Remove an agent from the system.

```http
DELETE /api/agents/{agent_id}
```

### Response

```
HTTP/1.1 204 No Content
```

### Example

```bash
curl -X DELETE \
  -H "X-API-Key: your-key" \
  http://localhost:8000/api/agents/felix-frontend
```

---

## Update Agent Status

Change an agent's operational status.

```http
PUT /api/agents/{agent_id}/status
```

### Request Body

```json
{
  "status": "busy"
}
```

### Valid Status Values

| Status | Description |
|--------|-------------|
| `available` | Agent is ready to accept tasks |
| `busy` | Agent is currently working |
| `offline` | Agent is not available |
| `paused` | Agent is temporarily suspended |

### Example

```bash
curl -X PUT \
  -H "X-API-Key: your-key" \
  -H "Content-Type: application/json" \
  -d '{"status": "paused"}' \
  http://localhost:8000/api/agents/dev-coder/status
```

---

## Get Agent Capabilities

List all capabilities for an agent.

```http
GET /api/agents/{agent_id}/capabilities
```

### Response

```json
["coding", "testing", "debugging", "code-review"]
```

---

## Get Agent Metrics

Retrieve performance metrics for an agent.

```http
GET /api/agents/{agent_id}/metrics
```

### Response

```json
{
  "agentId": "dev-coder",
  "tasksCompleted": 156,
  "tasksActive": 2,
  "tasksFailed": 3,
  "avgExecutionTime": 45.2,
  "successRate": 0.98,
  "lastActiveAt": "2024-01-01T15:30:00Z",
  "uptime": 86400
}
```

### Metrics Fields

| Field | Type | Description |
|-------|------|-------------|
| `tasksCompleted` | integer | Total completed tasks |
| `tasksActive` | integer | Currently running tasks |
| `tasksFailed` | integer | Failed task count |
| `avgExecutionTime` | float | Average task duration (seconds) |
| `successRate` | float | Success rate (0.0 - 1.0) |
| `lastActiveAt` | string | Last activity timestamp |
| `uptime` | integer | Agent uptime in seconds |
