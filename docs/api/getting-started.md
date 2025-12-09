# Getting Started with AI Agent Suite

This guide will help you get up and running with the AI Agent Suite in just a few minutes.

## Prerequisites

- Python 3.11+
- Node.js 18+ (for frontend)
- Docker (optional, for Redis/NATS)

## Quick Start

### 1. Install Dependencies

```bash
# Clone the repository
git clone https://github.com/your-org/ai-agent-suite.git
cd ai-agent-suite

# Install Python dependencies
pip install -r requirements.txt

# Install frontend dependencies
cd frontend && npm install && cd ..
```

### 2. Start the API Server

```bash
# Start with default settings
python -m api_server

# Or with custom port
python -m api_server --port 8080
```

The API server will be available at `http://localhost:8000`.

### 3. Get Your API Key

For development, use the default admin key:
```
admin-key-12345
```

For production, generate a secure key:
```bash
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

### 4. Verify Installation

```bash
# Health check
curl http://localhost:8000/api/health

# List agents (with auth)
curl -H "X-API-Key: admin-key-12345" http://localhost:8000/api/agents
```

---

## Your First Workflow

### Step 1: Explore Available Agents

```bash
curl -H "X-API-Key: admin-key-12345" http://localhost:8000/api/agents
```

You'll see agents like:
- **Betty** - Project Manager
- **Dev** - Coder Agent
- **Quinn** - QA Engineer
- **Max** - Business Analyst

### Step 2: Create a Simple Workflow

```bash
curl -X POST \
  -H "X-API-Key: admin-key-12345" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "My First Workflow",
    "description": "A simple two-step workflow",
    "steps": [
      {
        "name": "analyze",
        "task": "Analyze the requirements",
        "requiredCapabilities": ["analysis"]
      },
      {
        "name": "implement",
        "task": "Implement the solution",
        "dependsOn": ["analyze"],
        "requiredCapabilities": ["coding"]
      }
    ]
  }' \
  http://localhost:8000/api/workflows
```

### Step 3: Execute the Workflow

```bash
curl -X POST \
  -H "X-API-Key: admin-key-12345" \
  -H "Content-Type: application/json" \
  -d '{
    "context": {
      "requirement": "Add user authentication"
    }
  }' \
  http://localhost:8000/api/workflows/My%20First%20Workflow/start
```

This returns an execution ID:
```json
{"executionId": "exec-abc123"}
```

### Step 4: Monitor Execution

```bash
# Check progress
curl -H "X-API-Key: admin-key-12345" \
  http://localhost:8000/api/executions/exec-abc123/progress

# Get full details
curl -H "X-API-Key: admin-key-12345" \
  http://localhost:8000/api/executions/exec-abc123
```

---

## Using the Dashboard

### Start the Frontend

```bash
cd frontend
npm run dev
```

Open `http://localhost:5173` in your browser.

### Login

1. Enter your API key: `admin-key-12345`
2. Click "Sign In"

### Navigate the Dashboard

- **Dashboard** - Overview of system status
- **Agents** - View and manage AI agents
- **Workflows** - Create and manage workflows
- **Executions** - Monitor running workflows
- **Tasks** - View task queue
- **Metrics** - System performance metrics
- **Settings** - Configuration options

---

## Common Tasks

### Create a Task

```bash
curl -X POST \
  -H "X-API-Key: admin-key-12345" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Review PR #123",
    "description": "Review the pull request for security issues",
    "requiredCapabilities": ["code-review", "security"],
    "priority": "high",
    "input": {
      "prUrl": "https://github.com/org/repo/pull/123"
    }
  }' \
  http://localhost:8000/api/tasks
```

### Check Agent Status

```bash
curl -H "X-API-Key: admin-key-12345" \
  http://localhost:8000/api/agents/dev-coder
```

### Get System Metrics

```bash
curl -H "X-API-Key: admin-key-12345" \
  http://localhost:8000/api/system/metrics
```

---

## Configuration

### Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `API_PORT` | 8000 | API server port |
| `API_HOST` | 0.0.0.0 | API server host |
| `DATABASE_URL` | sqlite:///data.db | Database connection |
| `REDIS_URL` | redis://localhost:6379 | Redis for distributed queue |
| `NATS_URL` | nats://localhost:4222 | NATS for messaging |
| `LOG_LEVEL` | info | Logging level |

### Configuration File

Create `config.yaml`:

```yaml
server:
  port: 8000
  host: 0.0.0.0

auth:
  api_keys:
    - key: admin-key-12345
      role: admin
    - key: operator-key-67890
      role: operator

agents:
  max_concurrent_tasks: 5
  default_timeout: 300

workflows:
  max_concurrent_executions: 10
```

---

## Next Steps

1. **Explore the API** - Read the full [API Documentation](./README.md)
2. **Create Custom Workflows** - See [Workflows API](./workflows.md)
3. **Monitor Performance** - Check [System Metrics](./system.md)
4. **Set Up Production** - Follow the [Deployment Guide](./deployment.md)

---

## Troubleshooting

### API Returns 401 Unauthorized

- Check your API key is correct
- Ensure the `X-API-Key` header is included

### Workflow Stuck in Running

- Check agent availability: `GET /api/agents`
- View execution logs: `GET /api/executions/{id}`
- Consider cancelling: `POST /api/executions/{id}/cancel`

### Connection Refused

- Verify API server is running
- Check firewall settings
- Confirm correct port configuration

### High Memory Usage

- Reduce `max_concurrent_executions`
- Enable database persistence
- Consider distributed mode with Redis

---

## Support

- **Documentation**: This guide and API docs
- **Issues**: GitHub Issues
- **Community**: Discord / Slack
