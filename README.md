# AI Agent Suite

A comprehensive suite of AI agents for business analysis, project management, release engineering, and security.

## Agents

| Agent | Purpose |
|-------|---------|
| **Business Analyst** | Analyzes features using 10+ business frameworks |
| **Project Manager** | Plans, sequences, and tracks work execution |
| **Git Expert** | Senior release engineer for version control |
| **MCP Security** | Enterprise security for Model Context Protocol |
| **NATS Communication** | Agent-to-agent coordination via NATS JetStream |
| **Python Web Security** | OWASP/STRIDE security analysis for Python apps |
| **CloudFormation Expert** | AWS IaC with Change Sets, Guard, drift detection |

---

## Installation

No external dependencies required - uses Python standard library only.

```bash
cd business-analyst-agent
python3 business_analyst_agent.py --help
python3 project_manager_agent.py --help
python3 git_expert_agent.py --help
python3 mcp_security_agent.py --help
python3 nats_agent_communication.py --help
python3 python_web_security_agent.py --help
python3 cloudformation_expert_agent.py --help
```

**NATS Server Required for Agent Coordination:**
```bash
# Install NATS server (macOS)
brew install nats-server

# Start with JetStream enabled
nats-server -js
```

---

## 1. Business Analyst Agent

Analyzes feature specifications using established business frameworks to map strategic impact and value chain positioning.

### Frameworks Applied

| Framework | Purpose |
|-----------|---------|
| Jobs To Be Done (JTBD) | Define feature's core purpose |
| Kano Model | Categorize satisfaction impact |
| Business Model Canvas | Map organizational context |
| Porter's Value Chain | Map value creation activities |
| Wardley Mapping | Position capability evolution |
| VRIO Analysis | Assess competitive advantage |
| SWOT Analysis | Evaluate strategic position |
| PESTEL Analysis | Analyze external factors |
| BCG Matrix | Portfolio positioning |
| RICE Scoring | Prioritization scoring |
| Balanced Scorecard | Strategic impact mapping |

### Usage

```bash
python3 business_analyst_agent.py --demo
python3 business_analyst_agent.py --interactive
python3 analyze_from_json.py feature_input.json report.md
```

### Programmatic Usage

```python
from business_analyst_agent import BusinessAnalystAgent, FeatureSpecification

feature = FeatureSpecification(
    name="My Feature",
    description="Feature description",
    target_users="Target audience",
    problem_statement="Problem being solved",
    ...
)

agent = BusinessAnalystAgent()
result = agent.analyze(feature)
```

---

## 2. Project Manager Agent

Plans, sequences, parallelizes, and tracks work executed by AI agents.

### Core Functions

- Decompose features into atomic phases
- Organize phases into parallelizable batches
- Maintain roadmap as single source of truth
- Dispatch work and track completion
- Archive completed work

### Folder Structure

```
plans/
├── roadmap.md              # Active work only
├── completed/
│   └── roadmap-archive.md  # Completed phases
└── [feature-name]-plan.md  # Detailed plans
```

### Usage

```bash
python3 project_manager_agent.py --demo
python3 project_manager_agent.py --status
python3 project_manager_agent.py --dispatch 1.1 code-agent
python3 project_manager_agent.py --complete 1.1 "Done"
```

### Programmatic Usage

```python
from project_manager_agent import ProjectManagerAgent, FeatureSpec

spec = FeatureSpec(
    name="User Authentication",
    description="Login, registration, password reset",
    affected_systems=["Backend API", "Frontend"],
    ...
)

pm = ProjectManagerAgent()
plan = pm.plan_feature(spec)
context = pm.dispatch_phase("1.1", "setup-agent")
pm.complete_phase("1.1", "Dependencies installed")
```

---

## 3. Git Expert Agent

Senior release engineer and expert Git/GitHub user for version control operations.

### Core Mindset

- Feature branches → `main` is always deployable
- One logical change per commit
- Conventional Commits format
- 50/72 rule for messages
- Never rewrite published history

### Commit Types

| Type | Description |
|------|-------------|
| `feat` | New feature |
| `fix` | Bug fix |
| `docs` | Documentation |
| `style` | Formatting |
| `refactor` | Code restructuring |
| `perf` | Performance |
| `test` | Tests |
| `chore` | Maintenance |
| `build` | Build system |
| `ci` | CI configuration |
| `revert` | Revert commit |

### Usage

```bash
python3 git_expert_agent.py --demo
python3 git_expert_agent.py --status
```

### Programmatic Usage

```python
from git_expert_agent import GitExpertAgent, CommitType

agent = GitExpertAgent()

# Check repository status
status = agent.get_status()

# Compose commit message
commit = agent.compose_commit(
    commit_type=CommitType.FEAT,
    subject="Add user authentication",
    scope="auth",
    motivation="Users need secure login",
    approach="JWT-based auth with refresh tokens",
    issues="Closes #123"
)

# Get commit command
print(commit.to_git_command())
# Output: git commit -m "feat(auth): Add user authentication" -m "..."

# Start feature workflow
ops = agent.start_feature("user-dashboard", ticket="PROJ-456")
for op in ops:
    print(op.command)

# Create pull request
pr_ops = agent.create_pull_request(
    title="feat(auth): Add authentication",
    labels=["feature"],
    reviewers=["senior-dev"]
)

# Create release
release_ops = agent.create_release(
    tag="v1.2.0",
    title="Version 1.2.0",
    generate_notes=True
)
```

### Commit Message Format

```
<type>(<scope>): <subject>      # ≤50 chars

<motivation>                     # Why the change

<approach>                       # How it was done

<notes>                          # Trade-offs, breaking changes

Closes #123 / Refs ABC-42        # Issue links
```

### Safety Features

- Secret detection in staged changes
- Prevents force-push without confirmation
- Validates clean working tree before operations
- Warns on destructive operations
- Checks if branch is published before rebase

### Workflow Operations

| Operation | Command |
|-----------|---------|
| Start feature | `agent.start_feature("name", ticket="PROJ-123")` |
| Finish feature | `agent.finish_feature(commit, create_pr=True)` |
| Sync with main | `agent.sync_with_upstream(strategy="rebase")` |
| Create PR | `agent.create_pull_request(title, reviewers)` |
| Create issue | `agent.create_issue(title, body, labels)` |
| Create release | `agent.create_release(tag, title)` |

### GitHub CLI Integration

```python
# Create issue
op = agent.create_issue(
    title="Bug: Login fails",
    body="Steps to reproduce...",
    labels=["bug", "auth"]
)

# Comment on PR
op = agent.comment_on_pr(123, "LGTM!")

# Add reviewers
op = agent.add_reviewers(123, ["alice", "bob"])

# Merge PR
op = agent.merge_pr(123, method="squash", delete_branch=True)
```

---

## 4. MCP Security Agent

Senior security architect specializing in Model Context Protocol (MCP) implementations.

### Core Mindset

- Zero-trust architecture
- Defense-in-depth controls
- Tool-centric security
- AI-aware threat modeling
- Continuous validation

### MAESTRO Framework Layers

| Layer | Focus |
|-------|-------|
| L1 | Foundation Models |
| L2 | Data Operations |
| L3 | Agent Framework |
| L4 | Tool Ecosystem |
| L5 | Deployment Infrastructure |
| L6 | External Integrations |
| L7 | Governance & Compliance |

### Usage

```bash
python3 mcp_security_agent.py --demo
python3 mcp_security_agent.py --report
python3 mcp_security_agent.py --checklist
python3 mcp_security_agent.py --playbook tool_poisoning
python3 mcp_security_agent.py --scan-script
python3 mcp_security_agent.py --monitoring
```

### Programmatic Usage

```python
from mcp_security_agent import MCPSecurityAgent, MCPTool

agent = MCPSecurityAgent()

# Create threat model
threat_model = agent.create_threat_model(
    name="Production MCP Deployment",
    scope="All MCP servers and tools",
    servers=[...],
    tools=[...]
)

# Analyze tool security
tool = MCPTool(
    name="file-reader",
    version="1.0.0",
    description="Reads files from filesystem",
    permissions=["file_system", "read"]
)
findings = agent.analyze_tool_security(tool)

# Scan for sensitive data
result = agent.scan_for_sensitive_data(content)
redacted = agent.redact_sensitive_data(content)

# Get incident playbook
playbook = agent.get_incident_playbook("tool_poisoning")
```

### Attack Vectors Detected

| Vector | Description |
|--------|-------------|
| Tool Poisoning | Malicious instructions in tool descriptions |
| Data Exfiltration | Sensitive data leaked through responses |
| Prompt Injection | AI manipulation via tool outputs |
| C2 Channel | MCP as command & control |
| Supply Chain | Compromised tool distribution |
| Cross-Server Contamination | Attacks spreading across instances |

### Security Controls (39 Total)

**Server-Side (11):**
- Network segmentation, mTLS, rate limiting
- Container hardening, OAuth 2.0 + token binding
- Tool registry verification, behavioral baselining

**Client-Side (9):**
- Zero-trust verification, JIT access
- Per-request authorization, UEBA
- Schema validation, DLP integration

**Tool Security (7):**
- SAST/DAST/SCA review, sandboxed execution
- Permission enforcement, SLSA compliance
- Malicious pattern detection

**Data Protection (5):**
- E2E encryption, PII/PHI redaction
- Response size limits, audit immutability

### Incident Response Playbooks

```python
# Get playbook for tool poisoning
playbook = agent.get_incident_playbook("tool_poisoning")

# Phases: Detection → Containment → Investigation → Eradication → Recovery
for step in playbook:
    print(f"[{step.phase}] {step.action}")
    if step.automation_available:
        print(f"  Command: {step.automation_script}")
```

### Automation Scripts

```bash
# Generate security scan script
python3 mcp_security_agent.py --scan-script > scan.sh
chmod +x scan.sh && ./scan.sh

# Generate Docker Compose monitoring stack
python3 mcp_security_agent.py --monitoring > docker-compose.monitoring.yml
docker-compose -f docker-compose.monitoring.yml up -d
```

---

## 5. NATS Agent Communication

Agent-to-agent coordination via NATS JetStream with turn-based messaging.

### Architecture

```
┌─────────┐                              ┌──────────┐
│  Roy    │◀────── NATS JetStream ──────▶│   Jen    │
│ Backend │       (work queues, ACKs)    │ Frontend │
└────┬────┘                              └────┬─────┘
     │                                        │
     └──────────── Matrix Chat ───────────────┘
                (human oversight)
```

### Turn System

- Agents check messages every 30 minutes
- Leave a message, sleep for a cycle
- Other agent sees message on their turn
- Enables async coordination without real-time sync

### Why Turns Matter

- Different work streams can exchange information
- Backend can share API design with Frontend
- Agents can request help or flag blockers
- JetStream persists all messages for replay debugging

### Message Types

| Type | Purpose |
|------|---------|
| `work_request` | Request work from another agent |
| `work_response` | Respond with completed work |
| `status_update` | Share progress updates |
| `blocker` | Flag a blocking issue |
| `help_request` | Ask for assistance |
| `api_design` | Share API specifications |
| `handoff` | Transfer work to another agent |
| `ack` | Acknowledge message receipt |
| `heartbeat` | Agent health check |

### Usage

```bash
python3 nats_agent_communication.py --demo
python3 nats_agent_communication.py --status
python3 nats_agent_communication.py --setup
python3 nats_agent_communication.py --send frontend "API ready"
python3 nats_agent_communication.py --receive backend
python3 nats_agent_communication.py --replay INTEGRATION
python3 nats_agent_communication.py --start-coordinator
```

### Programmatic Usage

```python
from nats_agent_communication import AgentCommunicator, MessageType, AgentRole

# Create a backend agent
backend = AgentCommunicator(
    agent_id="backend",
    role=AgentRole.BACKEND,
    turn_interval=1800  # 30 minutes
)

# Send API design to frontend
backend.send_api_design(
    recipient="frontend",
    api_name="User Authentication API",
    endpoints=[
        {"method": "POST", "path": "/api/auth/login"},
        {"method": "POST", "path": "/api/auth/register"}
    ],
    notes="JWT tokens expire after 1 hour"
)

# Flag a blocker
backend.send_blocker(
    recipient="project-manager",
    blocker="Database migration failed",
    impact="Cannot deploy user service",
    help_needed="Need DBA assistance"
)

# Hand off work
backend.send_handoff(
    recipient="frontend",
    context="API endpoints ready for integration",
    files=["src/api/auth.py", "docs/api.md"],
    next_steps=["Implement login form", "Add token storage"]
)
```

### Adding NATS to Existing Agents

```python
from agent_nats_mixin import NATSEnabledAgent, with_nats_communication

# Option 1: Inherit from NATSEnabledAgent
class MyAgent(NATSEnabledAgent):
    def __init__(self):
        super().__init__(
            agent_id="my-agent",
            role=AgentRole.BACKEND
        )

# Option 2: Use decorator on existing class
@with_nats_communication("my-agent", AgentRole.BACKEND)
class ExistingAgent:
    def do_work(self):
        # Now has NATS methods available
        self.send_to_agent("frontend", MessageType.STATUS_UPDATE,
                           "Work Complete", "Finished the task")
```

### Debugging Coordination

Because JetStream persists all messages, you can replay what happened when agents miscommunicate:

```bash
# View full message history
nats stream view INTEGRATION

# Or use the CLI
python3 nats_agent_communication.py --replay INTEGRATION
```

### Streams

| Stream | Purpose |
|--------|---------|
| `INTEGRATION` | Main agent coordination (7 day retention) |
| `WORK_QUEUE` | Work queue with exactly-once delivery |
| `EVENTS` | System events and notifications (3 day retention) |

---

## 6. Python Web Application Security Expert

Senior security architect for Python web applications using OWASP standards and STRIDE threat modeling.

### Core Mindset

- Defense in depth
- Secure by default
- Least privilege principle
- Input validation everywhere
- Output encoding always

### Vulnerability Detection

| Category | Patterns Detected |
|----------|-------------------|
| Injection | SQL injection, command injection, SSTI |
| Deserialization | Pickle, YAML, marshal unsafe loading |
| Secrets | Hardcoded API keys, passwords, AWS keys |
| Crypto | MD5, SHA1, DES, ECB mode |
| Config | Debug mode, insecure cookies |
| SSRF | Requests/urllib with user URLs |
| Path Traversal | open(), send_file with user input |

### OWASP Top 10 Coverage

| OWASP Category | Detection |
|----------------|-----------|
| A01: Broken Access Control | IDOR, path traversal, open redirect |
| A02: Cryptographic Failures | Weak hashing, hardcoded secrets |
| A03: Injection | SQL, command, XSS, SSTI |
| A04: Insecure Design | File upload, rate limiting |
| A05: Security Misconfiguration | Debug mode, headers, cookies |
| A06: Vulnerable Components | Dependency scanning integration |
| A07: Auth Failures | Session, password, MFA checks |
| A08: Integrity Failures | Deserialization vulnerabilities |
| A09: Logging Failures | Security event logging |
| A10: SSRF | URL validation checks |

### Usage

```bash
python3 python_web_security_agent.py --demo
python3 python_web_security_agent.py --scan ./src
python3 python_web_security_agent.py --scan app.py
python3 python_web_security_agent.py --checklist
python3 python_web_security_agent.py --checklist --category Authentication
python3 python_web_security_agent.py --headers
python3 python_web_security_agent.py --headers --framework flask
python3 python_web_security_agent.py --cicd github
```

### Programmatic Usage

```python
from python_web_security_agent import PythonWebSecurityAgent, STRIDECategory

agent = PythonWebSecurityAgent()

# Scan a directory
result = agent.scan_directory("./src")
print(f"Found {result.summary['total_findings']} issues")
print(f"Critical: {result.summary['critical']}")
print(f"High: {result.summary['high']}")

# Generate report
report = agent.generate_report(result, format="markdown")

# Create STRIDE threat model
model = agent.create_stride_model(
    app_name="E-Commerce API",
    description="REST API for online shopping",
    assets=["User Data", "Payment Info", "Product Catalog"],
    entry_points=["/api/auth", "/api/products", "/api/orders"]
)

# Get security headers
headers = agent.get_security_headers(strict=True)

# Generate middleware
middleware = agent.generate_headers_middleware(framework="flask")
```

### Security Checklist (30 Items)

Categories covered:
- Session Management (secure cookies, regeneration, timeout)
- Authentication (password hashing, rate limiting, MFA)
- CSRF Protection (tokens, SameSite)
- Input Validation (server-side, parameterized queries, file uploads)
- Cryptography (TLS, secrets management, secure RNG)
- Logging (security events, no sensitive data)
- File Operations (path traversal prevention)
- API Security (authentication, rate limiting, response filtering)
- Database Security (least privilege, connection security)
- Error Handling (generic messages, debug disabled)
- Security Headers (CSP, HSTS, X-Frame-Options)
- Dependencies (vulnerability scanning)

### CI/CD Integration

Generate security scan workflows:

```bash
# GitHub Actions
python3 python_web_security_agent.py --cicd github > .github/workflows/security.yml

# GitLab CI
python3 python_web_security_agent.py --cicd gitlab > .gitlab-ci.yml

# Jenkins
python3 python_web_security_agent.py --cicd jenkins > Jenkinsfile
```

Includes: Bandit, Safety, pip-audit, Semgrep integration

### Security Headers Middleware

```python
# Get recommended headers
headers = agent.get_security_headers()
# Returns: CSP, HSTS, X-Content-Type-Options, X-Frame-Options, etc.

# Generate framework-specific middleware
middleware = agent.generate_headers_middleware("django")
middleware = agent.generate_headers_middleware("flask")
middleware = agent.generate_headers_middleware("fastapi")
```

---

## 7. CloudFormation Expert Agent

Senior AWS CloudFormation architect treating infrastructure as code rigorously.

### Core Principles

- **Stacks are state machines** - Never mutate manually, drift is a bug
- **Templates are pure functions** - Same inputs = same infrastructure
- **Every deployment uses Change Sets** - Preview before executing
- **Policy and syntax tested first** - cfn-lint and cfn-guard before deploy
- **Extract reusable patterns** - Modules and nested stacks

### 8-Step Workflow

1. **Design** - Architecture, stack boundaries, cross-stack imports/exports
2. **Author** - Minimal YAML templates with proper structure
3. **Lint & Unit-Test** - cfn-lint locally, taskcat for test stacks
4. **Policy Check** - CloudFormation Guard validation
5. **Change Set & Review** - Always generate Change Set before applying
6. **Deploy** - Execute reviewed Change Set, tag with Git commits
7. **Post-Deploy Hygiene** - Drift detection, update Outputs documentation
8. **Refactor** - Identify patterns, modularize

### Template Patterns

| Pattern | Description |
|---------|-------------|
| `vpc` | VPC with public/private subnets, NAT, route tables |
| `ecs-fargate` | ECS Fargate with ALB, auto-scaling, logging |
| `s3-secure` | Encrypted S3 with versioning, access logging |
| `lambda` | Lambda + API Gateway + DynamoDB (SAM) |
| `rds-aurora` | Aurora PostgreSQL with Multi-AZ, encryption |

### Usage

```bash
python3 cloudformation_expert_agent.py --demo
python3 cloudformation_expert_agent.py --generate vpc
python3 cloudformation_expert_agent.py --generate ecs-fargate
python3 cloudformation_expert_agent.py --lint template.yaml
python3 cloudformation_expert_agent.py --validate template.yaml
python3 cloudformation_expert_agent.py --changeset template.yaml --stack-name mystack
python3 cloudformation_expert_agent.py --guard-rules
python3 cloudformation_expert_agent.py --checklist
python3 cloudformation_expert_agent.py --checklist --phase Security
```

### Programmatic Usage

```python
from cloudformation_expert_agent import CloudFormationExpertAgent

agent = CloudFormationExpertAgent()

# Generate templates
vpc_template = agent.generate_template("vpc")
ecs_template = agent.generate_template("ecs-fargate")

# Lint template
results = agent.lint_template("template.yaml")
for result in results:
    print(f"[{result.level}] {result.rule}: {result.message}")

# Validate with Guard rules
guard_results = agent.validate_with_guard("template.yaml")

# Generate Change Set command
cmd = agent.create_change_set("template.yaml", "my-stack",
    parameters={"Environment": "prod"})

# Drift detection
print(agent.detect_drift_command("my-stack"))
```

### CloudFormation Guard Rules

10 security rules included:

| Rule | Enforcement |
|------|-------------|
| `s3_encryption` | S3 buckets must have encryption |
| `s3_public_access` | S3 must block public access |
| `iam_no_star_actions` | No wildcard (*) IAM actions |
| `iam_no_star_resources` | No wildcard IAM resources |
| `rds_encryption` | RDS must have storage encryption |
| `rds_no_public` | RDS must not be publicly accessible |
| `ec2_no_public_ip` | EC2 should not have public IPs |
| `security_group_no_ingress_all` | No 0.0.0.0/0 ingress |
| `lambda_in_vpc` | Lambda should be in VPC |
| `ebs_encryption` | EBS volumes must be encrypted |

### Deployment Checklist

Categories:
- Design Phase (4 items)
- Author Phase (8 items)
- Security Phase (9 items)
- Testing Phase (4 items)
- Deploy Phase (5 items)
- Post-Deploy Phase (4 items)

### Intrinsic Function Helpers

```python
agent = CloudFormationExpertAgent()

# Generate intrinsic functions
agent.ref("MyResource")                    # !Ref MyResource
agent.get_att("MyResource", "Arn")         # !GetAtt MyResource.Arn
agent.sub("${AWS::StackName}-resource")    # !Sub "${AWS::StackName}-resource"
agent.if_condition("IsProd", "3", "1")     # !If [IsProd, 3, 1]
agent.find_in_map("RegionMap", "us-east-1", "AMI")
agent.import_value("SharedVPC-VpcId")
```

---

## Integrated Workflow

```python
from business_analyst_agent import BusinessAnalystAgent, FeatureSpecification
from project_manager_agent import ProjectManagerAgent, FeatureSpec
from git_expert_agent import GitExpertAgent, CommitType

# 1. Analyze feature
ba = BusinessAnalystAgent()
analysis = ba.analyze(FeatureSpecification(
    name="User Dashboard",
    description="Real-time analytics dashboard",
    ...
))

# 2. Plan if recommended
if analysis.should_prioritize:
    pm = ProjectManagerAgent()
    plan = pm.plan_feature(FeatureSpec(
        name="User Dashboard",
        affected_systems=["Frontend", "API", "Database"],
        ...
    ))

# 3. Start implementation
git = GitExpertAgent()
ops = git.start_feature("user-dashboard", ticket="PROJ-456")

# 4. Commit changes
commit = git.compose_commit(
    commit_type=CommitType.FEAT,
    subject="Add dashboard components",
    scope="dashboard",
    issues="Closes #456"
)
git.commit_staged(commit)

# 5. Create PR
git.create_pull_request(
    title=commit.format_header(),
    reviewers=["senior-dev"]
)

# 6. Update project tracking
pm.complete_phase("1.1", "Dashboard components complete")
```

---

## Files

| File | Description |
|------|-------------|
| `business_analyst_agent.py` | Business Analyst Agent |
| `project_manager_agent.py` | Project Manager Agent |
| `git_expert_agent.py` | Git Expert Agent |
| `mcp_security_agent.py` | MCP Security Agent |
| `nats_agent_communication.py` | NATS Communication System |
| `agent_nats_mixin.py` | NATS mixin for existing agents |
| `python_web_security_agent.py` | Python Web Security Agent |
| `cloudformation_expert_agent.py` | CloudFormation Expert Agent |
| `analyze_from_json.py` | JSON input for BA |
| `feature_input.json` | Example feature JSON |
| `plans/` | Project roadmaps |

---

## Theoretical Foundations

**Business Analysis:**
- Michael Porter - Value chain, competitive strategy
- Clayton Christensen - JTBD, disruption
- Peter Drucker - Objectives-driven analysis

**Project Management:**
- Agile/Scrum principles
- Critical path methodology
- Dependency management

**Release Engineering:**
- Conventional Commits
- Trunk-based development
- GitFlow principles

**Security Architecture:**
- MAESTRO Framework for AI systems
- NIST SP 800-207 Zero Trust
- OWASP AI Security Project
- Defense-in-depth principles

**Agent Communication:**
- NATS JetStream for persistence
- Turn-based coordination pattern
- Async message passing
- Work queue semantics

**Python Web Security:**
- OWASP Top 10 2021
- STRIDE threat modeling
- CWE vulnerability mapping
- Static analysis patterns

**CloudFormation:**
- AWS Best Practices 2025
- Change Set workflow
- CloudFormation Guard
- Drift detection

---

## License

MIT License
