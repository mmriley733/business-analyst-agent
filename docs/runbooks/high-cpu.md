# High CPU Usage

**Severity**: P2
**Owner**: Nova (SRE)
**Last Updated**: 2024-12-06

## Alert Condition

CPU usage exceeds 80% for more than 5 minutes.

## Symptoms

- Slow API response times
- Workflow execution delays
- Agent task processing slowdown
- Dashboard loading slowly

## Investigation Steps

### 1. Identify the Source

```bash
# Check overall CPU usage
top -l 1 | head -n 10

# Check Python processes
ps aux | grep python | sort -k 3 -r | head -5

# Check Docker containers (if applicable)
docker stats --no-stream
```

### 2. Check Agent Load

```bash
# Get agent metrics
curl -H "X-API-Key: $API_KEY" http://localhost:8000/api/system/metrics

# Check active executions
curl -H "X-API-Key: $API_KEY" http://localhost:8000/api/executions?status=running
```

### 3. Check for Runaway Workflows

```bash
# Find long-running executions
curl -H "X-API-Key: $API_KEY" http://localhost:8000/api/executions \
  | jq '.[] | select(.status == "running") | select(.startedAt < (now - 1800 | todate))'
```

## Resolution Steps

### If Agent is Overloaded

1. **Pause the affected agent**:
   ```bash
   curl -X PUT \
     -H "X-API-Key: $API_KEY" \
     -H "Content-Type: application/json" \
     -d '{"status": "paused"}' \
     http://localhost:8000/api/agents/{agent_id}/status
   ```

2. **Wait for current tasks to complete**

3. **Resume agent**:
   ```bash
   curl -X PUT \
     -H "X-API-Key: $API_KEY" \
     -H "Content-Type: application/json" \
     -d '{"status": "available"}' \
     http://localhost:8000/api/agents/{agent_id}/status
   ```

### If Workflow is Stuck

1. **Cancel the stuck execution**:
   ```bash
   curl -X POST \
     -H "X-API-Key: $API_KEY" \
     -d '{"reason": "Stuck workflow causing high CPU"}' \
     http://localhost:8000/api/executions/{execution_id}/cancel
   ```

2. **Investigate root cause** (see workflow-stuck.md)

### If System-Wide Issue

1. **Reduce concurrent execution limit**:
   ```bash
   curl -X PUT \
     -H "X-API-Key: $API_KEY" \
     -H "Content-Type: application/json" \
     -d '{"max_concurrent_executions": 5}' \
     http://localhost:8000/api/system/settings
   ```

2. **Scale horizontally** (if using distributed mode):
   ```bash
   # Add worker node
   python -m agent_runner --worker --connect redis://localhost:6379
   ```

## Prevention

- Set appropriate `max_concurrent_tasks` per agent
- Configure workflow timeouts
- Monitor CPU trends and set proactive alerts at 70%
- Consider horizontal scaling for high-load environments

## Escalation

If CPU remains high after following these steps:
1. Page Platform Engineering
2. Consider emergency restart with `systemctl restart agent-suite`
3. Enable debug logging for investigation
