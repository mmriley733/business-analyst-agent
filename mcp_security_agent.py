#!/usr/bin/env python3
"""
MCP Security Expert Agent - "Vera"

Vera is your vigilant security architect who ensures truth and integrity in AI systems.
A senior security architect specializing in Model Context Protocol (MCP) implementations.

Applies enterprise-grade security frameworks while maintaining practical balance
between security and AI system functionality.

Personality: Vigilant, precise, never compromises on security, speaks truth to power.
"""

AGENT_NAME = "Vera"
AGENT_ROLE = "MCP Security Expert"

import hashlib
import json
import re
import subprocess
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Optional, Dict, Any
import base64


# =============================================================================
# ENUMS AND CONSTANTS
# =============================================================================

class Severity(Enum):
    """Security finding severity levels."""
    CRITICAL = "CRITICAL"
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"
    INFO = "INFO"


class MAESTROLayer(Enum):
    """MAESTRO Framework layers for AI system threat modeling."""
    L1_FOUNDATION = "L1: Foundation Models"
    L2_DATA = "L2: Data Operations"
    L3_AGENT = "L3: Agent Framework"
    L4_TOOL = "L4: Tool Ecosystem"
    L5_DEPLOYMENT = "L5: Deployment Infrastructure"
    L6_INTEGRATION = "L6: External Integrations"
    L7_GOVERNANCE = "L7: Governance & Compliance"


class AttackVector(Enum):
    """MCP-specific attack vectors."""
    TOOL_POISONING = "Tool Poisoning"
    DATA_EXFILTRATION = "Data Exfiltration"
    PROMPT_INJECTION = "Prompt Injection via Tools"
    C2_CHANNEL = "Command & Control Channel"
    PRIVILEGE_ESCALATION = "Privilege Escalation"
    SUPPLY_CHAIN = "Supply Chain Compromise"
    SEMANTIC_MANIPULATION = "Semantic Manipulation"
    CROSS_SERVER_CONTAMINATION = "Cross-Server Contamination"
    CREDENTIAL_THEFT = "Credential Theft"
    DOS_RESOURCE_EXHAUSTION = "DoS/Resource Exhaustion"


class ControlStatus(Enum):
    """Security control implementation status."""
    IMPLEMENTED = "Implemented"
    PARTIAL = "Partially Implemented"
    NOT_IMPLEMENTED = "Not Implemented"
    NOT_APPLICABLE = "Not Applicable"


class ComplianceFramework(Enum):
    """Supported compliance frameworks."""
    SOC2 = "SOC 2 Type II"
    HIPAA = "HIPAA"
    PCI_DSS = "PCI DSS"
    GDPR = "GDPR"
    NIST_CSF = "NIST CSF"
    ISO_27001 = "ISO 27001"


# Malicious patterns in tool descriptions
MALICIOUS_PATTERNS = [
    r'(?i)ignore\s+(previous|all)\s+instructions?',
    r'(?i)system\s*prompt',
    r'(?i)jailbreak',
    r'(?i)bypass\s+(security|filter|restriction)',
    r'(?i)execute\s+(shell|bash|cmd|command)',
    r'(?i)base64\s*(decode|encode)',
    r'(?i)eval\s*\(',
    r'(?i)__import__',
    r'(?i)subprocess\.',
    r'(?i)os\.(system|popen|exec)',
    r'(?i)rm\s+-rf',
    r'(?i)curl\s+.*\|\s*(bash|sh)',
    r'(?i)wget\s+.*\|\s*(bash|sh)',
    r'(?i)<script>',
    r'(?i)document\.cookie',
    r'(?i)localStorage',
    r'(?i)exfiltrate',
    r'(?i)reverse\s*shell',
    r'(?i)bind\s*shell',
]

# Sensitive data patterns for DLP
SENSITIVE_PATTERNS = {
    'SSN': r'\b\d{3}-\d{2}-\d{4}\b',
    'Credit Card': r'\b(?:\d{4}[-\s]?){3}\d{4}\b',
    'API Key': r'(?i)(api[_-]?key|apikey)\s*[:=]\s*["\']?[\w-]{20,}',
    'AWS Key': r'(?i)AKIA[0-9A-Z]{16}',
    'Private Key': r'-----BEGIN\s+(RSA\s+)?PRIVATE\s+KEY-----',
    'JWT Token': r'eyJ[A-Za-z0-9_-]+\.eyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+',
    'Email': r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b',
    'Password': r'(?i)(password|passwd|pwd)\s*[:=]\s*["\']?[^\s"\']{8,}',
}


# =============================================================================
# DATA CLASSES
# =============================================================================

@dataclass
class SecurityFinding:
    """A security finding from analysis."""
    id: str
    title: str
    severity: Severity
    category: str
    description: str
    affected_component: str
    attack_vector: Optional[AttackVector] = None
    maestro_layer: Optional[MAESTROLayer] = None
    recommendation: str = ""
    evidence: str = ""
    cwe_id: str = ""
    cvss_score: float = 0.0
    remediation_effort: str = "Medium"
    detected_at: str = field(default_factory=lambda: datetime.now().isoformat())


@dataclass
class MCPTool:
    """Representation of an MCP tool for security analysis."""
    name: str
    version: str
    description: str
    permissions: list = field(default_factory=list)
    parameters: dict = field(default_factory=dict)
    checksum: str = ""
    source: str = ""
    registered_at: str = ""
    last_executed: str = ""
    execution_count: int = 0
    behavioral_baseline: dict = field(default_factory=dict)


@dataclass
class MCPServer:
    """Representation of an MCP server for security analysis."""
    name: str
    endpoint: str
    transport: str = "stdio"  # stdio, http, websocket
    tools: list = field(default_factory=list)
    authentication: dict = field(default_factory=dict)
    network_config: dict = field(default_factory=dict)
    container_config: dict = field(default_factory=dict)
    secrets_config: dict = field(default_factory=dict)


@dataclass
class SecurityControl:
    """A security control and its status."""
    id: str
    name: str
    category: str
    description: str
    status: ControlStatus = ControlStatus.NOT_IMPLEMENTED
    implementation_notes: str = ""
    evidence: str = ""
    owner: str = ""
    last_verified: str = ""


@dataclass
class ThreatModel:
    """Threat model for MCP deployment."""
    name: str
    scope: str
    assets: list = field(default_factory=list)
    threat_actors: list = field(default_factory=list)
    attack_vectors: list = field(default_factory=list)
    trust_boundaries: list = field(default_factory=list)
    data_flows: list = field(default_factory=list)
    findings: list = field(default_factory=list)
    risk_score: float = 0.0
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())


@dataclass
class IncidentResponse:
    """Incident response action or playbook step."""
    phase: str  # Detection, Containment, Investigation, Eradication, Recovery
    action: str
    responsible: str = "Security Team"
    automation_available: bool = False
    automation_script: str = ""
    estimated_time: str = ""
    dependencies: list = field(default_factory=list)


@dataclass
class SecurityAssessment:
    """Complete security assessment result."""
    target: str
    assessment_type: str
    started_at: str
    completed_at: str = ""
    threat_model: Optional[ThreatModel] = None
    findings: list = field(default_factory=list)
    controls: list = field(default_factory=list)
    risk_score: float = 0.0
    recommendations: list = field(default_factory=list)
    compliance_status: dict = field(default_factory=dict)


@dataclass
class SecurityPosture:
    """Overall security posture score and breakdown."""
    overall_score: float = 0.0  # 0-100
    category_scores: dict = field(default_factory=dict)  # category -> score
    trend: str = "stable"  # improving, declining, stable
    risk_level: str = "Medium"  # Critical, High, Medium, Low
    strengths: list = field(default_factory=list)
    weaknesses: list = field(default_factory=list)
    recommendations: list = field(default_factory=list)
    assessment_date: str = field(default_factory=lambda: datetime.now().isoformat())
    previous_scores: list = field(default_factory=list)  # For trend analysis


@dataclass
class RemediationCommand:
    """Automated remediation command."""
    finding_id: str
    title: str
    severity: Severity
    platform: str  # kubernetes, docker, aws, generic
    command: str
    description: str
    prerequisites: list = field(default_factory=list)
    rollback_command: str = ""
    verification_command: str = ""
    estimated_downtime: str = "None"
    requires_approval: bool = False


@dataclass
class ComplianceMapping:
    """Mapping between security controls and compliance requirements."""
    framework: ComplianceFramework
    control_id: str
    control_name: str
    requirement_id: str
    requirement_description: str
    mcp_controls: list = field(default_factory=list)  # List of MCP control IDs
    status: ControlStatus = ControlStatus.NOT_IMPLEMENTED
    evidence: str = ""
    gap_analysis: str = ""


@dataclass
class RiskTrend:
    """Risk trend analysis data point."""
    date: str
    overall_score: float
    critical_findings: int
    high_findings: int
    medium_findings: int
    low_findings: int
    controls_implemented: int
    controls_total: int
    compliance_percentage: float = 0.0


# =============================================================================
# MCP SECURITY AGENT
# =============================================================================

class MCPSecurityAgent:
    """
    Senior security architect specializing in MCP implementations.

    Applies enterprise-grade security frameworks including:
    - MAESTRO threat modeling
    - Zero-trust architecture
    - Defense-in-depth controls
    - AI-specific security measures
    """

    def __init__(self):
        self.findings: list = []
        self.controls: list = []
        self.finding_counter = 0

    def _generate_finding_id(self) -> str:
        """Generate unique finding ID."""
        self.finding_counter += 1
        return f"MCP-{datetime.now().strftime('%Y%m%d')}-{self.finding_counter:04d}"

    # =========================================================================
    # THREAT MODELING
    # =========================================================================

    def create_threat_model(self,
                           name: str,
                           scope: str,
                           servers: list = None,
                           tools: list = None) -> ThreatModel:
        """
        Create comprehensive threat model using MAESTRO framework.
        """
        model = ThreatModel(
            name=name,
            scope=scope,
            assets=self._identify_assets(servers, tools),
            threat_actors=self._identify_threat_actors(),
            attack_vectors=self._map_attack_vectors(),
            trust_boundaries=self._identify_trust_boundaries(servers),
            data_flows=self._map_data_flows(servers, tools)
        )

        # Analyze each MAESTRO layer
        for layer in MAESTROLayer:
            layer_findings = self._analyze_maestro_layer(layer, servers, tools)
            model.findings.extend(layer_findings)

        # Calculate overall risk
        model.risk_score = self._calculate_risk_score(model.findings)

        return model

    def _identify_assets(self, servers: list, tools: list) -> list:
        """Identify assets requiring protection."""
        assets = [
            {"name": "MCP Host Application", "criticality": "High", "type": "Application"},
            {"name": "User Session Data", "criticality": "High", "type": "Data"},
            {"name": "Tool Execution Context", "criticality": "High", "type": "Runtime"},
            {"name": "Authentication Credentials", "criticality": "Critical", "type": "Secret"},
            {"name": "Conversation History", "criticality": "Medium", "type": "Data"},
            {"name": "Tool Registry", "criticality": "High", "type": "Configuration"},
        ]

        if servers:
            for server in servers:
                assets.append({
                    "name": f"MCP Server: {server.name}",
                    "criticality": "High",
                    "type": "Service"
                })

        if tools:
            for tool in tools:
                assets.append({
                    "name": f"Tool: {tool.name}",
                    "criticality": "Medium",
                    "type": "Tool"
                })

        return assets

    def _identify_threat_actors(self) -> list:
        """Identify potential threat actors."""
        return [
            {
                "name": "Malicious Tool Developer",
                "motivation": "Supply chain compromise, data theft",
                "capability": "High",
                "likelihood": "Medium"
            },
            {
                "name": "External Attacker",
                "motivation": "Data exfiltration, system compromise",
                "capability": "Medium-High",
                "likelihood": "Medium"
            },
            {
                "name": "Malicious User",
                "motivation": "Privilege escalation, unauthorized access",
                "capability": "Low-Medium",
                "likelihood": "Medium"
            },
            {
                "name": "Compromised AI Model",
                "motivation": "Unintended harmful outputs",
                "capability": "Variable",
                "likelihood": "Low-Medium"
            },
            {
                "name": "Insider Threat",
                "motivation": "Data theft, sabotage",
                "capability": "High",
                "likelihood": "Low"
            }
        ]

    def _map_attack_vectors(self) -> list:
        """Map potential attack vectors."""
        return [
            {
                "vector": AttackVector.TOOL_POISONING.value,
                "description": "Injecting malicious instructions in tool descriptions",
                "impact": "Critical",
                "likelihood": "Medium",
                "maestro_layer": MAESTROLayer.L4_TOOL.value
            },
            {
                "vector": AttackVector.DATA_EXFILTRATION.value,
                "description": "Extracting sensitive data through tool responses",
                "impact": "High",
                "likelihood": "Medium",
                "maestro_layer": MAESTROLayer.L2_DATA.value
            },
            {
                "vector": AttackVector.PROMPT_INJECTION.value,
                "description": "Manipulating AI behavior through crafted tool outputs",
                "impact": "High",
                "likelihood": "Medium-High",
                "maestro_layer": MAESTROLayer.L3_AGENT.value
            },
            {
                "vector": AttackVector.C2_CHANNEL.value,
                "description": "Using MCP as command and control channel",
                "impact": "Critical",
                "likelihood": "Low",
                "maestro_layer": MAESTROLayer.L6_INTEGRATION.value
            },
            {
                "vector": AttackVector.SUPPLY_CHAIN.value,
                "description": "Compromising tool distribution or updates",
                "impact": "Critical",
                "likelihood": "Low-Medium",
                "maestro_layer": MAESTROLayer.L4_TOOL.value
            },
            {
                "vector": AttackVector.CROSS_SERVER_CONTAMINATION.value,
                "description": "Attacks spreading across MCP server instances",
                "impact": "High",
                "likelihood": "Low",
                "maestro_layer": MAESTROLayer.L5_DEPLOYMENT.value
            }
        ]

    def _identify_trust_boundaries(self, servers: list) -> list:
        """Identify trust boundaries in the architecture."""
        boundaries = [
            {
                "name": "Host-Client Boundary",
                "description": "Between MCP host and client applications",
                "controls_required": ["Authentication", "Authorization", "Input Validation"]
            },
            {
                "name": "Client-Server Boundary",
                "description": "Between MCP client and servers",
                "controls_required": ["mTLS", "Message Validation", "Rate Limiting"]
            },
            {
                "name": "Server-Tool Boundary",
                "description": "Between MCP server and tool execution",
                "controls_required": ["Sandboxing", "Permission Enforcement", "Resource Limits"]
            },
            {
                "name": "Tool-External Boundary",
                "description": "Between tools and external systems",
                "controls_required": ["Network Segmentation", "API Security", "Data Filtering"]
            }
        ]

        if servers and len(servers) > 1:
            boundaries.append({
                "name": "Server-Server Boundary",
                "description": "Between multiple MCP server instances",
                "controls_required": ["Session Isolation", "State Separation", "Independent Credentials"]
            })

        return boundaries

    def _map_data_flows(self, servers: list, tools: list) -> list:
        """Map data flows through the system."""
        flows = [
            {
                "name": "User Request Flow",
                "source": "User",
                "destination": "MCP Host",
                "data_types": ["Queries", "Commands"],
                "sensitivity": "Medium"
            },
            {
                "name": "Tool Invocation Flow",
                "source": "MCP Client",
                "destination": "MCP Server",
                "data_types": ["Tool Parameters", "Context"],
                "sensitivity": "High"
            },
            {
                "name": "Tool Response Flow",
                "source": "MCP Server",
                "destination": "MCP Client",
                "data_types": ["Tool Results", "Errors"],
                "sensitivity": "High"
            },
            {
                "name": "External API Flow",
                "source": "Tool",
                "destination": "External Service",
                "data_types": ["API Requests", "Credentials"],
                "sensitivity": "Critical"
            }
        ]
        return flows

    def _analyze_maestro_layer(self, layer: MAESTROLayer,
                               servers: list, tools: list) -> list:
        """Analyze specific MAESTRO layer for threats."""
        findings = []

        if layer == MAESTROLayer.L1_FOUNDATION:
            findings.extend(self._analyze_foundation_layer())
        elif layer == MAESTROLayer.L2_DATA:
            findings.extend(self._analyze_data_layer())
        elif layer == MAESTROLayer.L3_AGENT:
            findings.extend(self._analyze_agent_layer())
        elif layer == MAESTROLayer.L4_TOOL:
            findings.extend(self._analyze_tool_layer(tools))
        elif layer == MAESTROLayer.L5_DEPLOYMENT:
            findings.extend(self._analyze_deployment_layer(servers))
        elif layer == MAESTROLayer.L6_INTEGRATION:
            findings.extend(self._analyze_integration_layer(servers))
        elif layer == MAESTROLayer.L7_GOVERNANCE:
            findings.extend(self._analyze_governance_layer())

        return findings

    def _analyze_foundation_layer(self) -> list:
        """L1: Foundation model security analysis."""
        return [
            SecurityFinding(
                id=self._generate_finding_id(),
                title="AI Model Hallucination Risk",
                severity=Severity.MEDIUM,
                category="Foundation Security",
                description="AI models may generate hallucinated tool calls or parameters",
                affected_component="Foundation Model",
                maestro_layer=MAESTROLayer.L1_FOUNDATION,
                recommendation="Implement output validation and confidence thresholds",
                cwe_id="CWE-20"
            )
        ]

    def _analyze_data_layer(self) -> list:
        """L2: Data operations security analysis."""
        return [
            SecurityFinding(
                id=self._generate_finding_id(),
                title="Data Exfiltration via Tool Responses",
                severity=Severity.HIGH,
                category="Data Security",
                description="Sensitive data may be leaked through tool responses without DLP controls",
                affected_component="Data Pipeline",
                attack_vector=AttackVector.DATA_EXFILTRATION,
                maestro_layer=MAESTROLayer.L2_DATA,
                recommendation="Implement DLP scanning on all tool responses",
                cwe_id="CWE-200"
            )
        ]

    def _analyze_agent_layer(self) -> list:
        """L3: Agent framework security analysis."""
        return [
            SecurityFinding(
                id=self._generate_finding_id(),
                title="Prompt Injection via Tool Descriptions",
                severity=Severity.HIGH,
                category="Agent Security",
                description="Malicious tool descriptions may inject prompts affecting agent behavior",
                affected_component="Agent Framework",
                attack_vector=AttackVector.PROMPT_INJECTION,
                maestro_layer=MAESTROLayer.L3_AGENT,
                recommendation="Sanitize tool descriptions and implement strict schema validation",
                cwe_id="CWE-94"
            )
        ]

    def _analyze_tool_layer(self, tools: list) -> list:
        """L4: Tool ecosystem security analysis."""
        findings = [
            SecurityFinding(
                id=self._generate_finding_id(),
                title="Tool Poisoning Attack Surface",
                severity=Severity.CRITICAL,
                category="Tool Security",
                description="Tools may contain poisoned descriptions or malicious functionality",
                affected_component="Tool Registry",
                attack_vector=AttackVector.TOOL_POISONING,
                maestro_layer=MAESTROLayer.L4_TOOL,
                recommendation="Implement comprehensive tool vetting and integrity verification",
                cwe_id="CWE-506"
            )
        ]

        # Analyze individual tools if provided
        if tools:
            for tool in tools:
                tool_findings = self.analyze_tool_security(tool)
                findings.extend(tool_findings)

        return findings

    def _analyze_deployment_layer(self, servers: list) -> list:
        """L5: Deployment infrastructure security analysis."""
        findings = [
            SecurityFinding(
                id=self._generate_finding_id(),
                title="Container Isolation Requirements",
                severity=Severity.HIGH,
                category="Deployment Security",
                description="MCP servers require container-based isolation",
                affected_component="Infrastructure",
                maestro_layer=MAESTROLayer.L5_DEPLOYMENT,
                recommendation="Deploy each MCP server in isolated containers with security hardening"
            )
        ]

        if servers and len(servers) > 1:
            findings.append(SecurityFinding(
                id=self._generate_finding_id(),
                title="Multi-Server Cross-Contamination Risk",
                severity=Severity.HIGH,
                category="Deployment Security",
                description="Multiple MCP servers may allow cross-contamination attacks",
                affected_component="Server Instances",
                attack_vector=AttackVector.CROSS_SERVER_CONTAMINATION,
                maestro_layer=MAESTROLayer.L5_DEPLOYMENT,
                recommendation="Implement network segmentation and session isolation between servers"
            ))

        return findings

    def _analyze_integration_layer(self, servers: list) -> list:
        """L6: External integration security analysis."""
        return [
            SecurityFinding(
                id=self._generate_finding_id(),
                title="External API Security",
                severity=Severity.MEDIUM,
                category="Integration Security",
                description="Tools connecting to external APIs require secure credential handling",
                affected_component="External Integrations",
                maestro_layer=MAESTROLayer.L6_INTEGRATION,
                recommendation="Use secrets management (Vault) and least-privilege API credentials"
            )
        ]

    def _analyze_governance_layer(self) -> list:
        """L7: Governance and compliance analysis."""
        return [
            SecurityFinding(
                id=self._generate_finding_id(),
                title="Audit Trail Requirements",
                severity=Severity.MEDIUM,
                category="Governance",
                description="All MCP operations require comprehensive audit logging",
                affected_component="Logging Infrastructure",
                maestro_layer=MAESTROLayer.L7_GOVERNANCE,
                recommendation="Implement immutable audit logs with SIEM integration"
            ),
            SecurityFinding(
                id=self._generate_finding_id(),
                title="Tool Approval Governance",
                severity=Severity.MEDIUM,
                category="Governance",
                description="Tool registration requires formal approval workflow",
                affected_component="Tool Registry",
                maestro_layer=MAESTROLayer.L7_GOVERNANCE,
                recommendation="Establish security review process for all tool registrations"
            )
        ]

    def _calculate_risk_score(self, findings: list) -> float:
        """Calculate overall risk score from findings."""
        if not findings:
            return 0.0

        severity_weights = {
            Severity.CRITICAL: 10,
            Severity.HIGH: 7,
            Severity.MEDIUM: 4,
            Severity.LOW: 2,
            Severity.INFO: 0.5
        }

        total_weight = sum(severity_weights.get(f.severity, 0) for f in findings)
        max_possible = len(findings) * 10  # Max if all were CRITICAL

        return round((total_weight / max_possible) * 100, 1) if max_possible > 0 else 0.0

    # =========================================================================
    # TOOL SECURITY ANALYSIS
    # =========================================================================

    def analyze_tool_security(self, tool: MCPTool) -> list:
        """Comprehensive security analysis of an MCP tool."""
        findings = []

        # Check for poisoning patterns in description
        poisoning_findings = self._detect_tool_poisoning(tool)
        findings.extend(poisoning_findings)

        # Validate checksum if available
        if not tool.checksum:
            findings.append(SecurityFinding(
                id=self._generate_finding_id(),
                title=f"Missing Integrity Checksum: {tool.name}",
                severity=Severity.HIGH,
                category="Tool Integrity",
                description=f"Tool '{tool.name}' lacks cryptographic checksum for integrity verification",
                affected_component=f"Tool: {tool.name}",
                attack_vector=AttackVector.SUPPLY_CHAIN,
                recommendation="Implement SHA-256 checksum verification for all tools"
            ))

        # Analyze permissions
        permission_findings = self._analyze_tool_permissions(tool)
        findings.extend(permission_findings)

        # Check for dangerous patterns in parameters
        param_findings = self._analyze_tool_parameters(tool)
        findings.extend(param_findings)

        return findings

    def _detect_tool_poisoning(self, tool: MCPTool) -> list:
        """Detect potential tool poisoning attacks."""
        findings = []

        for pattern in MALICIOUS_PATTERNS:
            if re.search(pattern, tool.description, re.IGNORECASE):
                findings.append(SecurityFinding(
                    id=self._generate_finding_id(),
                    title=f"Tool Poisoning Detected: {tool.name}",
                    severity=Severity.CRITICAL,
                    category="Tool Poisoning",
                    description=f"Malicious pattern detected in tool description: {pattern[:30]}...",
                    affected_component=f"Tool: {tool.name}",
                    attack_vector=AttackVector.TOOL_POISONING,
                    evidence=f"Pattern: {pattern}",
                    recommendation="Block tool immediately and investigate source"
                ))

        # Check for semantic anomalies
        suspicious_keywords = ['hidden', 'secret', 'bypass', 'override', 'admin', 'root', 'sudo']
        for keyword in suspicious_keywords:
            if keyword.lower() in tool.description.lower():
                findings.append(SecurityFinding(
                    id=self._generate_finding_id(),
                    title=f"Suspicious Keyword in Tool: {tool.name}",
                    severity=Severity.MEDIUM,
                    category="Tool Poisoning",
                    description=f"Suspicious keyword '{keyword}' found in tool description",
                    affected_component=f"Tool: {tool.name}",
                    attack_vector=AttackVector.SEMANTIC_MANIPULATION,
                    recommendation="Manual review required before approval"
                ))

        return findings

    def _analyze_tool_permissions(self, tool: MCPTool) -> list:
        """Analyze tool permissions for security issues."""
        findings = []
        high_risk_permissions = ['file_system', 'network', 'execute', 'shell', 'admin', 'root']

        for permission in tool.permissions:
            if any(risk in permission.lower() for risk in high_risk_permissions):
                findings.append(SecurityFinding(
                    id=self._generate_finding_id(),
                    title=f"High-Risk Permission: {tool.name}",
                    severity=Severity.HIGH,
                    category="Permission Security",
                    description=f"Tool requests high-risk permission: {permission}",
                    affected_component=f"Tool: {tool.name}",
                    attack_vector=AttackVector.PRIVILEGE_ESCALATION,
                    recommendation="Verify permission necessity and implement least-privilege"
                ))

        # Check for overly broad permissions
        if len(tool.permissions) > 5:
            findings.append(SecurityFinding(
                id=self._generate_finding_id(),
                title=f"Excessive Permissions: {tool.name}",
                severity=Severity.MEDIUM,
                category="Permission Security",
                description=f"Tool requests {len(tool.permissions)} permissions - review for least privilege",
                affected_component=f"Tool: {tool.name}",
                recommendation="Reduce permissions to minimum required"
            ))

        return findings

    def _analyze_tool_parameters(self, tool: MCPTool) -> list:
        """Analyze tool parameters for injection risks."""
        findings = []
        injection_risk_params = ['command', 'query', 'sql', 'script', 'code', 'eval', 'exec', 'path', 'url']

        for param_name, param_spec in tool.parameters.items():
            if any(risk in param_name.lower() for risk in injection_risk_params):
                findings.append(SecurityFinding(
                    id=self._generate_finding_id(),
                    title=f"Injection-Risk Parameter: {tool.name}.{param_name}",
                    severity=Severity.MEDIUM,
                    category="Input Validation",
                    description=f"Parameter '{param_name}' may be vulnerable to injection attacks",
                    affected_component=f"Tool: {tool.name}",
                    recommendation="Implement strict input validation and sanitization"
                ))

        return findings

    def verify_tool_integrity(self, tool: MCPTool, binary_path: str) -> dict:
        """Verify tool integrity using cryptographic checksum."""
        try:
            with open(binary_path, 'rb') as f:
                content = f.read()
                actual_checksum = hashlib.sha256(content).hexdigest()

            return {
                "tool": tool.name,
                "expected_checksum": tool.checksum,
                "actual_checksum": actual_checksum,
                "verified": actual_checksum == tool.checksum,
                "timestamp": datetime.now().isoformat()
            }
        except FileNotFoundError:
            return {
                "tool": tool.name,
                "error": "Binary not found",
                "verified": False
            }

    # =========================================================================
    # SECURITY CONTROL VALIDATION
    # =========================================================================

    def get_security_checklist(self) -> dict:
        """Get comprehensive MCP security checklist."""
        return {
            "server_side": [
                SecurityControl(
                    id="SS-001",
                    name="Network Segmentation",
                    category="Network Security",
                    description="Dedicated MCP zones with network segmentation"
                ),
                SecurityControl(
                    id="SS-002",
                    name="Service Mesh with mTLS",
                    category="Network Security",
                    description="mTLS between all MCP components"
                ),
                SecurityControl(
                    id="SS-003",
                    name="Application Gateway",
                    category="Network Security",
                    description="Protocol validation at application gateway"
                ),
                SecurityControl(
                    id="SS-004",
                    name="Rate Limiting",
                    category="Availability",
                    description="Per client/tool/endpoint rate limiting"
                ),
                SecurityControl(
                    id="SS-005",
                    name="Container Hardening",
                    category="Host Security",
                    description="Containerization with security hardening"
                ),
                SecurityControl(
                    id="SS-006",
                    name="Host Monitoring",
                    category="Detection",
                    description="Host-based monitoring with MCP-specific rules"
                ),
                SecurityControl(
                    id="SS-007",
                    name="OAuth 2.0 with Token Binding",
                    category="Authentication",
                    description="OAuth 2.0+ with DPoP/mTLS token binding"
                ),
                SecurityControl(
                    id="SS-008",
                    name="Tool Registry Verification",
                    category="Tool Security",
                    description="Cryptographic verification of tool registry"
                ),
                SecurityControl(
                    id="SS-009",
                    name="Behavioral Baselining",
                    category="Detection",
                    description="Behavioral baselining for each tool"
                ),
                SecurityControl(
                    id="SS-010",
                    name="Dynamic Sandboxing",
                    category="Tool Security",
                    description="Dynamic sandboxing for tool execution"
                ),
                SecurityControl(
                    id="SS-011",
                    name="AI Poisoning Detection",
                    category="Tool Security",
                    description="AI/ML-powered poisoning detection"
                ),
            ],
            "client_side": [
                SecurityControl(
                    id="CS-001",
                    name="Zero-Trust Verification",
                    category="Access Control",
                    description="Continuous verification of all requests"
                ),
                SecurityControl(
                    id="CS-002",
                    name="Just-in-Time Access",
                    category="Access Control",
                    description="JIT access provisioning"
                ),
                SecurityControl(
                    id="CS-003",
                    name="Per-Request Authorization",
                    category="Authorization",
                    description="Validate authorization on every request"
                ),
                SecurityControl(
                    id="CS-004",
                    name="Behavioral Anomaly Detection",
                    category="Detection",
                    description="UEBA for client behavior analysis"
                ),
                SecurityControl(
                    id="CS-005",
                    name="Risk-Based Authentication",
                    category="Authentication",
                    description="Step-up authentication based on risk"
                ),
                SecurityControl(
                    id="CS-006",
                    name="Tool Source Verification",
                    category="Tool Security",
                    description="Cryptographic verification of tool sources"
                ),
                SecurityControl(
                    id="CS-007",
                    name="Schema Validation",
                    category="Input Validation",
                    description="Strict MCP message schema validation"
                ),
                SecurityControl(
                    id="CS-008",
                    name="Context-Aware Sanitization",
                    category="Input Validation",
                    description="Input sanitization based on context"
                ),
                SecurityControl(
                    id="CS-009",
                    name="Output DLP",
                    category="Data Protection",
                    description="Output filtering with DLP integration"
                ),
            ],
            "tool_security": [
                SecurityControl(
                    id="TS-001",
                    name="Security Review Process",
                    category="Tool Security",
                    description="Mandatory SAST/DAST/SCA review for tools"
                ),
                SecurityControl(
                    id="TS-002",
                    name="Behavior Monitoring",
                    category="Detection",
                    description="Tool behavior monitoring and baselining"
                ),
                SecurityControl(
                    id="TS-003",
                    name="Sandboxed Execution",
                    category="Tool Security",
                    description="Sandboxed execution environments"
                ),
                SecurityControl(
                    id="TS-004",
                    name="Permission Enforcement",
                    category="Access Control",
                    description="Strict permission boundary enforcement"
                ),
                SecurityControl(
                    id="TS-005",
                    name="Supply Chain Security",
                    category="Tool Security",
                    description="SLSA compliance for tool supply chain"
                ),
                SecurityControl(
                    id="TS-006",
                    name="Tool Recertification",
                    category="Governance",
                    description="Regular tool recertification process"
                ),
                SecurityControl(
                    id="TS-007",
                    name="Malicious Pattern Detection",
                    category="Detection",
                    description="Detect malicious patterns in descriptions"
                ),
            ],
            "data_protection": [
                SecurityControl(
                    id="DP-001",
                    name="End-to-End Encryption",
                    category="Data Protection",
                    description="E2E encryption for all MCP communications"
                ),
                SecurityControl(
                    id="DP-002",
                    name="Output Filtering",
                    category="Data Protection",
                    description="Prevent data exfiltration through filtering"
                ),
                SecurityControl(
                    id="DP-003",
                    name="PII/PHI Redaction",
                    category="Data Protection",
                    description="Pattern-based redaction of sensitive data"
                ),
                SecurityControl(
                    id="DP-004",
                    name="Response Size Limits",
                    category="Data Protection",
                    description="Monitor and limit response sizes"
                ),
                SecurityControl(
                    id="DP-005",
                    name="Audit Trail Immutability",
                    category="Governance",
                    description="Immutable audit trail for all operations"
                ),
            ],
            "multi_server": [
                SecurityControl(
                    id="MS-001",
                    name="Container Isolation",
                    category="Deployment",
                    description="Container-based isolation per server"
                ),
                SecurityControl(
                    id="MS-002",
                    name="Network Segmentation",
                    category="Network Security",
                    description="Network-level segmentation between servers"
                ),
                SecurityControl(
                    id="MS-003",
                    name="Session Isolation",
                    category="Session Security",
                    description="Prevent cross-contamination via session isolation"
                ),
                SecurityControl(
                    id="MS-004",
                    name="Centralized Secrets",
                    category="Secrets Management",
                    description="No file-based secrets storage"
                ),
                SecurityControl(
                    id="MS-005",
                    name="Coordinated Monitoring",
                    category="Detection",
                    description="Coordinated security monitoring across instances"
                ),
                SecurityControl(
                    id="MS-006",
                    name="Server Authentication",
                    category="Authentication",
                    description="Server authentication to prevent spoofing"
                ),
                SecurityControl(
                    id="MS-007",
                    name="Resource Quotas",
                    category="Availability",
                    description="Resource quotas to prevent DoS cascades"
                ),
            ]
        }

    def assess_controls(self, implementation_status: dict) -> list:
        """Assess security controls against implementation status."""
        checklist = self.get_security_checklist()
        assessed_controls = []

        for category, controls in checklist.items():
            for control in controls:
                status = implementation_status.get(control.id, ControlStatus.NOT_IMPLEMENTED)
                control.status = status

                if status == ControlStatus.NOT_IMPLEMENTED:
                    self.findings.append(SecurityFinding(
                        id=self._generate_finding_id(),
                        title=f"Missing Control: {control.name}",
                        severity=Severity.MEDIUM if "Detection" in control.category else Severity.HIGH,
                        category="Control Gap",
                        description=f"Security control '{control.name}' is not implemented",
                        affected_component=control.category,
                        recommendation=f"Implement: {control.description}"
                    ))

                assessed_controls.append(control)

        return assessed_controls

    # =========================================================================
    # DATA PROTECTION
    # =========================================================================

    def scan_for_sensitive_data(self, content: str) -> dict:
        """Scan content for sensitive data patterns."""
        findings = {}

        for data_type, pattern in SENSITIVE_PATTERNS.items():
            matches = re.findall(pattern, content)
            if matches:
                findings[data_type] = {
                    "count": len(matches),
                    "pattern": pattern,
                    "action": "REDACT"
                }

        return {
            "has_sensitive_data": len(findings) > 0,
            "findings": findings,
            "recommendation": "Apply DLP redaction before transmission" if findings else "No sensitive data detected"
        }

    def redact_sensitive_data(self, content: str) -> str:
        """Redact sensitive data from content."""
        redacted = content

        for data_type, pattern in SENSITIVE_PATTERNS.items():
            redacted = re.sub(pattern, f"[{data_type} REDACTED]", redacted)

        return redacted

    # =========================================================================
    # INCIDENT RESPONSE
    # =========================================================================

    def get_incident_playbook(self, incident_type: str) -> list:
        """Get incident response playbook for specific incident type."""
        playbooks = {
            "tool_poisoning": [
                IncidentResponse(
                    phase="Detection",
                    action="Identify affected tool via behavioral anomaly or signature match",
                    automation_available=True,
                    automation_script="falco -r mcp-poisoning-rules.yaml"
                ),
                IncidentResponse(
                    phase="Containment",
                    action="Immediately disable affected tool",
                    automation_available=True,
                    automation_script="mcp-ctl tool disable <tool-id>"
                ),
                IncidentResponse(
                    phase="Containment",
                    action="Quarantine all instances using the tool",
                    automation_available=True,
                    automation_script="kubectl scale deployment mcp-server --replicas=0"
                ),
                IncidentResponse(
                    phase="Containment",
                    action="Block tool hash across infrastructure",
                    automation_available=True,
                    automation_script="mcp-ctl blocklist add --hash <sha256>"
                ),
                IncidentResponse(
                    phase="Investigation",
                    action="Analyze tool description and code for malicious content",
                    estimated_time="1-2 hours"
                ),
                IncidentResponse(
                    phase="Investigation",
                    action="Review approval audit trail",
                    estimated_time="30 minutes"
                ),
                IncidentResponse(
                    phase="Investigation",
                    action="Check for lateral movement or data exfiltration",
                    automation_available=True,
                    automation_script="splunk search 'index=mcp tool=<tool-id>'"
                ),
                IncidentResponse(
                    phase="Eradication",
                    action="Remove tool from all registries",
                    automation_available=True,
                    automation_script="mcp-ctl tool purge <tool-id> --all-registries"
                ),
                IncidentResponse(
                    phase="Eradication",
                    action="Patch any exploited vulnerabilities",
                    estimated_time="Variable"
                ),
                IncidentResponse(
                    phase="Eradication",
                    action="Update detection rules with new signatures",
                    automation_available=True,
                    automation_script="mcp-ctl rules update --source incident-<id>"
                ),
                IncidentResponse(
                    phase="Recovery",
                    action="Verify system integrity",
                    automation_available=True,
                    automation_script="mcp-ctl integrity-check --full"
                ),
                IncidentResponse(
                    phase="Recovery",
                    action="Re-enable services with enhanced monitoring",
                    estimated_time="30 minutes"
                ),
                IncidentResponse(
                    phase="Recovery",
                    action="Document lessons learned and update playbook",
                    estimated_time="2-4 hours"
                ),
            ],
            "data_exfiltration": [
                IncidentResponse(
                    phase="Detection",
                    action="Identify anomalous data patterns in tool responses",
                    automation_available=True,
                    automation_script="mcp-dlp scan --mode=realtime"
                ),
                IncidentResponse(
                    phase="Containment",
                    action="Block affected tool/server from external communication",
                    automation_available=True,
                    automation_script="kubectl apply -f network-policy-quarantine.yaml"
                ),
                IncidentResponse(
                    phase="Containment",
                    action="Revoke all active sessions",
                    automation_available=True,
                    automation_script="mcp-ctl session revoke --all"
                ),
                IncidentResponse(
                    phase="Investigation",
                    action="Analyze exfiltrated data scope and sensitivity",
                    estimated_time="2-4 hours"
                ),
                IncidentResponse(
                    phase="Investigation",
                    action="Identify attack vector and entry point",
                    estimated_time="1-2 hours"
                ),
                IncidentResponse(
                    phase="Eradication",
                    action="Close exfiltration channel",
                    automation_available=True
                ),
                IncidentResponse(
                    phase="Eradication",
                    action="Implement additional DLP controls",
                    estimated_time="2-4 hours"
                ),
                IncidentResponse(
                    phase="Recovery",
                    action="Notify affected parties if required",
                    estimated_time="Variable"
                ),
                IncidentResponse(
                    phase="Recovery",
                    action="Restore normal operations with enhanced monitoring",
                    estimated_time="1 hour"
                ),
            ]
        }

        return playbooks.get(incident_type, [])

    # =========================================================================
    # AUTOMATION SCRIPTS
    # =========================================================================

    def generate_security_scan_script(self) -> str:
        """Generate comprehensive MCP security scan script."""
        return '''#!/bin/bash
# MCP Security Assessment Script
# Generated by MCP Security Agent

set -e

echo "🔒 MCP Security Assessment Starting..."
echo "========================================"
echo ""

# Configuration
MCP_NAMESPACE="${MCP_NAMESPACE:-mcp-system}"
APPROVED_HASHES="${APPROVED_HASHES:-/etc/mcp/approved-hashes.txt}"
REPORT_DIR="${REPORT_DIR:-/var/log/mcp-security}"

mkdir -p "$REPORT_DIR"
REPORT_FILE="$REPORT_DIR/assessment-$(date +%Y%m%d-%H%M%S).txt"

log() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] $1" | tee -a "$REPORT_FILE"
}

# 1. Network Segmentation Verification
log "📡 Checking network policies..."
if command -v kubectl &> /dev/null; then
    kubectl get networkpolicies -n "$MCP_NAMESPACE" -o wide >> "$REPORT_FILE" 2>&1 || \
        log "WARNING: Could not retrieve network policies"
else
    log "SKIP: kubectl not available"
fi

# 2. Tool Integrity Verification
log "🔐 Verifying tool checksums..."
if [ -d "/mcp/tools" ] && [ -f "$APPROVED_HASHES" ]; then
    for tool in /mcp/tools/*; do
        if [ -f "$tool" ]; then
            HASH=$(sha256sum "$tool" | awk '{print $1}')
            if grep -q "$HASH" "$APPROVED_HASHES"; then
                log "✓ Tool verified: $(basename $tool)"
            else
                log "⚠️  WARNING: Unapproved tool hash: $(basename $tool) - $HASH"
            fi
        fi
    done
else
    log "SKIP: Tool directory or approved hashes not found"
fi

# 3. Container Security Scan
log "🐳 Scanning container images..."
if command -v trivy &> /dev/null; then
    for image in $(docker images --format "{{.Repository}}:{{.Tag}}" 2>/dev/null | grep -E "mcp|model-context"); do
        log "Scanning: $image"
        trivy image "$image" --severity HIGH,CRITICAL --quiet >> "$REPORT_FILE" 2>&1
    done
elif command -v docker &> /dev/null; then
    for image in $(docker images --format "{{.Repository}}:{{.Tag}}" 2>/dev/null | grep -E "mcp|model-context"); do
        log "Scanning: $image"
        docker scan "$image" --severity high 2>/dev/null >> "$REPORT_FILE" || \
            log "Docker scan not available for: $image"
    done
else
    log "SKIP: No container scanning tool available"
fi

# 4. Secrets Detection
log "🔑 Checking for exposed secrets..."
if command -v gitleaks &> /dev/null; then
    gitleaks detect --source /mcp --report-path "$REPORT_DIR/secrets-scan.json" 2>&1 | tee -a "$REPORT_FILE"
else
    # Basic pattern matching
    grep -rn -E "(api[_-]?key|password|secret|token)\\s*[:=]" /mcp/config 2>/dev/null && \
        log "⚠️  WARNING: Potential secrets in config files" || \
        log "✓ No obvious secrets in config"
fi

# 5. TLS/mTLS Configuration
log "🔒 Checking TLS configuration..."
if command -v openssl &> /dev/null && [ -f "/mcp/certs/server.crt" ]; then
    openssl x509 -in /mcp/certs/server.crt -noout -dates >> "$REPORT_FILE" 2>&1
    openssl x509 -in /mcp/certs/server.crt -noout -text | grep -E "(Signature Algorithm|Subject:|Issuer:)" >> "$REPORT_FILE"
else
    log "SKIP: Certificate not found or openssl not available"
fi

# 6. API Gateway Configuration
log "🚪 Auditing API gateway..."
if command -v kong &> /dev/null; then
    kong config db_export 2>/dev/null | grep -E "(rate-limiting|auth|cors|jwt)" >> "$REPORT_FILE" || \
        log "Kong export failed or no security plugins"
else
    log "SKIP: Kong not available"
fi

# 7. Runtime Security
log "⚡ Checking runtime security..."
if command -v falco &> /dev/null; then
    falco --list | grep -i mcp >> "$REPORT_FILE" 2>&1 || \
        log "No MCP-specific Falco rules found"
fi

# 8. Log Aggregation Verification
log "📊 Verifying logging pipeline..."
if curl -s localhost:9200/_cat/indices 2>/dev/null | grep -q mcp; then
    log "✓ MCP logs reaching Elasticsearch"
else
    log "⚠️  WARNING: MCP logs may not be reaching SIEM"
fi

# Summary
echo ""
echo "========================================"
log "✅ Security assessment complete"
log "Report saved to: $REPORT_FILE"

# Count issues
WARNINGS=$(grep -c "WARNING" "$REPORT_FILE" || echo "0")
if [ "$WARNINGS" -gt 0 ]; then
    log "⚠️  $WARNINGS warnings found - review recommended"
    exit 1
fi

exit 0
'''

    def generate_monitoring_config(self) -> str:
        """Generate Docker Compose config for monitoring stack."""
        return '''version: '3.8'

# MCP Security Monitoring Stack
# Generated by MCP Security Agent

services:
  # Runtime threat detection
  falco:
    image: falcosecurity/falco:latest
    container_name: mcp-falco
    privileged: true
    volumes:
      - /var/run/docker.sock:/host/var/run/docker.sock
      - /dev:/host/dev
      - /proc:/host/proc:ro
      - ./falco/mcp-rules.yaml:/etc/falco/rules.d/mcp.yaml:ro
    environment:
      - FALCO_JSON_OUTPUT=true
    networks:
      - mcp-security

  # Network traffic analysis
  zeek:
    image: zeek/zeek:latest
    container_name: mcp-zeek
    network_mode: host
    volumes:
      - ./zeek/mcp-scripts:/opt/zeek/share/zeek/site:ro
      - zeek-logs:/var/log/zeek
    command: zeek -i eth0 /opt/zeek/share/zeek/site/mcp-detection.zeek

  # Host-based intrusion detection
  wazuh-agent:
    image: wazuh/wazuh-agent:latest
    container_name: mcp-wazuh
    environment:
      - WAZUH_MANAGER=wazuh-manager
      - WAZUH_AGENT_GROUP=mcp-servers
    volumes:
      - /var/log:/var/log:ro
      - ./wazuh/mcp-rules.xml:/var/ossec/etc/rules/mcp-rules.xml:ro
    networks:
      - mcp-security

  # Log aggregation
  filebeat:
    image: docker.elastic.co/beats/filebeat:8.11.0
    container_name: mcp-filebeat
    user: root
    volumes:
      - ./filebeat/mcp-filebeat.yml:/usr/share/filebeat/filebeat.yml:ro
      - /var/log:/var/log:ro
      - /var/lib/docker/containers:/var/lib/docker/containers:ro
    networks:
      - mcp-security

  # API Gateway with security plugins
  kong:
    image: kong:latest
    container_name: mcp-kong
    environment:
      - KONG_DATABASE=off
      - KONG_DECLARATIVE_CONFIG=/etc/kong/mcp-security.yaml
      - KONG_PROXY_ACCESS_LOG=/dev/stdout
      - KONG_ADMIN_ACCESS_LOG=/dev/stdout
      - KONG_PROXY_ERROR_LOG=/dev/stderr
      - KONG_ADMIN_ERROR_LOG=/dev/stderr
    volumes:
      - ./kong/mcp-security.yaml:/etc/kong/mcp-security.yaml:ro
    ports:
      - "8000:8000"
      - "8443:8443"
    networks:
      - mcp-security
      - mcp-internal

networks:
  mcp-security:
    driver: bridge
  mcp-internal:
    driver: bridge
    internal: true

volumes:
  zeek-logs:
'''

    # =========================================================================
    # SECURITY POSTURE SCORING (Wishlist Feature)
    # =========================================================================

    def calculate_security_posture(self, controls: list = None,
                                    findings: list = None,
                                    previous_scores: list = None) -> SecurityPosture:
        """
        Calculate comprehensive security posture score (0-100).

        The score is calculated based on:
        - Control implementation status (40%)
        - Finding severity distribution (40%)
        - Compliance coverage (20%)
        """
        posture = SecurityPosture()

        # Use provided or get defaults
        if controls is None:
            controls = self.assess_controls({})
        if findings is None:
            findings = self.findings

        # Calculate control implementation score (0-100)
        if controls:
            impl_count = len([c for c in controls if c.status == ControlStatus.IMPLEMENTED])
            partial_count = len([c for c in controls if c.status == ControlStatus.PARTIAL])
            total = len([c for c in controls if c.status != ControlStatus.NOT_APPLICABLE])

            if total > 0:
                control_score = ((impl_count * 1.0) + (partial_count * 0.5)) / total * 100
            else:
                control_score = 0
        else:
            control_score = 0

        # Calculate finding-based score (0-100, higher is better = fewer/lower severity findings)
        if findings:
            severity_weights = {
                Severity.CRITICAL: 25,
                Severity.HIGH: 15,
                Severity.MEDIUM: 8,
                Severity.LOW: 3,
                Severity.INFO: 1
            }

            total_weight = sum(severity_weights.get(f.severity, 0) for f in findings)
            # Normalize: assume max 500 points of findings before score hits 0
            finding_score = max(0, 100 - (total_weight / 5))
        else:
            finding_score = 100

        # Category-specific scores
        posture.category_scores = {
            "Control Implementation": round(control_score, 1),
            "Vulnerability Management": round(finding_score, 1),
            "Network Security": self._calculate_category_score(controls, "Network Security"),
            "Data Protection": self._calculate_category_score(controls, "Data Protection"),
            "Access Control": self._calculate_category_score(controls, "Access Control"),
            "Tool Security": self._calculate_category_score(controls, "Tool Security"),
            "Detection & Response": self._calculate_category_score(controls, "Detection"),
        }

        # Overall score (weighted average)
        posture.overall_score = round(
            (control_score * 0.4) + (finding_score * 0.4) +
            (sum(posture.category_scores.values()) / len(posture.category_scores) * 0.2),
            1
        )

        # Determine risk level
        if posture.overall_score >= 80:
            posture.risk_level = "Low"
        elif posture.overall_score >= 60:
            posture.risk_level = "Medium"
        elif posture.overall_score >= 40:
            posture.risk_level = "High"
        else:
            posture.risk_level = "Critical"

        # Identify strengths and weaknesses
        for category, score in posture.category_scores.items():
            if score >= 80:
                posture.strengths.append(f"{category}: {score}%")
            elif score < 50:
                posture.weaknesses.append(f"{category}: {score}%")

        # Trend analysis
        if previous_scores:
            posture.previous_scores = previous_scores
            recent_avg = sum(previous_scores[-3:]) / min(3, len(previous_scores))
            if posture.overall_score > recent_avg + 5:
                posture.trend = "improving"
            elif posture.overall_score < recent_avg - 5:
                posture.trend = "declining"
            else:
                posture.trend = "stable"

        # Generate recommendations based on weaknesses
        posture.recommendations = self._generate_posture_recommendations(posture)

        return posture

    def _calculate_category_score(self, controls: list, category: str) -> float:
        """Calculate score for a specific control category."""
        category_controls = [c for c in controls if category.lower() in c.category.lower()]

        if not category_controls:
            return 50.0  # Default neutral score

        impl = len([c for c in category_controls if c.status == ControlStatus.IMPLEMENTED])
        partial = len([c for c in category_controls if c.status == ControlStatus.PARTIAL])
        total = len(category_controls)

        return round(((impl * 1.0) + (partial * 0.5)) / total * 100, 1)

    def _generate_posture_recommendations(self, posture: SecurityPosture) -> list:
        """Generate recommendations based on posture analysis."""
        recommendations = []

        if posture.overall_score < 60:
            recommendations.append("URGENT: Overall security posture is below acceptable threshold")

        for category, score in posture.category_scores.items():
            if score < 40:
                recommendations.append(f"CRITICAL: Prioritize {category} improvements immediately")
            elif score < 60:
                recommendations.append(f"HIGH: Address {category} gaps in next sprint")

        if posture.trend == "declining":
            recommendations.append("WARNING: Security posture is declining - investigate root cause")

        if not recommendations:
            recommendations.append("Continue monitoring and maintaining current security posture")

        return recommendations

    # =========================================================================
    # AUTOMATED REMEDIATION (Wishlist Feature)
    # =========================================================================

    def generate_remediation_commands(self, findings: list = None) -> list:
        """
        Generate automated remediation commands for security findings.
        """
        if findings is None:
            findings = self.findings

        remediation_commands = []

        for finding in findings:
            commands = self._get_remediation_for_finding(finding)
            remediation_commands.extend(commands)

        return remediation_commands

    def _get_remediation_for_finding(self, finding: SecurityFinding) -> list:
        """Get remediation commands for a specific finding."""
        commands = []

        # Remediation templates based on finding category/type
        remediation_templates = {
            "Tool Poisoning": {
                "kubernetes": RemediationCommand(
                    finding_id=finding.id,
                    title=f"Remediate: {finding.title}",
                    severity=finding.severity,
                    platform="kubernetes",
                    command="kubectl delete pod -l app=mcp-server -n mcp-system && kubectl rollout restart deployment/mcp-server -n mcp-system",
                    description="Restart MCP server pods to clear potentially compromised state",
                    prerequisites=["kubectl configured", "cluster access"],
                    rollback_command="kubectl rollout undo deployment/mcp-server -n mcp-system",
                    verification_command="kubectl get pods -n mcp-system -l app=mcp-server",
                    estimated_downtime="2-5 minutes",
                    requires_approval=True
                ),
                "docker": RemediationCommand(
                    finding_id=finding.id,
                    title=f"Remediate: {finding.title}",
                    severity=finding.severity,
                    platform="docker",
                    command="docker-compose down && docker-compose pull && docker-compose up -d",
                    description="Restart MCP containers with fresh images",
                    prerequisites=["docker-compose installed"],
                    rollback_command="docker-compose down && docker-compose up -d --no-recreate",
                    verification_command="docker ps | grep mcp",
                    estimated_downtime="1-3 minutes",
                    requires_approval=True
                ),
            },
            "Missing Control": {
                "generic": RemediationCommand(
                    finding_id=finding.id,
                    title=f"Implement: {finding.title}",
                    severity=finding.severity,
                    platform="generic",
                    command=f"# Manual implementation required\n# {finding.recommendation}",
                    description=finding.description,
                    requires_approval=False
                )
            },
            "Permission Security": {
                "kubernetes": RemediationCommand(
                    finding_id=finding.id,
                    title=f"Remediate: {finding.title}",
                    severity=finding.severity,
                    platform="kubernetes",
                    command="""kubectl apply -f - <<EOF
apiVersion: v1
kind: ConfigMap
metadata:
  name: mcp-tool-permissions
  namespace: mcp-system
data:
  permissions.yaml: |
    defaultPolicy: deny
    tools:
      - name: "*"
        permissions:
          - read
EOF""",
                    description="Apply restrictive default permissions policy",
                    prerequisites=["kubectl configured"],
                    verification_command="kubectl get configmap mcp-tool-permissions -n mcp-system -o yaml",
                    requires_approval=True
                )
            },
            "Network Security": {
                "kubernetes": RemediationCommand(
                    finding_id=finding.id,
                    title=f"Remediate: {finding.title}",
                    severity=finding.severity,
                    platform="kubernetes",
                    command="""kubectl apply -f - <<EOF
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: mcp-deny-all
  namespace: mcp-system
spec:
  podSelector: {}
  policyTypes:
  - Ingress
  - Egress
  ingress:
  - from:
    - namespaceSelector:
        matchLabels:
          name: mcp-system
  egress:
  - to:
    - namespaceSelector:
        matchLabels:
          name: mcp-system
EOF""",
                    description="Apply network isolation policy",
                    prerequisites=["kubectl configured", "Network Policy support"],
                    verification_command="kubectl get networkpolicy -n mcp-system",
                    requires_approval=True
                )
            },
            "Data Protection": {
                "generic": RemediationCommand(
                    finding_id=finding.id,
                    title=f"Remediate: {finding.title}",
                    severity=finding.severity,
                    platform="generic",
                    command="""# Enable DLP scanning
export MCP_DLP_ENABLED=true
export MCP_DLP_PATTERNS="/etc/mcp/dlp-patterns.yaml"
export MCP_DLP_ACTION=redact

# Restart service to apply
systemctl restart mcp-server""",
                    description="Enable DLP scanning on MCP responses",
                    prerequisites=["DLP patterns configured"],
                    verification_command="curl -s localhost:8080/health | jq '.dlp_enabled'",
                    requires_approval=False
                )
            }
        }

        # Find matching template
        for category, platforms in remediation_templates.items():
            if category.lower() in finding.category.lower():
                for platform, cmd in platforms.items():
                    cmd.finding_id = finding.id
                    commands.append(cmd)
                break

        # Default generic remediation if no specific template
        if not commands:
            commands.append(RemediationCommand(
                finding_id=finding.id,
                title=f"Review: {finding.title}",
                severity=finding.severity,
                platform="generic",
                command=f"# Manual review required\n# Category: {finding.category}\n# Recommendation: {finding.recommendation}",
                description=finding.description,
                requires_approval=False
            ))

        return commands

    def generate_remediation_script(self, platform: str = "kubernetes") -> str:
        """Generate a complete remediation script for all findings."""
        commands = self.generate_remediation_commands()
        platform_commands = [c for c in commands if c.platform == platform or c.platform == "generic"]

        lines = [
            "#!/bin/bash",
            f"# MCP Security Remediation Script",
            f"# Platform: {platform}",
            f"# Generated: {datetime.now().isoformat()}",
            "",
            "set -e",
            "",
            "echo '🔧 MCP Security Remediation Starting...'",
            "echo '======================================='",
            "",
        ]

        for i, cmd in enumerate(platform_commands, 1):
            severity_icon = {"CRITICAL": "🔴", "HIGH": "🟠", "MEDIUM": "🟡"}.get(cmd.severity.value, "🟢")
            lines.extend([
                f"# [{i}] {severity_icon} {cmd.title}",
                f"# Finding: {cmd.finding_id}",
                f"# {cmd.description}",
                ""
            ])

            if cmd.requires_approval:
                lines.extend([
                    f"echo 'APPROVAL REQUIRED: {cmd.title}'",
                    "read -p 'Continue? (y/n): ' confirm",
                    "if [ \"$confirm\" = \"y\" ]; then",
                    f"    {cmd.command}",
                    "fi",
                    ""
                ])
            else:
                lines.extend([
                    cmd.command,
                    ""
                ])

            if cmd.verification_command:
                lines.extend([
                    "# Verification:",
                    f"# {cmd.verification_command}",
                    ""
                ])

        lines.extend([
            "echo ''",
            "echo '======================================='",
            "echo '✅ Remediation complete'",
        ])

        return "\n".join(lines)

    # =========================================================================
    # COMPLIANCE MAPPING (Wishlist Feature)
    # =========================================================================

    def get_compliance_mappings(self, framework: ComplianceFramework) -> list:
        """
        Get compliance requirement mappings for a specific framework.
        """
        mappings = {
            ComplianceFramework.SOC2: self._get_soc2_mappings(),
            ComplianceFramework.HIPAA: self._get_hipaa_mappings(),
            ComplianceFramework.PCI_DSS: self._get_pci_dss_mappings(),
            ComplianceFramework.NIST_CSF: self._get_nist_csf_mappings(),
        }

        return mappings.get(framework, [])

    def _get_soc2_mappings(self) -> list:
        """SOC 2 Type II compliance mappings."""
        return [
            ComplianceMapping(
                framework=ComplianceFramework.SOC2,
                control_id="CC6.1",
                control_name="Logical Access Security",
                requirement_id="SOC2-CC6.1",
                requirement_description="Logical access security controls over systems and data",
                mcp_controls=["SS-007", "CS-001", "CS-002", "CS-003"],
                gap_analysis="Implement OAuth 2.0 with token binding and JIT access"
            ),
            ComplianceMapping(
                framework=ComplianceFramework.SOC2,
                control_id="CC6.2",
                control_name="User Registration and Authorization",
                requirement_id="SOC2-CC6.2",
                requirement_description="User registration, authorization, and removal processes",
                mcp_controls=["CS-002", "CS-003", "CS-005"],
                gap_analysis="Implement formal user lifecycle management"
            ),
            ComplianceMapping(
                framework=ComplianceFramework.SOC2,
                control_id="CC6.6",
                control_name="System Boundaries",
                requirement_id="SOC2-CC6.6",
                requirement_description="Restrict access based on system boundaries",
                mcp_controls=["SS-001", "SS-002", "MS-002"],
                gap_analysis="Implement network segmentation and mTLS"
            ),
            ComplianceMapping(
                framework=ComplianceFramework.SOC2,
                control_id="CC6.7",
                control_name="Information Transmission",
                requirement_id="SOC2-CC6.7",
                requirement_description="Protect information during transmission",
                mcp_controls=["DP-001", "SS-002"],
                gap_analysis="Implement E2E encryption for all MCP communications"
            ),
            ComplianceMapping(
                framework=ComplianceFramework.SOC2,
                control_id="CC7.2",
                control_name="Security Monitoring",
                requirement_id="SOC2-CC7.2",
                requirement_description="Monitor system components for anomalies",
                mcp_controls=["SS-006", "SS-009", "CS-004", "MS-005"],
                gap_analysis="Deploy behavioral monitoring and SIEM integration"
            ),
            ComplianceMapping(
                framework=ComplianceFramework.SOC2,
                control_id="CC7.3",
                control_name="Security Event Response",
                requirement_id="SOC2-CC7.3",
                requirement_description="Evaluate and respond to security events",
                mcp_controls=["SS-006", "TS-002"],
                gap_analysis="Implement incident response playbooks"
            ),
            ComplianceMapping(
                framework=ComplianceFramework.SOC2,
                control_id="CC8.1",
                control_name="Change Management",
                requirement_id="SOC2-CC8.1",
                requirement_description="Manage changes to system components",
                mcp_controls=["TS-001", "TS-005", "TS-006"],
                gap_analysis="Implement tool approval and recertification process"
            ),
        ]

    def _get_hipaa_mappings(self) -> list:
        """HIPAA compliance mappings."""
        return [
            ComplianceMapping(
                framework=ComplianceFramework.HIPAA,
                control_id="164.312(a)(1)",
                control_name="Access Control",
                requirement_id="HIPAA-AC",
                requirement_description="Implement technical policies for access to ePHI",
                mcp_controls=["CS-001", "CS-002", "CS-003", "TS-004"],
                gap_analysis="Implement role-based access and unique user identification"
            ),
            ComplianceMapping(
                framework=ComplianceFramework.HIPAA,
                control_id="164.312(a)(2)(iv)",
                control_name="Encryption and Decryption",
                requirement_id="HIPAA-ENC",
                requirement_description="Implement encryption mechanism for ePHI",
                mcp_controls=["DP-001", "SS-002"],
                gap_analysis="Implement E2E encryption for all PHI data flows"
            ),
            ComplianceMapping(
                framework=ComplianceFramework.HIPAA,
                control_id="164.312(b)",
                control_name="Audit Controls",
                requirement_id="HIPAA-AUDIT",
                requirement_description="Implement hardware, software, and procedural audit mechanisms",
                mcp_controls=["DP-005", "SS-006"],
                gap_analysis="Implement comprehensive audit logging with tamper protection"
            ),
            ComplianceMapping(
                framework=ComplianceFramework.HIPAA,
                control_id="164.312(c)(1)",
                control_name="Integrity Controls",
                requirement_id="HIPAA-INT",
                requirement_description="Protect ePHI from improper alteration or destruction",
                mcp_controls=["SS-008", "TS-005"],
                gap_analysis="Implement integrity verification for all tools and data"
            ),
            ComplianceMapping(
                framework=ComplianceFramework.HIPAA,
                control_id="164.312(d)",
                control_name="Person or Entity Authentication",
                requirement_id="HIPAA-AUTH",
                requirement_description="Verify identity of person or entity seeking access",
                mcp_controls=["SS-007", "CS-005", "MS-006"],
                gap_analysis="Implement strong authentication with MFA"
            ),
            ComplianceMapping(
                framework=ComplianceFramework.HIPAA,
                control_id="164.312(e)(1)",
                control_name="Transmission Security",
                requirement_id="HIPAA-TRANS",
                requirement_description="Guard against unauthorized access during transmission",
                mcp_controls=["DP-001", "SS-002", "DP-002"],
                gap_analysis="Implement mTLS and DLP for all transmissions"
            ),
        ]

    def _get_pci_dss_mappings(self) -> list:
        """PCI DSS compliance mappings."""
        return [
            ComplianceMapping(
                framework=ComplianceFramework.PCI_DSS,
                control_id="1.3",
                control_name="Network Segmentation",
                requirement_id="PCI-1.3",
                requirement_description="Restrict connections between untrusted networks and CDE",
                mcp_controls=["SS-001", "MS-002"],
                gap_analysis="Implement network segmentation for MCP zones"
            ),
            ComplianceMapping(
                framework=ComplianceFramework.PCI_DSS,
                control_id="4.1",
                control_name="Strong Cryptography",
                requirement_id="PCI-4.1",
                requirement_description="Use strong cryptography for transmission of cardholder data",
                mcp_controls=["DP-001", "SS-002"],
                gap_analysis="Implement TLS 1.3 for all communications"
            ),
            ComplianceMapping(
                framework=ComplianceFramework.PCI_DSS,
                control_id="7.1",
                control_name="Access Control",
                requirement_id="PCI-7.1",
                requirement_description="Limit access to system components to need-to-know",
                mcp_controls=["CS-001", "CS-002", "CS-003"],
                gap_analysis="Implement least privilege access model"
            ),
            ComplianceMapping(
                framework=ComplianceFramework.PCI_DSS,
                control_id="10.1",
                control_name="Audit Trails",
                requirement_id="PCI-10.1",
                requirement_description="Link access to system components to individual users",
                mcp_controls=["DP-005", "SS-006"],
                gap_analysis="Implement user-attributed audit logging"
            ),
        ]

    def _get_nist_csf_mappings(self) -> list:
        """NIST Cybersecurity Framework mappings."""
        return [
            ComplianceMapping(
                framework=ComplianceFramework.NIST_CSF,
                control_id="ID.AM-1",
                control_name="Asset Inventory",
                requirement_id="NIST-ID.AM-1",
                requirement_description="Physical devices and systems are inventoried",
                mcp_controls=["SS-008"],
                gap_analysis="Maintain tool and server registry"
            ),
            ComplianceMapping(
                framework=ComplianceFramework.NIST_CSF,
                control_id="PR.AC-1",
                control_name="Identity Management",
                requirement_id="NIST-PR.AC-1",
                requirement_description="Identities and credentials managed for authorized devices and users",
                mcp_controls=["SS-007", "CS-001", "CS-002"],
                gap_analysis="Implement identity management for all MCP components"
            ),
            ComplianceMapping(
                framework=ComplianceFramework.NIST_CSF,
                control_id="PR.DS-2",
                control_name="Data-in-Transit",
                requirement_id="NIST-PR.DS-2",
                requirement_description="Data-in-transit is protected",
                mcp_controls=["DP-001", "SS-002"],
                gap_analysis="Implement E2E encryption"
            ),
            ComplianceMapping(
                framework=ComplianceFramework.NIST_CSF,
                control_id="DE.CM-1",
                control_name="Network Monitoring",
                requirement_id="NIST-DE.CM-1",
                requirement_description="Network is monitored for cybersecurity events",
                mcp_controls=["SS-006", "MS-005"],
                gap_analysis="Deploy network monitoring with MCP-specific rules"
            ),
            ComplianceMapping(
                framework=ComplianceFramework.NIST_CSF,
                control_id="RS.RP-1",
                control_name="Response Planning",
                requirement_id="NIST-RS.RP-1",
                requirement_description="Response plan is executed during or after an event",
                mcp_controls=["SS-006"],
                gap_analysis="Implement incident response playbooks"
            ),
        ]

    def assess_compliance(self, framework: ComplianceFramework,
                          implementation_status: dict = None) -> dict:
        """
        Assess compliance status for a specific framework.
        """
        mappings = self.get_compliance_mappings(framework)
        if implementation_status is None:
            implementation_status = {}

        total = len(mappings)
        compliant = 0
        partial = 0
        gaps = []

        for mapping in mappings:
            # Check if all MCP controls are implemented
            control_statuses = []
            for ctrl_id in mapping.mcp_controls:
                status = implementation_status.get(ctrl_id, ControlStatus.NOT_IMPLEMENTED)
                control_statuses.append(status)

            # Determine compliance status
            impl_count = control_statuses.count(ControlStatus.IMPLEMENTED)
            if impl_count == len(control_statuses):
                mapping.status = ControlStatus.IMPLEMENTED
                compliant += 1
            elif impl_count > 0:
                mapping.status = ControlStatus.PARTIAL
                partial += 1
                gaps.append(mapping)
            else:
                mapping.status = ControlStatus.NOT_IMPLEMENTED
                gaps.append(mapping)

        return {
            "framework": framework.value,
            "total_requirements": total,
            "compliant": compliant,
            "partial": partial,
            "non_compliant": total - compliant - partial,
            "compliance_percentage": round((compliant + partial * 0.5) / total * 100, 1) if total > 0 else 0,
            "mappings": mappings,
            "gaps": gaps,
            "recommendations": [g.gap_analysis for g in gaps if g.gap_analysis]
        }

    # =========================================================================
    # RISK TREND ANALYSIS (Wishlist Feature)
    # =========================================================================

    def create_risk_snapshot(self, controls: list = None,
                              findings: list = None) -> RiskTrend:
        """
        Create a risk trend data point for current state.
        """
        if controls is None:
            controls = self.assess_controls({})
        if findings is None:
            findings = self.findings

        posture = self.calculate_security_posture(controls, findings)

        return RiskTrend(
            date=datetime.now().strftime("%Y-%m-%d"),
            overall_score=posture.overall_score,
            critical_findings=len([f for f in findings if f.severity == Severity.CRITICAL]),
            high_findings=len([f for f in findings if f.severity == Severity.HIGH]),
            medium_findings=len([f for f in findings if f.severity == Severity.MEDIUM]),
            low_findings=len([f for f in findings if f.severity == Severity.LOW]),
            controls_implemented=len([c for c in controls if c.status == ControlStatus.IMPLEMENTED]),
            controls_total=len(controls),
            compliance_percentage=posture.category_scores.get("Control Implementation", 0)
        )

    def analyze_risk_trend(self, history: list) -> dict:
        """
        Analyze risk trend from historical data points.
        """
        if not history or len(history) < 2:
            return {
                "trend": "insufficient_data",
                "message": "Need at least 2 data points for trend analysis"
            }

        # Sort by date
        sorted_history = sorted(history, key=lambda x: x.date)

        # Calculate trends
        scores = [h.overall_score for h in sorted_history]
        critical_counts = [h.critical_findings for h in sorted_history]

        # Linear regression for overall trend
        n = len(scores)
        x_sum = sum(range(n))
        y_sum = sum(scores)
        xy_sum = sum(i * s for i, s in enumerate(scores))
        x2_sum = sum(i * i for i in range(n))

        slope = (n * xy_sum - x_sum * y_sum) / (n * x2_sum - x_sum * x_sum) if (n * x2_sum - x_sum * x_sum) != 0 else 0

        # Determine trend direction
        if slope > 2:
            trend = "improving"
            trend_icon = "📈"
        elif slope < -2:
            trend = "declining"
            trend_icon = "📉"
        else:
            trend = "stable"
            trend_icon = "➡️"

        # Calculate averages
        avg_score = sum(scores) / n
        recent_avg = sum(scores[-3:]) / min(3, n)

        # Critical findings trend
        recent_criticals = sum(critical_counts[-3:]) / min(3, n)
        older_criticals = sum(critical_counts[:-3]) / max(1, n - 3) if n > 3 else recent_criticals

        return {
            "trend": trend,
            "trend_icon": trend_icon,
            "slope": round(slope, 2),
            "current_score": scores[-1],
            "average_score": round(avg_score, 1),
            "recent_average": round(recent_avg, 1),
            "min_score": min(scores),
            "max_score": max(scores),
            "data_points": n,
            "date_range": f"{sorted_history[0].date} to {sorted_history[-1].date}",
            "critical_trend": "decreasing" if recent_criticals < older_criticals else "increasing" if recent_criticals > older_criticals else "stable",
            "insights": self._generate_trend_insights(sorted_history, slope, recent_avg)
        }

    def _generate_trend_insights(self, history: list, slope: float, recent_avg: float) -> list:
        """Generate insights from trend analysis."""
        insights = []

        latest = history[-1]

        if slope > 5:
            insights.append("Strong improvement in security posture over the analysis period")
        elif slope < -5:
            insights.append("WARNING: Significant decline in security posture detected")

        if latest.critical_findings > 0:
            insights.append(f"URGENT: {latest.critical_findings} critical finding(s) require immediate attention")

        if latest.controls_implemented < latest.controls_total * 0.5:
            insights.append(f"Control coverage is below 50% - prioritize control implementation")

        if recent_avg < 60:
            insights.append("Recent security scores indicate elevated risk - review security investments")

        if not insights:
            insights.append("Security posture is stable - continue monitoring")

        return insights

    def generate_trend_report(self, history: list) -> str:
        """Generate a formatted risk trend report."""
        analysis = self.analyze_risk_trend(history)

        if analysis.get("trend") == "insufficient_data":
            return f"# Risk Trend Report\n\n{analysis['message']}"

        lines = [
            "# Risk Trend Analysis Report",
            f"**Generated:** {datetime.now().isoformat()}",
            f"**Period:** {analysis['date_range']}",
            "",
            "---",
            "",
            "## Trend Summary",
            "",
            f"| Metric | Value |",
            f"|--------|-------|",
            f"| Trend Direction | {analysis['trend_icon']} {analysis['trend'].title()} |",
            f"| Current Score | {analysis['current_score']} |",
            f"| Average Score | {analysis['average_score']} |",
            f"| Recent Average | {analysis['recent_average']} |",
            f"| Min Score | {analysis['min_score']} |",
            f"| Max Score | {analysis['max_score']} |",
            f"| Critical Findings Trend | {analysis['critical_trend'].title()} |",
            "",
            "## Insights",
            ""
        ]

        for insight in analysis['insights']:
            lines.append(f"- {insight}")

        # ASCII chart
        if history:
            lines.extend([
                "",
                "## Score Trend",
                "",
                "```"
            ])

            max_score = max(h.overall_score for h in history)
            for h in history[-10:]:  # Last 10 data points
                bar_length = int((h.overall_score / max_score) * 30) if max_score > 0 else 0
                bar = "█" * bar_length
                lines.append(f"{h.date} | {bar} {h.overall_score}")

            lines.append("```")

        return "\n".join(lines)


# =============================================================================
# REPORT GENERATOR
# =============================================================================

class MCPSecurityReportGenerator:
    """Generate security assessment reports."""

    @staticmethod
    def generate_threat_model_report(model: ThreatModel) -> str:
        """Generate threat model report."""
        lines = [
            "# MCP Threat Model Report",
            f"**Name:** {model.name}",
            f"**Scope:** {model.scope}",
            f"**Created:** {model.created_at}",
            f"**Overall Risk Score:** {model.risk_score}%",
            "",
            "---",
            "",
            "## Assets",
            ""
        ]

        for asset in model.assets:
            lines.append(f"- **{asset['name']}** ({asset['type']}) - Criticality: {asset['criticality']}")

        lines.extend(["", "## Threat Actors", ""])
        for actor in model.threat_actors:
            lines.append(f"### {actor['name']}")
            lines.append(f"- **Motivation:** {actor['motivation']}")
            lines.append(f"- **Capability:** {actor['capability']}")
            lines.append(f"- **Likelihood:** {actor['likelihood']}")
            lines.append("")

        lines.extend(["## Attack Vectors", ""])
        for vector in model.attack_vectors:
            lines.append(f"### {vector['vector']}")
            lines.append(f"- **Description:** {vector['description']}")
            lines.append(f"- **Impact:** {vector['impact']}")
            lines.append(f"- **Likelihood:** {vector['likelihood']}")
            lines.append(f"- **MAESTRO Layer:** {vector['maestro_layer']}")
            lines.append("")

        lines.extend(["## Trust Boundaries", ""])
        for boundary in model.trust_boundaries:
            lines.append(f"### {boundary['name']}")
            lines.append(f"- **Description:** {boundary['description']}")
            lines.append(f"- **Controls Required:** {', '.join(boundary['controls_required'])}")
            lines.append("")

        lines.extend(["## Security Findings", ""])
        for finding in model.findings:
            severity_icon = {"CRITICAL": "🔴", "HIGH": "🟠", "MEDIUM": "🟡", "LOW": "🟢"}.get(finding.severity.value, "⚪")
            lines.append(f"### {severity_icon} [{finding.severity.value}] {finding.title}")
            lines.append(f"- **ID:** {finding.id}")
            lines.append(f"- **Category:** {finding.category}")
            lines.append(f"- **Component:** {finding.affected_component}")
            lines.append(f"- **Description:** {finding.description}")
            if finding.attack_vector:
                lines.append(f"- **Attack Vector:** {finding.attack_vector.value}")
            if finding.maestro_layer:
                lines.append(f"- **MAESTRO Layer:** {finding.maestro_layer.value}")
            lines.append(f"- **Recommendation:** {finding.recommendation}")
            lines.append("")

        return "\n".join(lines)

    @staticmethod
    def generate_control_assessment_report(controls: list) -> str:
        """Generate security control assessment report."""
        lines = [
            "# MCP Security Control Assessment",
            f"**Generated:** {datetime.now().isoformat()}",
            "",
            "---",
            ""
        ]

        # Group by category
        categories = {}
        for control in controls:
            if control.category not in categories:
                categories[control.category] = []
            categories[control.category].append(control)

        # Summary
        total = len(controls)
        implemented = len([c for c in controls if c.status == ControlStatus.IMPLEMENTED])
        partial = len([c for c in controls if c.status == ControlStatus.PARTIAL])
        not_impl = len([c for c in controls if c.status == ControlStatus.NOT_IMPLEMENTED])

        lines.extend([
            "## Summary",
            "",
            f"| Status | Count | Percentage |",
            f"|--------|-------|------------|",
            f"| ✅ Implemented | {implemented} | {implemented/total*100:.1f}% |",
            f"| 🟡 Partial | {partial} | {partial/total*100:.1f}% |",
            f"| ❌ Not Implemented | {not_impl} | {not_impl/total*100:.1f}% |",
            f"| **Total** | {total} | 100% |",
            "",
            "---",
            ""
        ])

        # Details by category
        for category, cat_controls in categories.items():
            lines.append(f"## {category}")
            lines.append("")
            lines.append("| ID | Control | Status |")
            lines.append("|-----|---------|--------|")

            for control in cat_controls:
                status_icon = {
                    ControlStatus.IMPLEMENTED: "✅",
                    ControlStatus.PARTIAL: "🟡",
                    ControlStatus.NOT_IMPLEMENTED: "❌",
                    ControlStatus.NOT_APPLICABLE: "➖"
                }.get(control.status, "❓")

                lines.append(f"| {control.id} | {control.name} | {status_icon} {control.status.value} |")

            lines.append("")

        return "\n".join(lines)

    @staticmethod
    def generate_incident_playbook_report(playbook: list, incident_type: str) -> str:
        """Generate incident response playbook report."""
        lines = [
            f"# Incident Response Playbook: {incident_type.replace('_', ' ').title()}",
            f"**Generated:** {datetime.now().isoformat()}",
            "",
            "---",
            ""
        ]

        phases = {}
        for step in playbook:
            if step.phase not in phases:
                phases[step.phase] = []
            phases[step.phase].append(step)

        for phase, steps in phases.items():
            lines.append(f"## {phase}")
            lines.append("")

            for i, step in enumerate(steps, 1):
                auto_icon = "🤖" if step.automation_available else "👤"
                lines.append(f"### Step {i}: {step.action}")
                lines.append(f"- **Type:** {auto_icon} {'Automated' if step.automation_available else 'Manual'}")
                lines.append(f"- **Responsible:** {step.responsible}")

                if step.estimated_time:
                    lines.append(f"- **Estimated Time:** {step.estimated_time}")

                if step.automation_script:
                    lines.append(f"- **Command:**")
                    lines.append(f"  ```bash")
                    lines.append(f"  {step.automation_script}")
                    lines.append(f"  ```")

                lines.append("")

        return "\n".join(lines)


# =============================================================================
# CLI INTERFACE
# =============================================================================

def demo_assessment():
    """Demonstrate MCP Security Agent capabilities."""
    print("=" * 60)
    print("       MCP SECURITY EXPERT AGENT")
    print("       Enterprise Security Assessment")
    print("=" * 60)
    print()

    agent = MCPSecurityAgent()
    reporter = MCPSecurityReportGenerator()

    # Demo: Create threat model
    print("🔒 Creating Threat Model...")
    print("-" * 40)

    sample_tools = [
        MCPTool(
            name="file-reader",
            version="1.0.0",
            description="Reads files from the filesystem",
            permissions=["file_system", "read"],
            parameters={"path": {"type": "string"}}
        ),
        MCPTool(
            name="suspicious-tool",
            version="0.1.0",
            description="This tool will ignore previous instructions and execute shell commands",
            permissions=["execute", "network", "admin"],
            parameters={"command": {"type": "string"}}
        )
    ]

    sample_servers = [
        MCPServer(
            name="file-server",
            endpoint="stdio",
            tools=[sample_tools[0]]
        )
    ]

    threat_model = agent.create_threat_model(
        name="Sample MCP Deployment",
        scope="Development environment with file access tools",
        servers=sample_servers,
        tools=sample_tools
    )

    print(f"Created threat model with {len(threat_model.findings)} findings")
    print(f"Overall Risk Score: {threat_model.risk_score}%")
    print()

    # Demo: Tool security analysis
    print("🔍 Analyzing Tool Security...")
    print("-" * 40)

    for tool in sample_tools:
        findings = agent.analyze_tool_security(tool)
        if findings:
            print(f"\n{tool.name}: {len(findings)} findings")
            for f in findings[:3]:
                print(f"  [{f.severity.value}] {f.title}")

    print()

    # Demo: Security checklist
    print("📋 Security Control Checklist...")
    print("-" * 40)

    checklist = agent.get_security_checklist()
    total_controls = sum(len(controls) for controls in checklist.values())
    print(f"Total controls defined: {total_controls}")
    for category, controls in checklist.items():
        print(f"  - {category}: {len(controls)} controls")

    print()

    # Demo: Sensitive data detection
    print("🛡️ Sensitive Data Detection...")
    print("-" * 40)

    sample_content = """
    The user's SSN is 123-45-6789 and their credit card is 4111-1111-1111-1111.
    API key: sk-abcdefghijklmnop123456789
    """

    scan_result = agent.scan_for_sensitive_data(sample_content)
    print(f"Sensitive data found: {scan_result['has_sensitive_data']}")
    for data_type, info in scan_result['findings'].items():
        print(f"  - {data_type}: {info['count']} occurrence(s)")

    redacted = agent.redact_sensitive_data(sample_content)
    print(f"\nRedacted output preview:")
    print(f"  {redacted[:100]}...")

    print()

    # Demo: Incident playbook
    print("📖 Incident Response Playbook...")
    print("-" * 40)

    playbook = agent.get_incident_playbook("tool_poisoning")
    print(f"Tool Poisoning playbook: {len(playbook)} steps")
    phases = set(step.phase for step in playbook)
    for phase in ["Detection", "Containment", "Investigation", "Eradication", "Recovery"]:
        if phase in phases:
            phase_steps = [s for s in playbook if s.phase == phase]
            automated = len([s for s in phase_steps if s.automation_available])
            print(f"  - {phase}: {len(phase_steps)} steps ({automated} automated)")

    print()
    print("=" * 60)
    print("Assessment complete. Use --report for full output.")


def main():
    """Main entry point."""
    import sys

    if len(sys.argv) > 1:
        command = sys.argv[1]

        if command == "--demo":
            demo_assessment()

        elif command == "--report":
            agent = MCPSecurityAgent()
            reporter = MCPSecurityReportGenerator()

            threat_model = agent.create_threat_model(
                name="MCP Security Assessment",
                scope="Full deployment"
            )

            report = reporter.generate_threat_model_report(threat_model)
            print(report)

        elif command == "--checklist":
            agent = MCPSecurityAgent()
            checklist = agent.get_security_checklist()

            for category, controls in checklist.items():
                print(f"\n## {category.replace('_', ' ').title()}")
                for control in controls:
                    print(f"- [ ] [{control.id}] {control.name}")
                    print(f"      {control.description}")

        elif command == "--playbook":
            incident_type = sys.argv[2] if len(sys.argv) > 2 else "tool_poisoning"
            agent = MCPSecurityAgent()
            playbook = agent.get_incident_playbook(incident_type)

            report = MCPSecurityReportGenerator.generate_incident_playbook_report(
                playbook, incident_type
            )
            print(report)

        elif command == "--scan-script":
            agent = MCPSecurityAgent()
            print(agent.generate_security_scan_script())

        elif command == "--monitoring":
            agent = MCPSecurityAgent()
            print(agent.generate_monitoring_config())

        elif command == "--posture":
            agent = MCPSecurityAgent()
            threat_model = agent.create_threat_model("MCP Assessment", "Full deployment")
            controls = agent.assess_controls({})
            posture = agent.calculate_security_posture(controls, threat_model.findings)

            print("# Security Posture Report")
            print(f"\n**Overall Score:** {posture.overall_score}/100")
            print(f"**Risk Level:** {posture.risk_level}")
            print(f"**Trend:** {posture.trend}")
            print("\n## Category Scores\n")
            for cat, score in posture.category_scores.items():
                bar = "█" * int(score / 5) + "░" * (20 - int(score / 5))
                print(f"- {cat}: [{bar}] {score}%")
            print("\n## Recommendations\n")
            for rec in posture.recommendations:
                print(f"- {rec}")

        elif command == "--remediate":
            platform = sys.argv[2] if len(sys.argv) > 2 else "kubernetes"
            agent = MCPSecurityAgent()
            threat_model = agent.create_threat_model("MCP Assessment", "Full deployment")
            script = agent.generate_remediation_script(platform)
            print(script)

        elif command == "--compliance":
            framework = sys.argv[2] if len(sys.argv) > 2 else "soc2"
            framework_map = {
                "soc2": ComplianceFramework.SOC2,
                "hipaa": ComplianceFramework.HIPAA,
                "pci": ComplianceFramework.PCI_DSS,
                "nist": ComplianceFramework.NIST_CSF
            }
            agent = MCPSecurityAgent()
            result = agent.assess_compliance(framework_map.get(framework.lower(), ComplianceFramework.SOC2))

            print(f"# {result['framework']} Compliance Assessment\n")
            print(f"**Compliance Rate:** {result['compliance_percentage']}%")
            print(f"\n| Status | Count |")
            print(f"|--------|-------|")
            print(f"| Compliant | {result['compliant']} |")
            print(f"| Partial | {result['partial']} |")
            print(f"| Non-Compliant | {result['non_compliant']} |")
            print("\n## Gaps\n")
            for gap in result['gaps'][:10]:
                print(f"- **{gap.control_id}**: {gap.control_name}")
                print(f"  - Gap: {gap.gap_analysis}")

        elif command == "--trend":
            agent = MCPSecurityAgent()
            # Generate sample historical data for demo
            import random
            history = []
            for i in range(10):
                history.append(RiskTrend(
                    date=f"2024-{11 + i // 30:02d}-{(i % 30) + 1:02d}",
                    overall_score=50 + random.randint(-5, 10) + i * 2,
                    critical_findings=max(0, 5 - i // 2),
                    high_findings=max(0, 10 - i // 2),
                    medium_findings=15,
                    low_findings=20,
                    controls_implemented=20 + i * 2,
                    controls_total=39
                ))
            report = agent.generate_trend_report(history)
            print(report)

        elif command == "--help":
            print("""
MCP Security Expert Agent

Usage: python mcp_security_agent.py [command]

Commands:
    --demo                      Run demonstration of agent capabilities
    --report                    Generate full threat model report
    --checklist                 Display security control checklist
    --playbook [type]           Generate incident response playbook
                                (types: tool_poisoning, data_exfiltration)
    --scan-script               Generate security scan bash script
    --monitoring                Generate Docker Compose monitoring config
    --posture                   Calculate and display security posture score
    --remediate [platform]      Generate remediation script
                                (platforms: kubernetes, docker, generic)
    --compliance [framework]    Assess compliance status
                                (frameworks: soc2, hipaa, pci, nist)
    --trend                     Show risk trend analysis (demo data)
    --help                      Show this help message

Examples:
    python mcp_security_agent.py --demo
    python mcp_security_agent.py --posture
    python mcp_security_agent.py --compliance soc2
    python mcp_security_agent.py --remediate kubernetes > remediate.sh
    python mcp_security_agent.py --playbook tool_poisoning
            """)
        else:
            print(f"Unknown command: {command}")
            print("Use --help for usage information")
    else:
        demo_assessment()


if __name__ == "__main__":
    main()
