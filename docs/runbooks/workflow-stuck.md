# Workflow Stuck

**Severity**: P2
**Owner**: Nova (SRE)
**Last Updated**: 2024-12-06

## Alert Condition

Workflow execution has not progressed for more than 30 minutes.

## Symptoms

- Execution status shows "running" but currentStep hasn't changed
- No logs from the assigned agent
- Timeout not triggered despite exceeding step timeout

## Investigation Steps

### 1. Get Execution Details

```bash
# Get execution info
curl -H "X-API-Key: $API_KEY" \
  http://localhost:8000/api/executions/{execution_id}

# Check progress
curl -H "X-API-Key: $API_KEY" \
  http://localhost:8000/api/executions/{execution_id}/progress
```

### 2. Check Assigned Agent Status

```bash
# Get the agent assigned to current step
AGENT_ID=$(curl -s -H "X-API-Key: $API_KEY" \
  http://localhost:8000/api/executions/{execution_id} \
  | jq -r '.steps[] | select(.status == "running") | .agent')

# Check agent health
curl -H "X-API-Key: $API_KEY" \
  http://localhost:8000/api/agents/$AGENT_ID
```

### 3. Check NATS Message Queue

```bash
# If using NATS, check pending messages
nats stream info AGENT_MESSAGES

# Check consumer status
nats consumer info AGENT_MESSAGES agent-consumer
```

### 4. Check Logs

```bash
# Check application logs
tail -100 /var/log/agent-suite/app.log | grep {execution_id}

# Check agent-specific logs
tail -100 /var/log/agent-suite/agents/{agent_id}.log
```

## Resolution Steps

### Option 1: Retry the Current Step

```bash
# Cancel and retry from current step
curl -X POST \
  -H "X-API-Key: $API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"fromStep": "current_step_name"}' \
  http://localhost:8000/api/executions/{execution_id}/retry
```

### Option 2: Cancel and Restart

```bash
# Cancel stuck execution
curl -X POST \
  -H "X-API-Key: $API_KEY" \
  -d '{"reason": "Stuck - manual intervention"}' \
  http://localhost:8000/api/executions/{execution_id}/cancel

# Start fresh execution
curl -X POST \
  -H "X-API-Key: $API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"context": {...original context...}}' \
  http://localhost:8000/api/workflows/{workflow_name}/start
```

### Option 3: Force-Complete Step (Emergency)

```bash
# Only use if step actually completed but status not updated
python -c "
from persistence import PersistentWorkflowEngine
engine = PersistentWorkflowEngine()
engine.force_step_complete('{execution_id}', '{step_name}', {'result': 'forced'})
"
```

### If Agent is Unresponsive

1. **Restart the agent**:
   ```bash
   curl -X PUT \
     -H "X-API-Key: $API_KEY" \
     -d '{"status": "offline"}' \
     http://localhost:8000/api/agents/{agent_id}/status

   # Wait 10 seconds, then bring back online
   curl -X PUT \
     -H "X-API-Key: $API_KEY" \
     -d '{"status": "available"}' \
     http://localhost:8000/api/agents/{agent_id}/status
   ```

2. **Reassign task to another agent**:
   ```bash
   # This requires manual intervention in the database or API
   python -m scripts.reassign_task --execution {execution_id} --to-agent {new_agent_id}
   ```

## Root Cause Analysis

Common causes:
1. **Deadlock**: Agent waiting for resource held by another
2. **External dependency**: API call to external service hanging
3. **Memory leak**: Agent process consuming all memory
4. **Network partition**: NATS connection lost

## Prevention

- Configure appropriate step timeouts (default: 300s)
- Enable heartbeat monitoring for agents
- Set up workflow-level timeouts
- Use circuit breakers for external dependencies
- Monitor queue depths

## Escalation

If workflow cannot be recovered:
1. Document the failure in incident log
2. Notify affected teams/users
3. Page Platform Engineering for root cause investigation
4. Consider implementing missing timeout handling
