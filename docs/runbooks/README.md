# AI Agent Suite - Runbooks

This directory contains operational runbooks for managing the AI Agent Suite in production.

## Runbook Index

| Runbook | Severity | Description |
|---------|----------|-------------|
| [High CPU Usage](./high-cpu.md) | P2 | Agent or system CPU exceeds threshold |
| [High Memory Usage](./high-memory.md) | P2 | Memory utilization critical |
| [Workflow Stuck](./workflow-stuck.md) | P2 | Workflow execution not progressing |
| [Agent Unavailable](./agent-unavailable.md) | P2 | Agent not responding |
| [Database Connection Issues](./database-issues.md) | P1 | Database connectivity problems |
| [API Latency High](./api-latency.md) | P3 | API response times degraded |
| [Queue Backlog](./queue-backlog.md) | P2 | Task queue growing beyond threshold |

## Severity Levels

| Level | Description | Response Time |
|-------|-------------|---------------|
| P1 | Critical - System down | 15 minutes |
| P2 | High - Major feature impacted | 1 hour |
| P3 | Medium - Degraded performance | 4 hours |
| P4 | Low - Minor issue | Next business day |

## On-Call Procedures

1. Check the alert in monitoring dashboard
2. Identify the relevant runbook
3. Follow the runbook steps
4. Escalate if not resolved within SLA
5. Update incident ticket with resolution

## Contact Information

- **Slack**: #agent-suite-alerts
- **PagerDuty**: Agent Suite On-Call
- **Escalation**: Platform Engineering Team
