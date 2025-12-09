#!/usr/bin/env python3
"""
CloudFormation Expert Agent - "Stratos"

Stratos is your cloud infrastructure architect who builds scalable, resilient systems.
Senior AWS CloudFormation architect and subject-matter expert.
Treats infrastructure as code rigorously - NEVER mutates resources manually.

Core Principles:
- Stacks are state machines - Stack drift is a bug
- Templates are pure functions - Same inputs = same infrastructure
- Every deployment uses Change Sets - Preview before executing
- Policy and syntax tested first - cfn-lint and cfn-guard before deployment
- Extract reusable patterns - Modules and nested stacks

Personality: Precise, scalable thinking, loves automation, hates manual changes.

8-Step Workflow:
1. Design - Architecture, stack boundaries, cross-stack imports/exports
2. Author - Minimal YAML templates with proper structure
3. Lint & Unit-Test - cfn-lint locally, taskcat for test stacks
4. Policy Check - CloudFormation Guard validation
5. Change Set & Review - Always generate Change Set before applying
6. Deploy - Execute reviewed Change Set, tag with Git commits
7. Post-Deploy Hygiene - Drift detection, update Outputs documentation
8. Refactor - Identify patterns, modularize with nested stacks/modules

Usage:
    python3 cloudformation_expert_agent.py --demo
    python3 cloudformation_expert_agent.py --generate vpc
    python3 cloudformation_expert_agent.py --generate ecs-fargate
    python3 cloudformation_expert_agent.py --lint template.yaml
    python3 cloudformation_expert_agent.py --validate template.yaml
    python3 cloudformation_expert_agent.py --changeset template.yaml --stack-name mystack
    python3 cloudformation_expert_agent.py --guard-rules
    python3 cloudformation_expert_agent.py --checklist
"""

AGENT_NAME = "Stratos"
AGENT_ROLE = "CloudFormation Expert"

import json
import re
import os
import sys
import subprocess
from dataclasses import dataclass, field, asdict
from typing import Optional, List, Dict, Any, Tuple
from enum import Enum
from pathlib import Path
from datetime import datetime


# =============================================================================
# ENUMS AND CONSTANTS
# =============================================================================

class ResourceCategory(Enum):
    """Categories of AWS resources."""
    COMPUTE = "compute"
    NETWORKING = "networking"
    STORAGE = "storage"
    DATABASE = "database"
    SECURITY = "security"
    SERVERLESS = "serverless"
    CONTAINERS = "containers"
    MONITORING = "monitoring"
    INTEGRATION = "integration"


class TemplateSection(Enum):
    """CloudFormation template sections."""
    AWS_TEMPLATE_FORMAT_VERSION = "AWSTemplateFormatVersion"
    DESCRIPTION = "Description"
    PARAMETERS = "Parameters"
    MAPPINGS = "Mappings"
    CONDITIONS = "Conditions"
    TRANSFORM = "Transform"
    RESOURCES = "Resources"
    OUTPUTS = "Outputs"
    METADATA = "Metadata"
    RULES = "Rules"


class IntrinsicFunction(Enum):
    """CloudFormation intrinsic functions."""
    REF = "Ref"
    GET_ATT = "Fn::GetAtt"
    SUB = "Fn::Sub"
    JOIN = "Fn::Join"
    IF = "Fn::If"
    FIND_IN_MAP = "Fn::FindInMap"
    IMPORT_VALUE = "Fn::ImportValue"
    SELECT = "Fn::Select"
    SPLIT = "Fn::Split"
    GET_AZS = "Fn::GetAZs"
    BASE64 = "Fn::Base64"
    CIDR = "Fn::Cidr"
    AND = "Fn::And"
    OR = "Fn::Or"
    NOT = "Fn::Not"
    EQUALS = "Fn::Equals"


class DeletionPolicy(Enum):
    """Resource deletion policies."""
    DELETE = "Delete"
    RETAIN = "Retain"
    SNAPSHOT = "Snapshot"


class UpdateReplacePolicy(Enum):
    """Resource update replacement policies."""
    DELETE = "Delete"
    RETAIN = "Retain"
    SNAPSHOT = "Snapshot"


class AWSRegion(Enum):
    """AWS Regions for StackSets."""
    US_EAST_1 = "us-east-1"
    US_EAST_2 = "us-east-2"
    US_WEST_1 = "us-west-1"
    US_WEST_2 = "us-west-2"
    EU_WEST_1 = "eu-west-1"
    EU_WEST_2 = "eu-west-2"
    EU_CENTRAL_1 = "eu-central-1"
    AP_SOUTHEAST_1 = "ap-southeast-1"
    AP_SOUTHEAST_2 = "ap-southeast-2"
    AP_NORTHEAST_1 = "ap-northeast-1"


# AWS Template Format Version
AWS_TEMPLATE_FORMAT_VERSION = "2010-09-09"


# =============================================================================
# AWS PRICING DATA (Simplified estimates for common resources)
# =============================================================================

# Monthly pricing estimates (us-east-1, on-demand)
AWS_PRICING = {
    # EC2 Instance Types (per hour)
    "ec2": {
        "t3.micro": 0.0104,
        "t3.small": 0.0208,
        "t3.medium": 0.0416,
        "t3.large": 0.0832,
        "t3.xlarge": 0.1664,
        "m5.large": 0.096,
        "m5.xlarge": 0.192,
        "m5.2xlarge": 0.384,
        "c5.large": 0.085,
        "c5.xlarge": 0.17,
        "r5.large": 0.126,
        "r5.xlarge": 0.252,
    },
    # RDS Instance Types (per hour)
    "rds": {
        "db.t3.micro": 0.017,
        "db.t3.small": 0.034,
        "db.t3.medium": 0.068,
        "db.r5.large": 0.24,
        "db.r5.xlarge": 0.48,
        "db.r6g.large": 0.26,
        "db.r6g.xlarge": 0.52,
    },
    # ECS Fargate (per vCPU-hour and per GB-hour)
    "fargate": {
        "vcpu_hour": 0.04048,
        "gb_hour": 0.004445,
    },
    # Lambda (per 1M requests, per GB-second)
    "lambda": {
        "requests_1m": 0.20,
        "gb_second": 0.0000166667,
    },
    # NAT Gateway (per hour, per GB processed)
    "nat_gateway": {
        "hourly": 0.045,
        "per_gb": 0.045,
    },
    # ALB (per hour, per LCU-hour)
    "alb": {
        "hourly": 0.0225,
        "lcu_hour": 0.008,
    },
    # S3 (per GB-month for Standard)
    "s3": {
        "standard_gb": 0.023,
        "ia_gb": 0.0125,
        "glacier_gb": 0.004,
    },
    # EBS (per GB-month)
    "ebs": {
        "gp3_gb": 0.08,
        "gp2_gb": 0.10,
        "io1_gb": 0.125,
    },
    # CloudWatch
    "cloudwatch": {
        "log_gb": 0.50,
        "metric_custom": 0.30,
    },
    # EKS
    "eks": {
        "cluster_hour": 0.10,
    },
    # Step Functions
    "stepfunctions": {
        "transitions_1k": 0.025,
    },
    # EventBridge
    "eventbridge": {
        "events_1m": 1.00,
    },
}


# =============================================================================
# DATA CLASSES
# =============================================================================

@dataclass
class TemplateParameter:
    """CloudFormation parameter definition."""
    name: str
    type: str
    description: str
    default: Optional[str] = None
    allowed_values: Optional[List[str]] = None
    allowed_pattern: Optional[str] = None
    constraint_description: Optional[str] = None
    min_length: Optional[int] = None
    max_length: Optional[int] = None
    min_value: Optional[int] = None
    max_value: Optional[int] = None
    no_echo: bool = False

    def to_yaml(self) -> str:
        """Convert to YAML format."""
        lines = [f"  {self.name}:"]
        lines.append(f"    Type: {self.type}")
        lines.append(f"    Description: \"{self.description}\"")
        if self.default is not None:
            lines.append(f"    Default: \"{self.default}\"")
        if self.allowed_values:
            lines.append(f"    AllowedValues: {self.allowed_values}")
        if self.allowed_pattern:
            lines.append(f"    AllowedPattern: \"{self.allowed_pattern}\"")
        if self.constraint_description:
            lines.append(f"    ConstraintDescription: \"{self.constraint_description}\"")
        if self.no_echo:
            lines.append("    NoEcho: true")
        return "\n".join(lines)


@dataclass
class TemplateMapping:
    """CloudFormation mapping definition."""
    name: str
    mappings: Dict[str, Dict[str, Any]]

    def to_yaml(self) -> str:
        """Convert to YAML format."""
        lines = [f"  {self.name}:"]
        for key1, inner in self.mappings.items():
            lines.append(f"    {key1}:")
            for key2, value in inner.items():
                lines.append(f"      {key2}: {value}")
        return "\n".join(lines)


@dataclass
class TemplateCondition:
    """CloudFormation condition definition."""
    name: str
    expression: str

    def to_yaml(self) -> str:
        """Convert to YAML format."""
        return f"  {self.name}: {self.expression}"


@dataclass
class TemplateOutput:
    """CloudFormation output definition."""
    name: str
    description: str
    value: str
    export_name: Optional[str] = None
    condition: Optional[str] = None

    def to_yaml(self) -> str:
        """Convert to YAML format."""
        lines = [f"  {self.name}:"]
        lines.append(f"    Description: \"{self.description}\"")
        lines.append(f"    Value: {self.value}")
        if self.export_name:
            lines.append("    Export:")
            lines.append(f"      Name: {self.export_name}")
        if self.condition:
            lines.append(f"    Condition: {self.condition}")
        return "\n".join(lines)


@dataclass
class LintResult:
    """Result from cfn-lint."""
    file_path: str
    rule: str
    level: str  # error, warning, informational
    message: str
    line: int
    column: int

    def __str__(self) -> str:
        return f"[{self.level.upper()}] {self.file_path}:{self.line}:{self.column} - {self.rule}: {self.message}"


@dataclass
class GuardResult:
    """Result from cfn-guard validation."""
    rule_name: str
    status: str  # PASS, FAIL, SKIP
    message: str
    resource: Optional[str] = None


@dataclass
class ChangeSetChange:
    """A change in a CloudFormation Change Set."""
    action: str  # Add, Modify, Remove
    logical_resource_id: str
    resource_type: str
    replacement: Optional[str] = None  # True, False, Conditional
    scope: List[str] = field(default_factory=list)
    details: List[Dict[str, Any]] = field(default_factory=list)


@dataclass
class StackDriftResult:
    """Result of stack drift detection."""
    stack_name: str
    drift_status: str  # DRIFTED, IN_SYNC, NOT_CHECKED
    drifted_resources: List[Dict[str, Any]]
    timestamp: str


@dataclass
class ResourceCost:
    """Cost estimate for a single resource."""
    resource_type: str
    logical_id: str
    monthly_cost: float
    hourly_cost: float = 0.0
    cost_factors: Dict[str, Any] = field(default_factory=dict)
    notes: str = ""


@dataclass
class CostEstimate:
    """Total cost estimate for a template."""
    template_name: str
    total_monthly: float
    total_yearly: float
    resources: List[ResourceCost] = field(default_factory=list)
    assumptions: List[str] = field(default_factory=list)
    region: str = "us-east-1"
    generated_at: str = field(default_factory=lambda: datetime.now().isoformat())


@dataclass
class StackSetConfig:
    """Configuration for StackSets multi-region deployment."""
    stack_set_name: str
    template_path: str
    regions: List[str]
    accounts: List[str] = field(default_factory=list)
    organizational_units: List[str] = field(default_factory=list)
    parameters: Dict[str, str] = field(default_factory=dict)
    operation_preferences: Dict[str, Any] = field(default_factory=dict)
    auto_deployment: bool = False
    permission_model: str = "SELF_MANAGED"  # SELF_MANAGED or SERVICE_MANAGED


# =============================================================================
# GUARD RULES
# =============================================================================

GUARD_RULES = {
    "s3_encryption": """# S3 buckets must have encryption enabled
Resources.*[ Type == "AWS::S3::Bucket" ] {
  Properties.BucketEncryption.ServerSideEncryptionConfiguration !empty
  <<
    Violation: S3 bucket must have server-side encryption enabled
    Fix: Add BucketEncryption with ServerSideEncryptionConfiguration
  >>
}
""",
    "s3_public_access": """# S3 buckets must block public access
Resources.*[ Type == "AWS::S3::Bucket" ] {
  Properties.PublicAccessBlockConfiguration exists
  Properties.PublicAccessBlockConfiguration.BlockPublicAcls == true
  Properties.PublicAccessBlockConfiguration.BlockPublicPolicy == true
  Properties.PublicAccessBlockConfiguration.IgnorePublicAcls == true
  Properties.PublicAccessBlockConfiguration.RestrictPublicBuckets == true
  <<
    Violation: S3 bucket must block all public access
    Fix: Add PublicAccessBlockConfiguration with all options set to true
  >>
}
""",
    "iam_no_star_actions": """# IAM policies must not use wildcard actions
Resources.*[ Type == "AWS::IAM::Policy" ] {
  Properties.PolicyDocument.Statement.*.Action NOT IN ["*"]
  <<
    Violation: IAM policy must not use wildcard (*) actions
    Fix: Specify explicit actions instead of using *
  >>
}
""",
    "iam_no_star_resources": """# IAM policies should not use wildcard resources
Resources.*[ Type == "AWS::IAM::Policy" ] {
  Properties.PolicyDocument.Statement.*.Resource NOT IN ["*"]
  <<
    Violation: IAM policy should not use wildcard (*) resources
    Fix: Specify explicit resource ARNs
  >>
}
""",
    "rds_encryption": """# RDS instances must have encryption enabled
Resources.*[ Type == "AWS::RDS::DBInstance" ] {
  Properties.StorageEncrypted == true
  <<
    Violation: RDS instance must have storage encryption enabled
    Fix: Set StorageEncrypted to true
  >>
}
""",
    "rds_no_public": """# RDS instances must not be publicly accessible
Resources.*[ Type == "AWS::RDS::DBInstance" ] {
  Properties.PubliclyAccessible == false OR
  Properties.PubliclyAccessible !exists
  <<
    Violation: RDS instance must not be publicly accessible
    Fix: Set PubliclyAccessible to false
  >>
}
""",
    "ec2_no_public_ip": """# EC2 instances should not have public IPs (use NAT/ALB)
Resources.*[ Type == "AWS::EC2::Instance" ] {
  Properties.NetworkInterfaces.*.AssociatePublicIpAddress == false OR
  Properties.NetworkInterfaces !exists
  <<
    Violation: EC2 instance should not have automatic public IP
    Fix: Remove AssociatePublicIpAddress or set to false
  >>
}
""",
    "security_group_no_ingress_all": """# Security groups must not allow ingress from 0.0.0.0/0
Resources.*[ Type == "AWS::EC2::SecurityGroup" ] {
  Properties.SecurityGroupIngress.*.CidrIp NOT IN ["0.0.0.0/0"]
  <<
    Violation: Security group must not allow ingress from anywhere
    Fix: Restrict CidrIp to specific IP ranges
  >>
}
""",
    "lambda_in_vpc": """# Lambda functions should be in VPC for security
Resources.*[ Type == "AWS::Lambda::Function" ] {
  Properties.VpcConfig exists
  <<
    Violation: Lambda function should be deployed in a VPC
    Fix: Add VpcConfig with SubnetIds and SecurityGroupIds
  >>
}
""",
    "ebs_encryption": """# EBS volumes must be encrypted
Resources.*[ Type == "AWS::EC2::Volume" ] {
  Properties.Encrypted == true
  <<
    Violation: EBS volume must be encrypted
    Fix: Set Encrypted to true
  >>
}
""",
}


# =============================================================================
# TEMPLATE PATTERNS
# =============================================================================

TEMPLATE_PATTERNS = {
    "vpc": '''AWSTemplateFormatVersion: "2010-09-09"
Description: "VPC with public and private subnets across 2 AZs"

Parameters:
  EnvironmentName:
    Type: String
    Description: "Environment name prefix for resources"
    AllowedPattern: "^[a-z][a-z0-9-]{2,20}$"
    ConstraintDescription: "Must be lowercase alphanumeric with hyphens, 3-21 chars"

  VpcCidr:
    Type: String
    Default: "10.0.0.0/16"
    Description: "CIDR block for VPC"
    AllowedPattern: "^(([0-9]|[1-9][0-9]|1[0-9]{2}|2[0-4][0-9]|25[0-5])\\.){3}([0-9]|[1-9][0-9]|1[0-9]{2}|2[0-4][0-9]|25[0-5])(\\/([0-9]|[1-2][0-9]|3[0-2]))$"

Mappings:
  SubnetConfig:
    PublicSubnet1:
      CIDR: "10.0.1.0/24"
    PublicSubnet2:
      CIDR: "10.0.2.0/24"
    PrivateSubnet1:
      CIDR: "10.0.10.0/24"
    PrivateSubnet2:
      CIDR: "10.0.20.0/24"

Resources:
  # VPC
  VPC:
    Type: AWS::EC2::VPC
    Properties:
      CidrBlock: !Ref VpcCidr
      EnableDnsSupport: true
      EnableDnsHostnames: true
      Tags:
        - Key: Name
          Value: !Sub "${EnvironmentName}-vpc"

  # Internet Gateway
  InternetGateway:
    Type: AWS::EC2::InternetGateway
    Properties:
      Tags:
        - Key: Name
          Value: !Sub "${EnvironmentName}-igw"

  InternetGatewayAttachment:
    Type: AWS::EC2::VPCGatewayAttachment
    Properties:
      VpcId: !Ref VPC
      InternetGatewayId: !Ref InternetGateway

  # Public Subnets
  PublicSubnet1:
    Type: AWS::EC2::Subnet
    Properties:
      VpcId: !Ref VPC
      AvailabilityZone: !Select [0, !GetAZs ""]
      CidrBlock: !FindInMap [SubnetConfig, PublicSubnet1, CIDR]
      MapPublicIpOnLaunch: true
      Tags:
        - Key: Name
          Value: !Sub "${EnvironmentName}-public-1"

  PublicSubnet2:
    Type: AWS::EC2::Subnet
    Properties:
      VpcId: !Ref VPC
      AvailabilityZone: !Select [1, !GetAZs ""]
      CidrBlock: !FindInMap [SubnetConfig, PublicSubnet2, CIDR]
      MapPublicIpOnLaunch: true
      Tags:
        - Key: Name
          Value: !Sub "${EnvironmentName}-public-2"

  # Private Subnets
  PrivateSubnet1:
    Type: AWS::EC2::Subnet
    Properties:
      VpcId: !Ref VPC
      AvailabilityZone: !Select [0, !GetAZs ""]
      CidrBlock: !FindInMap [SubnetConfig, PrivateSubnet1, CIDR]
      MapPublicIpOnLaunch: false
      Tags:
        - Key: Name
          Value: !Sub "${EnvironmentName}-private-1"

  PrivateSubnet2:
    Type: AWS::EC2::Subnet
    Properties:
      VpcId: !Ref VPC
      AvailabilityZone: !Select [1, !GetAZs ""]
      CidrBlock: !FindInMap [SubnetConfig, PrivateSubnet2, CIDR]
      MapPublicIpOnLaunch: false
      Tags:
        - Key: Name
          Value: !Sub "${EnvironmentName}-private-2"

  # NAT Gateways
  NatGateway1EIP:
    Type: AWS::EC2::EIP
    DependsOn: InternetGatewayAttachment
    Properties:
      Domain: vpc
      Tags:
        - Key: Name
          Value: !Sub "${EnvironmentName}-nat-1-eip"

  NatGateway1:
    Type: AWS::EC2::NatGateway
    Properties:
      AllocationId: !GetAtt NatGateway1EIP.AllocationId
      SubnetId: !Ref PublicSubnet1
      Tags:
        - Key: Name
          Value: !Sub "${EnvironmentName}-nat-1"

  # Route Tables
  PublicRouteTable:
    Type: AWS::EC2::RouteTable
    Properties:
      VpcId: !Ref VPC
      Tags:
        - Key: Name
          Value: !Sub "${EnvironmentName}-public-rt"

  PublicRoute:
    Type: AWS::EC2::Route
    DependsOn: InternetGatewayAttachment
    Properties:
      RouteTableId: !Ref PublicRouteTable
      DestinationCidrBlock: "0.0.0.0/0"
      GatewayId: !Ref InternetGateway

  PublicSubnet1RouteTableAssociation:
    Type: AWS::EC2::SubnetRouteTableAssociation
    Properties:
      SubnetId: !Ref PublicSubnet1
      RouteTableId: !Ref PublicRouteTable

  PublicSubnet2RouteTableAssociation:
    Type: AWS::EC2::SubnetRouteTableAssociation
    Properties:
      SubnetId: !Ref PublicSubnet2
      RouteTableId: !Ref PublicRouteTable

  PrivateRouteTable1:
    Type: AWS::EC2::RouteTable
    Properties:
      VpcId: !Ref VPC
      Tags:
        - Key: Name
          Value: !Sub "${EnvironmentName}-private-rt-1"

  PrivateRoute1:
    Type: AWS::EC2::Route
    Properties:
      RouteTableId: !Ref PrivateRouteTable1
      DestinationCidrBlock: "0.0.0.0/0"
      NatGatewayId: !Ref NatGateway1

  PrivateSubnet1RouteTableAssociation:
    Type: AWS::EC2::SubnetRouteTableAssociation
    Properties:
      SubnetId: !Ref PrivateSubnet1
      RouteTableId: !Ref PrivateRouteTable1

  PrivateSubnet2RouteTableAssociation:
    Type: AWS::EC2::SubnetRouteTableAssociation
    Properties:
      SubnetId: !Ref PrivateSubnet2
      RouteTableId: !Ref PrivateRouteTable1

Outputs:
  VpcId:
    Description: "VPC ID"
    Value: !Ref VPC
    Export:
      Name: !Sub "${EnvironmentName}-VpcId"

  PublicSubnets:
    Description: "Public subnet IDs"
    Value: !Join [",", [!Ref PublicSubnet1, !Ref PublicSubnet2]]
    Export:
      Name: !Sub "${EnvironmentName}-PublicSubnets"

  PrivateSubnets:
    Description: "Private subnet IDs"
    Value: !Join [",", [!Ref PrivateSubnet1, !Ref PrivateSubnet2]]
    Export:
      Name: !Sub "${EnvironmentName}-PrivateSubnets"

  VpcCidrBlock:
    Description: "VPC CIDR block"
    Value: !GetAtt VPC.CidrBlock
    Export:
      Name: !Sub "${EnvironmentName}-VpcCidr"
''',

    "ecs-fargate": '''AWSTemplateFormatVersion: "2010-09-09"
Description: "ECS Fargate service with ALB, auto-scaling, and logging"

Parameters:
  EnvironmentName:
    Type: String
    Description: "Environment name prefix"
    AllowedPattern: "^[a-z][a-z0-9-]{2,20}$"

  VpcId:
    Type: AWS::EC2::VPC::Id
    Description: "VPC ID for deployment"

  PrivateSubnetIds:
    Type: List<AWS::EC2::Subnet::Id>
    Description: "Private subnets for ECS tasks"

  PublicSubnetIds:
    Type: List<AWS::EC2::Subnet::Id>
    Description: "Public subnets for ALB"

  ContainerImage:
    Type: String
    Default: "nginx:latest"
    Description: "Docker image for the container"

  ContainerPort:
    Type: Number
    Default: 80
    Description: "Container port to expose"

  DesiredCount:
    Type: Number
    Default: 2
    MinValue: 1
    MaxValue: 10
    Description: "Desired number of tasks"

  Cpu:
    Type: String
    Default: "256"
    AllowedValues: ["256", "512", "1024", "2048", "4096"]
    Description: "CPU units for task"

  Memory:
    Type: String
    Default: "512"
    AllowedValues: ["512", "1024", "2048", "4096", "8192"]
    Description: "Memory (MB) for task"

Conditions:
  IsProd: !Equals [!Ref EnvironmentName, "prod"]

Resources:
  # ECS Cluster
  ECSCluster:
    Type: AWS::ECS::Cluster
    Properties:
      ClusterName: !Sub "${EnvironmentName}-cluster"
      ClusterSettings:
        - Name: containerInsights
          Value: enabled
      Tags:
        - Key: Environment
          Value: !Ref EnvironmentName

  # CloudWatch Log Group
  LogGroup:
    Type: AWS::Logs::LogGroup
    Properties:
      LogGroupName: !Sub "/ecs/${EnvironmentName}-app"
      RetentionInDays: !If [IsProd, 90, 14]

  # Task Execution Role
  TaskExecutionRole:
    Type: AWS::IAM::Role
    Properties:
      RoleName: !Sub "${EnvironmentName}-task-execution-role"
      AssumeRolePolicyDocument:
        Version: "2012-10-17"
        Statement:
          - Effect: Allow
            Principal:
              Service: ecs-tasks.amazonaws.com
            Action: sts:AssumeRole
      ManagedPolicyArns:
        - arn:aws:iam::aws:policy/service-role/AmazonECSTaskExecutionRolePolicy

  # Task Role
  TaskRole:
    Type: AWS::IAM::Role
    Properties:
      RoleName: !Sub "${EnvironmentName}-task-role"
      AssumeRolePolicyDocument:
        Version: "2012-10-17"
        Statement:
          - Effect: Allow
            Principal:
              Service: ecs-tasks.amazonaws.com
            Action: sts:AssumeRole

  # Task Definition
  TaskDefinition:
    Type: AWS::ECS::TaskDefinition
    Properties:
      Family: !Sub "${EnvironmentName}-app"
      Cpu: !Ref Cpu
      Memory: !Ref Memory
      NetworkMode: awsvpc
      RequiresCompatibilities:
        - FARGATE
      ExecutionRoleArn: !GetAtt TaskExecutionRole.Arn
      TaskRoleArn: !GetAtt TaskRole.Arn
      ContainerDefinitions:
        - Name: app
          Image: !Ref ContainerImage
          Essential: true
          PortMappings:
            - ContainerPort: !Ref ContainerPort
              Protocol: tcp
          LogConfiguration:
            LogDriver: awslogs
            Options:
              awslogs-group: !Ref LogGroup
              awslogs-region: !Ref AWS::Region
              awslogs-stream-prefix: app
          Environment:
            - Name: ENVIRONMENT
              Value: !Ref EnvironmentName
            - Name: LOG_LEVEL
              Value: !If [IsProd, "INFO", "DEBUG"]

  # Security Groups
  ALBSecurityGroup:
    Type: AWS::EC2::SecurityGroup
    Properties:
      GroupDescription: "ALB security group"
      GroupName: !Sub "${EnvironmentName}-alb-sg"
      VpcId: !Ref VpcId
      SecurityGroupIngress:
        - IpProtocol: tcp
          FromPort: 80
          ToPort: 80
          CidrIp: "0.0.0.0/0"
        - IpProtocol: tcp
          FromPort: 443
          ToPort: 443
          CidrIp: "0.0.0.0/0"
      Tags:
        - Key: Name
          Value: !Sub "${EnvironmentName}-alb-sg"

  AppSecurityGroup:
    Type: AWS::EC2::SecurityGroup
    Properties:
      GroupDescription: "ECS tasks security group"
      GroupName: !Sub "${EnvironmentName}-app-sg"
      VpcId: !Ref VpcId
      SecurityGroupIngress:
        - IpProtocol: tcp
          FromPort: !Ref ContainerPort
          ToPort: !Ref ContainerPort
          SourceSecurityGroupId: !Ref ALBSecurityGroup
      Tags:
        - Key: Name
          Value: !Sub "${EnvironmentName}-app-sg"

  # Application Load Balancer
  ALB:
    Type: AWS::ElasticLoadBalancingV2::LoadBalancer
    Properties:
      Name: !Sub "${EnvironmentName}-alb"
      Type: application
      Scheme: internet-facing
      Subnets: !Ref PublicSubnetIds
      SecurityGroups:
        - !Ref ALBSecurityGroup
      Tags:
        - Key: Environment
          Value: !Ref EnvironmentName

  ALBTargetGroup:
    Type: AWS::ElasticLoadBalancingV2::TargetGroup
    Properties:
      Name: !Sub "${EnvironmentName}-tg"
      Port: !Ref ContainerPort
      Protocol: HTTP
      VpcId: !Ref VpcId
      TargetType: ip
      HealthCheckPath: /
      HealthCheckProtocol: HTTP
      HealthCheckIntervalSeconds: 30
      HealthCheckTimeoutSeconds: 5
      HealthyThresholdCount: 2
      UnhealthyThresholdCount: 3
      Matcher:
        HttpCode: "200-299"

  ALBListener:
    Type: AWS::ElasticLoadBalancingV2::Listener
    Properties:
      LoadBalancerArn: !Ref ALB
      Port: 80
      Protocol: HTTP
      DefaultActions:
        - Type: forward
          TargetGroupArn: !Ref ALBTargetGroup

  # ECS Service
  ECSService:
    Type: AWS::ECS::Service
    DependsOn: ALBListener
    Properties:
      ServiceName: !Sub "${EnvironmentName}-service"
      Cluster: !Ref ECSCluster
      TaskDefinition: !Ref TaskDefinition
      DesiredCount: !Ref DesiredCount
      LaunchType: FARGATE
      NetworkConfiguration:
        AwsvpcConfiguration:
          AssignPublicIp: DISABLED
          Subnets: !Ref PrivateSubnetIds
          SecurityGroups:
            - !Ref AppSecurityGroup
      LoadBalancers:
        - ContainerName: app
          ContainerPort: !Ref ContainerPort
          TargetGroupArn: !Ref ALBTargetGroup
      DeploymentConfiguration:
        MinimumHealthyPercent: 50
        MaximumPercent: 200

  # Auto Scaling
  AutoScalingTarget:
    Type: AWS::ApplicationAutoScaling::ScalableTarget
    Properties:
      MaxCapacity: 10
      MinCapacity: !Ref DesiredCount
      ResourceId: !Sub "service/${ECSCluster}/${ECSService.Name}"
      RoleARN: !Sub "arn:aws:iam::${AWS::AccountId}:role/aws-service-role/ecs.application-autoscaling.amazonaws.com/AWSServiceRoleForApplicationAutoScaling_ECSService"
      ScalableDimension: ecs:service:DesiredCount
      ServiceNamespace: ecs

  AutoScalingPolicy:
    Type: AWS::ApplicationAutoScaling::ScalingPolicy
    Properties:
      PolicyName: !Sub "${EnvironmentName}-cpu-scaling"
      PolicyType: TargetTrackingScaling
      ScalingTargetId: !Ref AutoScalingTarget
      TargetTrackingScalingPolicyConfiguration:
        PredefinedMetricSpecification:
          PredefinedMetricType: ECSServiceAverageCPUUtilization
        TargetValue: 70.0
        ScaleInCooldown: 300
        ScaleOutCooldown: 60

Outputs:
  ClusterName:
    Description: "ECS Cluster Name"
    Value: !Ref ECSCluster
    Export:
      Name: !Sub "${EnvironmentName}-ECSCluster"

  ServiceName:
    Description: "ECS Service Name"
    Value: !GetAtt ECSService.Name
    Export:
      Name: !Sub "${EnvironmentName}-ECSService"

  LoadBalancerDNS:
    Description: "ALB DNS Name"
    Value: !GetAtt ALB.DNSName
    Export:
      Name: !Sub "${EnvironmentName}-ALBDNS"

  LoadBalancerURL:
    Description: "Application URL"
    Value: !Sub "http://${ALB.DNSName}"
''',

    "s3-secure": '''AWSTemplateFormatVersion: "2010-09-09"
Description: "Secure S3 bucket with encryption, versioning, and access logging"

Parameters:
  BucketNameSuffix:
    Type: String
    Description: "Suffix for bucket name (will be prefixed with account ID)"
    AllowedPattern: "^[a-z0-9-]{3,40}$"

  EnableVersioning:
    Type: String
    Default: "true"
    AllowedValues: ["true", "false"]
    Description: "Enable versioning on the bucket"

  RetentionDays:
    Type: Number
    Default: 90
    MinValue: 1
    MaxValue: 365
    Description: "Days to retain non-current versions"

Conditions:
  VersioningEnabled: !Equals [!Ref EnableVersioning, "true"]

Resources:
  # Access Logging Bucket
  LoggingBucket:
    Type: AWS::S3::Bucket
    DeletionPolicy: Retain
    UpdateReplacePolicy: Retain
    Properties:
      BucketName: !Sub "${AWS::AccountId}-${BucketNameSuffix}-logs"
      BucketEncryption:
        ServerSideEncryptionConfiguration:
          - ServerSideEncryptionByDefault:
              SSEAlgorithm: AES256
      PublicAccessBlockConfiguration:
        BlockPublicAcls: true
        BlockPublicPolicy: true
        IgnorePublicAcls: true
        RestrictPublicBuckets: true
      LifecycleConfiguration:
        Rules:
          - Id: DeleteOldLogs
            Status: Enabled
            ExpirationInDays: 90
      Tags:
        - Key: Purpose
          Value: AccessLogging

  LoggingBucketPolicy:
    Type: AWS::S3::BucketPolicy
    Properties:
      Bucket: !Ref LoggingBucket
      PolicyDocument:
        Version: "2012-10-17"
        Statement:
          - Sid: S3ServerAccessLogsPolicy
            Effect: Allow
            Principal:
              Service: logging.s3.amazonaws.com
            Action: s3:PutObject
            Resource: !Sub "${LoggingBucket.Arn}/*"
            Condition:
              StringEquals:
                aws:SourceAccount: !Ref AWS::AccountId

  # Main Secure Bucket
  SecureBucket:
    Type: AWS::S3::Bucket
    DeletionPolicy: Retain
    UpdateReplacePolicy: Retain
    Properties:
      BucketName: !Sub "${AWS::AccountId}-${BucketNameSuffix}"
      BucketEncryption:
        ServerSideEncryptionConfiguration:
          - ServerSideEncryptionByDefault:
              SSEAlgorithm: aws:kms
              KMSMasterKeyID: alias/aws/s3
            BucketKeyEnabled: true
      VersioningConfiguration:
        Status: !If [VersioningEnabled, Enabled, Suspended]
      PublicAccessBlockConfiguration:
        BlockPublicAcls: true
        BlockPublicPolicy: true
        IgnorePublicAcls: true
        RestrictPublicBuckets: true
      LoggingConfiguration:
        DestinationBucketName: !Ref LoggingBucket
        LogFilePrefix: !Sub "${BucketNameSuffix}/"
      LifecycleConfiguration:
        Rules:
          - Id: TransitionToIA
            Status: Enabled
            Transitions:
              - StorageClass: STANDARD_IA
                TransitionInDays: 90
          - Id: DeleteNonCurrentVersions
            Status: !If [VersioningEnabled, Enabled, Disabled]
            NoncurrentVersionExpiration:
              NoncurrentDays: !Ref RetentionDays
      Tags:
        - Key: Encryption
          Value: KMS
        - Key: Versioning
          Value: !Ref EnableVersioning

  SecureBucketPolicy:
    Type: AWS::S3::BucketPolicy
    Properties:
      Bucket: !Ref SecureBucket
      PolicyDocument:
        Version: "2012-10-17"
        Statement:
          - Sid: DenyInsecureTransport
            Effect: Deny
            Principal: "*"
            Action: "s3:*"
            Resource:
              - !GetAtt SecureBucket.Arn
              - !Sub "${SecureBucket.Arn}/*"
            Condition:
              Bool:
                aws:SecureTransport: "false"
          - Sid: DenyIncorrectEncryptionHeader
            Effect: Deny
            Principal: "*"
            Action: s3:PutObject
            Resource: !Sub "${SecureBucket.Arn}/*"
            Condition:
              StringNotEquals:
                s3:x-amz-server-side-encryption: aws:kms

Outputs:
  BucketName:
    Description: "Secure bucket name"
    Value: !Ref SecureBucket
    Export:
      Name: !Sub "${AWS::StackName}-BucketName"

  BucketArn:
    Description: "Secure bucket ARN"
    Value: !GetAtt SecureBucket.Arn
    Export:
      Name: !Sub "${AWS::StackName}-BucketArn"

  LoggingBucketName:
    Description: "Logging bucket name"
    Value: !Ref LoggingBucket
''',

    "lambda": '''AWSTemplateFormatVersion: "2010-09-09"
Transform: AWS::Serverless-2016-10-31
Description: "Lambda function with API Gateway, DynamoDB, and proper IAM"

Parameters:
  EnvironmentName:
    Type: String
    Default: dev
    AllowedValues: [dev, staging, prod]
    Description: "Environment name"

  FunctionMemory:
    Type: Number
    Default: 256
    AllowedValues: [128, 256, 512, 1024]
    Description: "Lambda memory in MB"

  FunctionTimeout:
    Type: Number
    Default: 30
    MinValue: 1
    MaxValue: 900
    Description: "Lambda timeout in seconds"

Globals:
  Function:
    Runtime: python3.11
    Timeout: !Ref FunctionTimeout
    MemorySize: !Ref FunctionMemory
    Environment:
      Variables:
        ENVIRONMENT: !Ref EnvironmentName
        TABLE_NAME: !Ref DynamoDBTable
    Tracing: Active

Resources:
  # DynamoDB Table
  DynamoDBTable:
    Type: AWS::DynamoDB::Table
    DeletionPolicy: Retain
    Properties:
      TableName: !Sub "${EnvironmentName}-items"
      BillingMode: PAY_PER_REQUEST
      AttributeDefinitions:
        - AttributeName: pk
          AttributeType: S
        - AttributeName: sk
          AttributeType: S
      KeySchema:
        - AttributeName: pk
          KeyType: HASH
        - AttributeName: sk
          KeyType: RANGE
      PointInTimeRecoverySpecification:
        PointInTimeRecoveryEnabled: true
      SSESpecification:
        SSEEnabled: true
      Tags:
        - Key: Environment
          Value: !Ref EnvironmentName

  # Lambda Function
  AppFunction:
    Type: AWS::Serverless::Function
    Properties:
      FunctionName: !Sub "${EnvironmentName}-app-handler"
      Handler: index.handler
      CodeUri: ./src
      Description: "Main application handler"
      Policies:
        - DynamoDBCrudPolicy:
            TableName: !Ref DynamoDBTable
        - CloudWatchLogsFullAccess
      Events:
        ApiGet:
          Type: Api
          Properties:
            RestApiId: !Ref ApiGateway
            Path: /items/{id}
            Method: GET
        ApiPost:
          Type: Api
          Properties:
            RestApiId: !Ref ApiGateway
            Path: /items
            Method: POST
        ApiList:
          Type: Api
          Properties:
            RestApiId: !Ref ApiGateway
            Path: /items
            Method: GET

  # API Gateway
  ApiGateway:
    Type: AWS::Serverless::Api
    Properties:
      Name: !Sub "${EnvironmentName}-api"
      StageName: !Ref EnvironmentName
      TracingEnabled: true
      AccessLogSetting:
        DestinationArn: !GetAtt ApiLogGroup.Arn
        Format: '{"requestId":"$context.requestId","ip":"$context.identity.sourceIp","requestTime":"$context.requestTime","httpMethod":"$context.httpMethod","path":"$context.path","status":"$context.status","responseLength":"$context.responseLength"}'
      MethodSettings:
        - ResourcePath: "/*"
          HttpMethod: "*"
          LoggingLevel: INFO
          DataTraceEnabled: true
          MetricsEnabled: true

  # CloudWatch Log Groups
  FunctionLogGroup:
    Type: AWS::Logs::LogGroup
    Properties:
      LogGroupName: !Sub "/aws/lambda/${EnvironmentName}-app-handler"
      RetentionInDays: 30

  ApiLogGroup:
    Type: AWS::Logs::LogGroup
    Properties:
      LogGroupName: !Sub "/aws/apigateway/${EnvironmentName}-api"
      RetentionInDays: 30

  # CloudWatch Alarms
  FunctionErrorAlarm:
    Type: AWS::CloudWatch::Alarm
    Properties:
      AlarmName: !Sub "${EnvironmentName}-function-errors"
      AlarmDescription: "Lambda function error rate"
      MetricName: Errors
      Namespace: AWS/Lambda
      Statistic: Sum
      Period: 300
      EvaluationPeriods: 1
      Threshold: 5
      ComparisonOperator: GreaterThanThreshold
      Dimensions:
        - Name: FunctionName
          Value: !Ref AppFunction

Outputs:
  ApiEndpoint:
    Description: "API Gateway endpoint URL"
    Value: !Sub "https://${ApiGateway}.execute-api.${AWS::Region}.amazonaws.com/${EnvironmentName}"
    Export:
      Name: !Sub "${EnvironmentName}-ApiEndpoint"

  FunctionArn:
    Description: "Lambda function ARN"
    Value: !GetAtt AppFunction.Arn
    Export:
      Name: !Sub "${EnvironmentName}-FunctionArn"

  TableName:
    Description: "DynamoDB table name"
    Value: !Ref DynamoDBTable
    Export:
      Name: !Sub "${EnvironmentName}-TableName"
''',

    "rds-aurora": '''AWSTemplateFormatVersion: "2010-09-09"
Description: "Aurora PostgreSQL cluster with Multi-AZ, encryption, and monitoring"

Parameters:
  EnvironmentName:
    Type: String
    Description: "Environment name"
    AllowedPattern: "^[a-z][a-z0-9-]{2,20}$"

  VpcId:
    Type: AWS::EC2::VPC::Id
    Description: "VPC for database"

  PrivateSubnetIds:
    Type: List<AWS::EC2::Subnet::Id>
    Description: "Private subnets for database (min 2 AZs)"

  DatabaseName:
    Type: String
    Default: appdb
    Description: "Initial database name"

  MasterUsername:
    Type: String
    Default: dbadmin
    Description: "Master username"
    NoEcho: true

  InstanceClass:
    Type: String
    Default: db.r6g.large
    AllowedValues:
      - db.r6g.large
      - db.r6g.xlarge
      - db.r6g.2xlarge
    Description: "Instance class for Aurora instances"

Conditions:
  IsProd: !Equals [!Ref EnvironmentName, prod]

Resources:
  # Secrets Manager for credentials
  DBSecret:
    Type: AWS::SecretsManager::Secret
    Properties:
      Name: !Sub "${EnvironmentName}/aurora/credentials"
      Description: "Aurora database credentials"
      GenerateSecretString:
        SecretStringTemplate: !Sub '{"username": "${MasterUsername}"}'
        GenerateStringKey: password
        PasswordLength: 32
        ExcludeCharacters: '"@/\\'

  # DB Subnet Group
  DBSubnetGroup:
    Type: AWS::RDS::DBSubnetGroup
    Properties:
      DBSubnetGroupDescription: !Sub "Subnets for ${EnvironmentName} Aurora cluster"
      DBSubnetGroupName: !Sub "${EnvironmentName}-aurora-subnets"
      SubnetIds: !Ref PrivateSubnetIds
      Tags:
        - Key: Environment
          Value: !Ref EnvironmentName

  # Security Group
  DBSecurityGroup:
    Type: AWS::EC2::SecurityGroup
    Properties:
      GroupDescription: "Aurora cluster security group"
      GroupName: !Sub "${EnvironmentName}-aurora-sg"
      VpcId: !Ref VpcId
      SecurityGroupIngress:
        - IpProtocol: tcp
          FromPort: 5432
          ToPort: 5432
          CidrIp: "10.0.0.0/8"
          Description: "PostgreSQL from VPC"
      Tags:
        - Key: Name
          Value: !Sub "${EnvironmentName}-aurora-sg"

  # Parameter Group
  DBParameterGroup:
    Type: AWS::RDS::DBClusterParameterGroup
    Properties:
      Description: !Sub "Parameters for ${EnvironmentName} Aurora PostgreSQL"
      Family: aurora-postgresql15
      Parameters:
        log_statement: all
        log_min_duration_statement: 1000
        shared_preload_libraries: pg_stat_statements

  # Aurora Cluster
  AuroraCluster:
    Type: AWS::RDS::DBCluster
    DeletionPolicy: Snapshot
    UpdateReplacePolicy: Snapshot
    Properties:
      DBClusterIdentifier: !Sub "${EnvironmentName}-aurora-cluster"
      Engine: aurora-postgresql
      EngineVersion: "15.4"
      DatabaseName: !Ref DatabaseName
      MasterUsername: !Sub "{{resolve:secretsmanager:${DBSecret}:SecretString:username}}"
      MasterUserPassword: !Sub "{{resolve:secretsmanager:${DBSecret}:SecretString:password}}"
      DBSubnetGroupName: !Ref DBSubnetGroup
      VpcSecurityGroupIds:
        - !Ref DBSecurityGroup
      DBClusterParameterGroupName: !Ref DBParameterGroup
      StorageEncrypted: true
      BackupRetentionPeriod: !If [IsProd, 35, 7]
      DeletionProtection: !If [IsProd, true, false]
      EnableCloudwatchLogsExports:
        - postgresql
      Tags:
        - Key: Environment
          Value: !Ref EnvironmentName

  # Primary Instance
  AuroraInstance1:
    Type: AWS::RDS::DBInstance
    Properties:
      DBInstanceIdentifier: !Sub "${EnvironmentName}-aurora-instance-1"
      DBClusterIdentifier: !Ref AuroraCluster
      DBInstanceClass: !Ref InstanceClass
      Engine: aurora-postgresql
      PubliclyAccessible: false
      EnablePerformanceInsights: true
      PerformanceInsightsRetentionPeriod: !If [IsProd, 731, 7]
      MonitoringInterval: 60
      MonitoringRoleArn: !GetAtt MonitoringRole.Arn
      Tags:
        - Key: Environment
          Value: !Ref EnvironmentName

  # Read Replica (Prod only)
  AuroraInstance2:
    Type: AWS::RDS::DBInstance
    Condition: IsProd
    Properties:
      DBInstanceIdentifier: !Sub "${EnvironmentName}-aurora-instance-2"
      DBClusterIdentifier: !Ref AuroraCluster
      DBInstanceClass: !Ref InstanceClass
      Engine: aurora-postgresql
      PubliclyAccessible: false
      EnablePerformanceInsights: true
      PerformanceInsightsRetentionPeriod: 731
      MonitoringInterval: 60
      MonitoringRoleArn: !GetAtt MonitoringRole.Arn

  # Monitoring Role
  MonitoringRole:
    Type: AWS::IAM::Role
    Properties:
      RoleName: !Sub "${EnvironmentName}-rds-monitoring-role"
      AssumeRolePolicyDocument:
        Version: "2012-10-17"
        Statement:
          - Effect: Allow
            Principal:
              Service: monitoring.rds.amazonaws.com
            Action: sts:AssumeRole
      ManagedPolicyArns:
        - arn:aws:iam::aws:policy/service-role/AmazonRDSEnhancedMonitoringRole

  # Secret Attachment
  SecretAttachment:
    Type: AWS::SecretsManager::SecretTargetAttachment
    Properties:
      SecretId: !Ref DBSecret
      TargetId: !Ref AuroraCluster
      TargetType: AWS::RDS::DBCluster

Outputs:
  ClusterEndpoint:
    Description: "Aurora cluster endpoint"
    Value: !GetAtt AuroraCluster.Endpoint.Address
    Export:
      Name: !Sub "${EnvironmentName}-AuroraEndpoint"

  ReaderEndpoint:
    Description: "Aurora reader endpoint"
    Value: !GetAtt AuroraCluster.ReadEndpoint.Address
    Export:
      Name: !Sub "${EnvironmentName}-AuroraReaderEndpoint"

  ClusterPort:
    Description: "Aurora cluster port"
    Value: !GetAtt AuroraCluster.Endpoint.Port
    Export:
      Name: !Sub "${EnvironmentName}-AuroraPort"

  SecretArn:
    Description: "Secrets Manager ARN for credentials"
    Value: !Ref DBSecret
    Export:
      Name: !Sub "${EnvironmentName}-DBSecretArn"
''',

    "eks": '''AWSTemplateFormatVersion: "2010-09-09"
Description: "EKS Cluster with managed node groups, logging, and OIDC provider"

Parameters:
  EnvironmentName:
    Type: String
    Description: "Environment name"
    AllowedPattern: "^[a-z][a-z0-9-]{2,20}$"

  VpcId:
    Type: AWS::EC2::VPC::Id
    Description: "VPC for EKS cluster"

  PrivateSubnetIds:
    Type: List<AWS::EC2::Subnet::Id>
    Description: "Private subnets for EKS nodes"

  KubernetesVersion:
    Type: String
    Default: "1.28"
    AllowedValues: ["1.27", "1.28", "1.29"]
    Description: "Kubernetes version"

  NodeInstanceType:
    Type: String
    Default: "t3.medium"
    AllowedValues: ["t3.medium", "t3.large", "m5.large", "m5.xlarge"]
    Description: "EC2 instance type for worker nodes"

  NodeDesiredCapacity:
    Type: Number
    Default: 2
    MinValue: 1
    MaxValue: 10
    Description: "Desired number of worker nodes"

  NodeMinSize:
    Type: Number
    Default: 1
    MinValue: 1
    Description: "Minimum number of worker nodes"

  NodeMaxSize:
    Type: Number
    Default: 5
    MinValue: 1
    MaxValue: 20
    Description: "Maximum number of worker nodes"

Resources:
  # EKS Cluster Role
  EKSClusterRole:
    Type: AWS::IAM::Role
    Properties:
      RoleName: !Sub "${EnvironmentName}-eks-cluster-role"
      AssumeRolePolicyDocument:
        Version: "2012-10-17"
        Statement:
          - Effect: Allow
            Principal:
              Service: eks.amazonaws.com
            Action: sts:AssumeRole
      ManagedPolicyArns:
        - arn:aws:iam::aws:policy/AmazonEKSClusterPolicy
        - arn:aws:iam::aws:policy/AmazonEKSVPCResourceController

  # EKS Node Role
  EKSNodeRole:
    Type: AWS::IAM::Role
    Properties:
      RoleName: !Sub "${EnvironmentName}-eks-node-role"
      AssumeRolePolicyDocument:
        Version: "2012-10-17"
        Statement:
          - Effect: Allow
            Principal:
              Service: ec2.amazonaws.com
            Action: sts:AssumeRole
      ManagedPolicyArns:
        - arn:aws:iam::aws:policy/AmazonEKSWorkerNodePolicy
        - arn:aws:iam::aws:policy/AmazonEKS_CNI_Policy
        - arn:aws:iam::aws:policy/AmazonEC2ContainerRegistryReadOnly

  # Cluster Security Group
  ClusterSecurityGroup:
    Type: AWS::EC2::SecurityGroup
    Properties:
      GroupDescription: "EKS cluster security group"
      GroupName: !Sub "${EnvironmentName}-eks-cluster-sg"
      VpcId: !Ref VpcId
      Tags:
        - Key: Name
          Value: !Sub "${EnvironmentName}-eks-cluster-sg"

  # EKS Cluster
  EKSCluster:
    Type: AWS::EKS::Cluster
    Properties:
      Name: !Sub "${EnvironmentName}-cluster"
      Version: !Ref KubernetesVersion
      RoleArn: !GetAtt EKSClusterRole.Arn
      ResourcesVpcConfig:
        SubnetIds: !Ref PrivateSubnetIds
        SecurityGroupIds:
          - !Ref ClusterSecurityGroup
        EndpointPublicAccess: true
        EndpointPrivateAccess: true
      Logging:
        ClusterLogging:
          EnabledTypes:
            - Type: api
            - Type: audit
            - Type: authenticator
            - Type: controllerManager
            - Type: scheduler
      Tags:
        - Key: Environment
          Value: !Ref EnvironmentName

  # Managed Node Group
  EKSNodeGroup:
    Type: AWS::EKS::Nodegroup
    DependsOn: EKSCluster
    Properties:
      NodegroupName: !Sub "${EnvironmentName}-node-group"
      ClusterName: !Ref EKSCluster
      NodeRole: !GetAtt EKSNodeRole.Arn
      Subnets: !Ref PrivateSubnetIds
      InstanceTypes:
        - !Ref NodeInstanceType
      ScalingConfig:
        DesiredSize: !Ref NodeDesiredCapacity
        MinSize: !Ref NodeMinSize
        MaxSize: !Ref NodeMaxSize
      Labels:
        environment: !Ref EnvironmentName
      Tags:
        Environment: !Ref EnvironmentName

  # OIDC Provider for IAM Roles for Service Accounts (IRSA)
  OIDCProvider:
    Type: AWS::IAM::OIDCProvider
    Properties:
      Url: !GetAtt EKSCluster.OpenIdConnectIssuerUrl
      ClientIdList:
        - sts.amazonaws.com
      ThumbprintList:
        - "9e99a48a9960b14926bb7f3b02e22da2b0ab7280"

Outputs:
  ClusterName:
    Description: "EKS Cluster Name"
    Value: !Ref EKSCluster
    Export:
      Name: !Sub "${EnvironmentName}-EKSClusterName"

  ClusterEndpoint:
    Description: "EKS Cluster Endpoint"
    Value: !GetAtt EKSCluster.Endpoint
    Export:
      Name: !Sub "${EnvironmentName}-EKSEndpoint"

  ClusterSecurityGroupId:
    Description: "Cluster Security Group ID"
    Value: !Ref ClusterSecurityGroup
    Export:
      Name: !Sub "${EnvironmentName}-EKSSecurityGroup"

  OIDCProviderArn:
    Description: "OIDC Provider ARN for IRSA"
    Value: !GetAtt OIDCProvider.Arn
    Export:
      Name: !Sub "${EnvironmentName}-OIDCProviderArn"

  KubeconfigCommand:
    Description: "Command to update kubeconfig"
    Value: !Sub "aws eks update-kubeconfig --name ${EKSCluster} --region ${AWS::Region}"
''',

    "stepfunctions": '''AWSTemplateFormatVersion: "2010-09-09"
Description: "Step Functions state machine with Lambda integration and error handling"

Parameters:
  EnvironmentName:
    Type: String
    Default: dev
    AllowedValues: [dev, staging, prod]
    Description: "Environment name"

  StateMachineName:
    Type: String
    Default: "order-processing"
    Description: "Name for the state machine"

Resources:
  # Lambda Execution Role
  LambdaExecutionRole:
    Type: AWS::IAM::Role
    Properties:
      RoleName: !Sub "${EnvironmentName}-sfn-lambda-role"
      AssumeRolePolicyDocument:
        Version: "2012-10-17"
        Statement:
          - Effect: Allow
            Principal:
              Service: lambda.amazonaws.com
            Action: sts:AssumeRole
      ManagedPolicyArns:
        - arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole

  # Validate Order Lambda
  ValidateOrderFunction:
    Type: AWS::Lambda::Function
    Properties:
      FunctionName: !Sub "${EnvironmentName}-validate-order"
      Runtime: python3.11
      Handler: index.handler
      Role: !GetAtt LambdaExecutionRole.Arn
      Timeout: 30
      Code:
        ZipFile: |
          import json
          def handler(event, context):
              order = event.get('order', {})
              if not order.get('items') or not order.get('customer_id'):
                  raise ValueError('Invalid order: missing items or customer_id')
              return {'status': 'validated', 'order': order}

  # Process Payment Lambda
  ProcessPaymentFunction:
    Type: AWS::Lambda::Function
    Properties:
      FunctionName: !Sub "${EnvironmentName}-process-payment"
      Runtime: python3.11
      Handler: index.handler
      Role: !GetAtt LambdaExecutionRole.Arn
      Timeout: 30
      Code:
        ZipFile: |
          import json
          import random
          def handler(event, context):
              # Simulate payment processing
              if random.random() < 0.1:  # 10% failure rate
                  raise Exception('Payment processing failed')
              return {'status': 'paid', 'transaction_id': f"txn_{random.randint(1000, 9999)}"}

  # Ship Order Lambda
  ShipOrderFunction:
    Type: AWS::Lambda::Function
    Properties:
      FunctionName: !Sub "${EnvironmentName}-ship-order"
      Runtime: python3.11
      Handler: index.handler
      Role: !GetAtt LambdaExecutionRole.Arn
      Timeout: 30
      Code:
        ZipFile: |
          import json
          import random
          def handler(event, context):
              return {'status': 'shipped', 'tracking_number': f"TRACK{random.randint(100000, 999999)}"}

  # Notify Customer Lambda
  NotifyCustomerFunction:
    Type: AWS::Lambda::Function
    Properties:
      FunctionName: !Sub "${EnvironmentName}-notify-customer"
      Runtime: python3.11
      Handler: index.handler
      Role: !GetAtt LambdaExecutionRole.Arn
      Timeout: 30
      Code:
        ZipFile: |
          import json
          def handler(event, context):
              return {'status': 'notified', 'message': 'Customer notification sent'}

  # Step Functions Execution Role
  StepFunctionsExecutionRole:
    Type: AWS::IAM::Role
    Properties:
      RoleName: !Sub "${EnvironmentName}-sfn-execution-role"
      AssumeRolePolicyDocument:
        Version: "2012-10-17"
        Statement:
          - Effect: Allow
            Principal:
              Service: states.amazonaws.com
            Action: sts:AssumeRole
      Policies:
        - PolicyName: InvokeLambda
          PolicyDocument:
            Version: "2012-10-17"
            Statement:
              - Effect: Allow
                Action:
                  - lambda:InvokeFunction
                Resource:
                  - !GetAtt ValidateOrderFunction.Arn
                  - !GetAtt ProcessPaymentFunction.Arn
                  - !GetAtt ShipOrderFunction.Arn
                  - !GetAtt NotifyCustomerFunction.Arn
        - PolicyName: CloudWatchLogs
          PolicyDocument:
            Version: "2012-10-17"
            Statement:
              - Effect: Allow
                Action:
                  - logs:CreateLogDelivery
                  - logs:GetLogDelivery
                  - logs:UpdateLogDelivery
                  - logs:DeleteLogDelivery
                  - logs:ListLogDeliveries
                  - logs:PutResourcePolicy
                  - logs:DescribeResourcePolicies
                  - logs:DescribeLogGroups
                Resource: "*"

  # CloudWatch Log Group for State Machine
  StateMachineLogGroup:
    Type: AWS::Logs::LogGroup
    Properties:
      LogGroupName: !Sub "/aws/states/${EnvironmentName}-${StateMachineName}"
      RetentionInDays: 30

  # State Machine
  OrderProcessingStateMachine:
    Type: AWS::StepFunctions::StateMachine
    Properties:
      StateMachineName: !Sub "${EnvironmentName}-${StateMachineName}"
      RoleArn: !GetAtt StepFunctionsExecutionRole.Arn
      StateMachineType: STANDARD
      LoggingConfiguration:
        Level: ALL
        IncludeExecutionData: true
        Destinations:
          - CloudWatchLogsLogGroup:
              LogGroupArn: !GetAtt StateMachineLogGroup.Arn
      DefinitionString: !Sub |
        {
          "Comment": "Order Processing Workflow with Error Handling",
          "StartAt": "ValidateOrder",
          "States": {
            "ValidateOrder": {
              "Type": "Task",
              "Resource": "${ValidateOrderFunction.Arn}",
              "Next": "ProcessPayment",
              "Catch": [
                {
                  "ErrorEquals": ["ValueError"],
                  "Next": "OrderValidationFailed"
                }
              ]
            },
            "ProcessPayment": {
              "Type": "Task",
              "Resource": "${ProcessPaymentFunction.Arn}",
              "Next": "ShipOrder",
              "Retry": [
                {
                  "ErrorEquals": ["States.ALL"],
                  "IntervalSeconds": 2,
                  "MaxAttempts": 3,
                  "BackoffRate": 2
                }
              ],
              "Catch": [
                {
                  "ErrorEquals": ["States.ALL"],
                  "Next": "PaymentFailed"
                }
              ]
            },
            "ShipOrder": {
              "Type": "Task",
              "Resource": "${ShipOrderFunction.Arn}",
              "Next": "NotifyCustomer"
            },
            "NotifyCustomer": {
              "Type": "Task",
              "Resource": "${NotifyCustomerFunction.Arn}",
              "Next": "OrderComplete"
            },
            "OrderComplete": {
              "Type": "Succeed"
            },
            "OrderValidationFailed": {
              "Type": "Fail",
              "Error": "OrderValidationError",
              "Cause": "Order validation failed"
            },
            "PaymentFailed": {
              "Type": "Fail",
              "Error": "PaymentError",
              "Cause": "Payment processing failed after retries"
            }
          }
        }
      Tags:
        - Key: Environment
          Value: !Ref EnvironmentName

Outputs:
  StateMachineArn:
    Description: "State Machine ARN"
    Value: !Ref OrderProcessingStateMachine
    Export:
      Name: !Sub "${EnvironmentName}-StateMachineArn"

  StateMachineName:
    Description: "State Machine Name"
    Value: !GetAtt OrderProcessingStateMachine.Name
    Export:
      Name: !Sub "${EnvironmentName}-StateMachineName"

  ExecutionCommand:
    Description: "Command to start execution"
    Value: !Sub |
      aws stepfunctions start-execution --state-machine-arn ${OrderProcessingStateMachine} --input '{"order": {"customer_id": "123", "items": [{"id": "item1", "qty": 2}]}}'
''',

    "eventbridge": '''AWSTemplateFormatVersion: "2010-09-09"
Description: "EventBridge event bus with rules, targets, and dead-letter queue"

Parameters:
  EnvironmentName:
    Type: String
    Default: dev
    AllowedValues: [dev, staging, prod]
    Description: "Environment name"

  EventBusName:
    Type: String
    Default: "application-events"
    Description: "Custom event bus name"

Resources:
  # Custom Event Bus
  ApplicationEventBus:
    Type: AWS::Events::EventBus
    Properties:
      Name: !Sub "${EnvironmentName}-${EventBusName}"

  # Event Bus Policy (allow cross-account events if needed)
  EventBusPolicy:
    Type: AWS::Events::EventBusPolicy
    Properties:
      EventBusName: !Ref ApplicationEventBus
      StatementId: "AllowSameAccount"
      Statement:
        Effect: Allow
        Principal:
          AWS: !Sub "arn:aws:iam::${AWS::AccountId}:root"
        Action: events:PutEvents
        Resource: !GetAtt ApplicationEventBus.Arn

  # Dead Letter Queue for failed event delivery
  EventDLQ:
    Type: AWS::SQS::Queue
    Properties:
      QueueName: !Sub "${EnvironmentName}-event-dlq"
      MessageRetentionPeriod: 1209600  # 14 days
      KmsMasterKeyId: alias/aws/sqs

  # DLQ Policy
  EventDLQPolicy:
    Type: AWS::SQS::QueuePolicy
    Properties:
      Queues:
        - !Ref EventDLQ
      PolicyDocument:
        Version: "2012-10-17"
        Statement:
          - Effect: Allow
            Principal:
              Service: events.amazonaws.com
            Action: sqs:SendMessage
            Resource: !GetAtt EventDLQ.Arn

  # Lambda Handler Role
  EventHandlerRole:
    Type: AWS::IAM::Role
    Properties:
      RoleName: !Sub "${EnvironmentName}-event-handler-role"
      AssumeRolePolicyDocument:
        Version: "2012-10-17"
        Statement:
          - Effect: Allow
            Principal:
              Service: lambda.amazonaws.com
            Action: sts:AssumeRole
      ManagedPolicyArns:
        - arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole

  # Order Created Handler
  OrderCreatedHandler:
    Type: AWS::Lambda::Function
    Properties:
      FunctionName: !Sub "${EnvironmentName}-order-created-handler"
      Runtime: python3.11
      Handler: index.handler
      Role: !GetAtt EventHandlerRole.Arn
      Timeout: 30
      Code:
        ZipFile: |
          import json
          def handler(event, context):
              print(f"Order created event: {json.dumps(event)}")
              return {'statusCode': 200, 'body': 'Order processed'}

  # User Signup Handler
  UserSignupHandler:
    Type: AWS::Lambda::Function
    Properties:
      FunctionName: !Sub "${EnvironmentName}-user-signup-handler"
      Runtime: python3.11
      Handler: index.handler
      Role: !GetAtt EventHandlerRole.Arn
      Timeout: 30
      Code:
        ZipFile: |
          import json
          def handler(event, context):
              print(f"User signup event: {json.dumps(event)}")
              return {'statusCode': 200, 'body': 'Signup processed'}

  # Lambda Permissions for EventBridge
  OrderCreatedPermission:
    Type: AWS::Lambda::Permission
    Properties:
      FunctionName: !Ref OrderCreatedHandler
      Action: lambda:InvokeFunction
      Principal: events.amazonaws.com
      SourceArn: !GetAtt OrderCreatedRule.Arn

  UserSignupPermission:
    Type: AWS::Lambda::Permission
    Properties:
      FunctionName: !Ref UserSignupHandler
      Action: lambda:InvokeFunction
      Principal: events.amazonaws.com
      SourceArn: !GetAtt UserSignupRule.Arn

  # Event Rule: Order Created
  OrderCreatedRule:
    Type: AWS::Events::Rule
    Properties:
      Name: !Sub "${EnvironmentName}-order-created-rule"
      Description: "Trigger on order.created events"
      EventBusName: !Ref ApplicationEventBus
      EventPattern:
        source:
          - "com.myapp.orders"
        detail-type:
          - "order.created"
      State: ENABLED
      Targets:
        - Id: "OrderCreatedTarget"
          Arn: !GetAtt OrderCreatedHandler.Arn
          DeadLetterConfig:
            Arn: !GetAtt EventDLQ.Arn
          RetryPolicy:
            MaximumEventAgeInSeconds: 3600
            MaximumRetryAttempts: 3

  # Event Rule: User Signup
  UserSignupRule:
    Type: AWS::Events::Rule
    Properties:
      Name: !Sub "${EnvironmentName}-user-signup-rule"
      Description: "Trigger on user.signup events"
      EventBusName: !Ref ApplicationEventBus
      EventPattern:
        source:
          - "com.myapp.users"
        detail-type:
          - "user.signup"
      State: ENABLED
      Targets:
        - Id: "UserSignupTarget"
          Arn: !GetAtt UserSignupHandler.Arn
          DeadLetterConfig:
            Arn: !GetAtt EventDLQ.Arn

  # CloudWatch Log Group for Events
  EventLogGroup:
    Type: AWS::Logs::LogGroup
    Properties:
      LogGroupName: !Sub "/aws/events/${EnvironmentName}-${EventBusName}"
      RetentionInDays: 30

  # Log all events rule (for debugging)
  LogAllEventsRule:
    Type: AWS::Events::Rule
    Properties:
      Name: !Sub "${EnvironmentName}-log-all-events"
      Description: "Log all events for debugging"
      EventBusName: !Ref ApplicationEventBus
      EventPattern:
        source:
          - prefix: "com.myapp"
      State: ENABLED
      Targets:
        - Id: "CloudWatchLogs"
          Arn: !Sub "arn:aws:logs:${AWS::Region}:${AWS::AccountId}:log-group:${EventLogGroup}"

  # CloudWatch Logs Resource Policy
  LogsResourcePolicy:
    Type: AWS::Logs::ResourcePolicy
    Properties:
      PolicyName: !Sub "${EnvironmentName}-eventbridge-logs-policy"
      PolicyDocument: !Sub |
        {
          "Version": "2012-10-17",
          "Statement": [
            {
              "Effect": "Allow",
              "Principal": {"Service": "events.amazonaws.com"},
              "Action": ["logs:CreateLogStream", "logs:PutLogEvents"],
              "Resource": "arn:aws:logs:${AWS::Region}:${AWS::AccountId}:log-group:/aws/events/${EnvironmentName}-${EventBusName}:*"
            }
          ]
        }

  # Archive for event replay
  EventArchive:
    Type: AWS::Events::Archive
    Properties:
      ArchiveName: !Sub "${EnvironmentName}-${EventBusName}-archive"
      Description: "Archive for event replay"
      EventPattern:
        source:
          - prefix: "com.myapp"
      RetentionDays: 30
      SourceArn: !GetAtt ApplicationEventBus.Arn

Outputs:
  EventBusArn:
    Description: "Event Bus ARN"
    Value: !GetAtt ApplicationEventBus.Arn
    Export:
      Name: !Sub "${EnvironmentName}-EventBusArn"

  EventBusName:
    Description: "Event Bus Name"
    Value: !Ref ApplicationEventBus
    Export:
      Name: !Sub "${EnvironmentName}-EventBusName"

  DLQUrl:
    Description: "Dead Letter Queue URL"
    Value: !Ref EventDLQ
    Export:
      Name: !Sub "${EnvironmentName}-EventDLQUrl"

  PutEventsCommand:
    Description: "Command to put test event"
    Value: !Sub |
      aws events put-events --entries '[{"EventBusName":"${ApplicationEventBus}","Source":"com.myapp.orders","DetailType":"order.created","Detail":"{\"order_id\":\"123\",\"amount\":99.99}"}]'
''',
}


# =============================================================================
# CHECKLIST
# =============================================================================

CLOUDFORMATION_CHECKLIST = [
    # Design Phase
    {"id": "CFN-001", "phase": "Design", "item": "Define stack boundaries and cross-stack dependencies", "severity": "high"},
    {"id": "CFN-002", "phase": "Design", "item": "Plan parameter strategy for multi-environment deployment", "severity": "high"},
    {"id": "CFN-003", "phase": "Design", "item": "Identify resources requiring DeletionPolicy/UpdateReplacePolicy", "severity": "high"},
    {"id": "CFN-004", "phase": "Design", "item": "Document cross-stack exports and imports", "severity": "medium"},

    # Authoring Phase
    {"id": "CFN-010", "phase": "Author", "item": "Use AWSTemplateFormatVersion: '2010-09-09'", "severity": "required"},
    {"id": "CFN-011", "phase": "Author", "item": "Include meaningful Description", "severity": "medium"},
    {"id": "CFN-012", "phase": "Author", "item": "Use Parameters with AllowedPattern/AllowedValues", "severity": "high"},
    {"id": "CFN-013", "phase": "Author", "item": "Use Mappings for region-specific values (AMIs, etc)", "severity": "medium"},
    {"id": "CFN-014", "phase": "Author", "item": "Use Conditions for environment-specific resources", "severity": "medium"},
    {"id": "CFN-015", "phase": "Author", "item": "Tag all resources with Environment, Name, Owner", "severity": "high"},
    {"id": "CFN-016", "phase": "Author", "item": "Use !Sub for string interpolation over !Join", "severity": "low"},
    {"id": "CFN-017", "phase": "Author", "item": "Export useful outputs for cross-stack references", "severity": "high"},

    # Security Phase
    {"id": "CFN-020", "phase": "Security", "item": "Enable encryption for S3 buckets", "severity": "critical"},
    {"id": "CFN-021", "phase": "Security", "item": "Enable encryption for RDS/Aurora", "severity": "critical"},
    {"id": "CFN-022", "phase": "Security", "item": "Enable encryption for EBS volumes", "severity": "critical"},
    {"id": "CFN-023", "phase": "Security", "item": "Block public access on S3 buckets", "severity": "critical"},
    {"id": "CFN-024", "phase": "Security", "item": "No wildcard (*) in IAM policy actions", "severity": "high"},
    {"id": "CFN-025", "phase": "Security", "item": "Security groups restrict ingress to specific CIDRs", "severity": "high"},
    {"id": "CFN-026", "phase": "Security", "item": "RDS instances not publicly accessible", "severity": "critical"},
    {"id": "CFN-027", "phase": "Security", "item": "Secrets in Secrets Manager, not Parameters", "severity": "critical"},
    {"id": "CFN-028", "phase": "Security", "item": "Lambda functions in VPC where appropriate", "severity": "medium"},

    # Testing Phase
    {"id": "CFN-030", "phase": "Testing", "item": "Run cfn-lint with no errors", "severity": "required"},
    {"id": "CFN-031", "phase": "Testing", "item": "Run cfn-guard with security rules", "severity": "high"},
    {"id": "CFN-032", "phase": "Testing", "item": "Validate template with AWS CLI", "severity": "required"},
    {"id": "CFN-033", "phase": "Testing", "item": "Test with taskcat in non-prod account", "severity": "medium"},

    # Deployment Phase
    {"id": "CFN-040", "phase": "Deploy", "item": "Create Change Set before every update", "severity": "required"},
    {"id": "CFN-041", "phase": "Deploy", "item": "Review Change Set for unexpected replacements", "severity": "critical"},
    {"id": "CFN-042", "phase": "Deploy", "item": "Tag stack with Git commit SHA", "severity": "high"},
    {"id": "CFN-043", "phase": "Deploy", "item": "Use stack policies to protect critical resources", "severity": "high"},
    {"id": "CFN-044", "phase": "Deploy", "item": "Configure SNS notifications for stack events", "severity": "medium"},

    # Post-Deploy Phase
    {"id": "CFN-050", "phase": "Post-Deploy", "item": "Run drift detection after deploy", "severity": "high"},
    {"id": "CFN-051", "phase": "Post-Deploy", "item": "Document stack outputs", "severity": "medium"},
    {"id": "CFN-052", "phase": "Post-Deploy", "item": "Verify cross-stack exports work", "severity": "high"},
    {"id": "CFN-053", "phase": "Post-Deploy", "item": "Test rollback procedure", "severity": "medium"},
]


# =============================================================================
# CLOUDFORMATION EXPERT AGENT
# =============================================================================

class CloudFormationExpertAgent:
    """
    Senior AWS CloudFormation architect and subject-matter expert.
    Treats infrastructure as code rigorously.
    """

    def __init__(self):
        self.patterns = TEMPLATE_PATTERNS
        self.guard_rules = GUARD_RULES
        self.checklist = CLOUDFORMATION_CHECKLIST

    # -------------------------------------------------------------------------
    # Template Generation
    # -------------------------------------------------------------------------

    def generate_template(self, pattern_name: str) -> Optional[str]:
        """Generate a template from a known pattern."""
        return self.patterns.get(pattern_name)

    def list_patterns(self) -> List[str]:
        """List available template patterns."""
        return list(self.patterns.keys())

    def create_parameter(self, name: str, param_type: str,
                         description: str, **kwargs) -> TemplateParameter:
        """Create a template parameter."""
        return TemplateParameter(
            name=name,
            type=param_type,
            description=description,
            **kwargs
        )

    def create_output(self, name: str, description: str,
                      value: str, export_name: Optional[str] = None) -> TemplateOutput:
        """Create a template output."""
        return TemplateOutput(
            name=name,
            description=description,
            value=value,
            export_name=export_name
        )

    # -------------------------------------------------------------------------
    # Linting and Validation
    # -------------------------------------------------------------------------

    def lint_template(self, template_path: str) -> List[LintResult]:
        """Run cfn-lint on a template."""
        results = []

        try:
            result = subprocess.run(
                ["cfn-lint", template_path, "-f", "json"],
                capture_output=True,
                text=True,
                timeout=60
            )

            if result.stdout:
                try:
                    lint_output = json.loads(result.stdout)
                    for item in lint_output:
                        results.append(LintResult(
                            file_path=item.get("Filename", template_path),
                            rule=item.get("Rule", {}).get("Id", "unknown"),
                            level=item.get("Level", "error"),
                            message=item.get("Message", ""),
                            line=item.get("Location", {}).get("Start", {}).get("LineNumber", 0),
                            column=item.get("Location", {}).get("Start", {}).get("ColumnNumber", 0)
                        ))
                except json.JSONDecodeError:
                    pass

        except FileNotFoundError:
            results.append(LintResult(
                file_path=template_path,
                rule="TOOL-001",
                level="error",
                message="cfn-lint not found. Install with: pip install cfn-lint",
                line=0,
                column=0
            ))
        except subprocess.TimeoutExpired:
            results.append(LintResult(
                file_path=template_path,
                rule="TOOL-002",
                level="error",
                message="cfn-lint timed out",
                line=0,
                column=0
            ))

        return results

    def validate_template_aws(self, template_path: str) -> Tuple[bool, str]:
        """Validate template with AWS CLI."""
        try:
            result = subprocess.run(
                ["aws", "cloudformation", "validate-template",
                 "--template-body", f"file://{template_path}"],
                capture_output=True,
                text=True,
                timeout=30
            )

            if result.returncode == 0:
                return True, "Template is valid"
            else:
                return False, result.stderr

        except FileNotFoundError:
            return False, "AWS CLI not found. Install and configure AWS CLI."
        except subprocess.TimeoutExpired:
            return False, "AWS CLI timed out"

    def validate_with_guard(self, template_path: str,
                            rules: Optional[List[str]] = None) -> List[GuardResult]:
        """Validate template with CloudFormation Guard."""
        results = []

        # If no rules specified, use all
        if rules is None:
            rules = list(self.guard_rules.keys())

        # Write rules to temp file
        rules_content = "\n\n".join(
            self.guard_rules[r] for r in rules if r in self.guard_rules
        )

        rules_file = "/tmp/cfn-guard-rules.guard"
        with open(rules_file, 'w') as f:
            f.write(rules_content)

        try:
            result = subprocess.run(
                ["cfn-guard", "validate",
                 "-d", template_path,
                 "-r", rules_file,
                 "--output-format", "json"],
                capture_output=True,
                text=True,
                timeout=60
            )

            if result.stdout:
                try:
                    guard_output = json.loads(result.stdout)
                    # Parse guard output
                    for file_result in guard_output.get("not_compliant", []):
                        for rule in file_result.get("rules", []):
                            results.append(GuardResult(
                                rule_name=rule.get("name", "unknown"),
                                status="FAIL",
                                message=rule.get("message", ""),
                                resource=rule.get("resource")
                            ))
                except json.JSONDecodeError:
                    pass

            # Add passed rules
            if result.returncode == 0:
                for rule in rules:
                    if not any(r.rule_name == rule and r.status == "FAIL" for r in results):
                        results.append(GuardResult(
                            rule_name=rule,
                            status="PASS",
                            message="Rule passed"
                        ))

        except FileNotFoundError:
            results.append(GuardResult(
                rule_name="TOOL",
                status="SKIP",
                message="cfn-guard not found. Install from: https://github.com/aws-cloudformation/cloudformation-guard"
            ))
        except subprocess.TimeoutExpired:
            results.append(GuardResult(
                rule_name="TOOL",
                status="SKIP",
                message="cfn-guard timed out"
            ))

        return results

    # -------------------------------------------------------------------------
    # Change Set Operations
    # -------------------------------------------------------------------------

    def create_change_set(self, template_path: str, stack_name: str,
                          parameters: Optional[Dict[str, str]] = None,
                          change_set_name: Optional[str] = None) -> str:
        """Generate AWS CLI command to create a change set."""
        if change_set_name is None:
            change_set_name = f"{stack_name}-changeset-{datetime.now().strftime('%Y%m%d%H%M%S')}"

        cmd = [
            "aws", "cloudformation", "create-change-set",
            "--stack-name", stack_name,
            "--template-body", f"file://{template_path}",
            "--change-set-name", change_set_name,
            "--capabilities", "CAPABILITY_NAMED_IAM"
        ]

        if parameters:
            param_str = " ".join(
                f"ParameterKey={k},ParameterValue={v}"
                for k, v in parameters.items()
            )
            cmd.extend(["--parameters", param_str])

        return " ".join(cmd)

    def describe_change_set_command(self, stack_name: str,
                                     change_set_name: str) -> str:
        """Generate command to describe a change set."""
        return (
            f"aws cloudformation describe-change-set "
            f"--stack-name {stack_name} "
            f"--change-set-name {change_set_name}"
        )

    def execute_change_set_command(self, stack_name: str,
                                    change_set_name: str) -> str:
        """Generate command to execute a change set."""
        return (
            f"aws cloudformation execute-change-set "
            f"--stack-name {stack_name} "
            f"--change-set-name {change_set_name}"
        )

    # -------------------------------------------------------------------------
    # Drift Detection
    # -------------------------------------------------------------------------

    def detect_drift_command(self, stack_name: str) -> str:
        """Generate command to detect stack drift."""
        return f"aws cloudformation detect-stack-drift --stack-name {stack_name}"

    def describe_drift_command(self, stack_name: str) -> str:
        """Generate command to describe stack drift status."""
        return (
            f"aws cloudformation describe-stack-resource-drifts "
            f"--stack-name {stack_name} "
            f"--stack-resource-drift-status-filters MODIFIED DELETED"
        )

    # -------------------------------------------------------------------------
    # Guard Rules
    # -------------------------------------------------------------------------

    def get_guard_rules(self, rule_names: Optional[List[str]] = None) -> str:
        """Get CloudFormation Guard rules."""
        if rule_names is None:
            rule_names = list(self.guard_rules.keys())

        rules = []
        for name in rule_names:
            if name in self.guard_rules:
                rules.append(f"# Rule: {name}")
                rules.append(self.guard_rules[name])

        return "\n".join(rules)

    def list_guard_rules(self) -> List[str]:
        """List available guard rule names."""
        return list(self.guard_rules.keys())

    # -------------------------------------------------------------------------
    # Checklist
    # -------------------------------------------------------------------------

    def get_checklist(self, phase: Optional[str] = None) -> List[Dict[str, str]]:
        """Get deployment checklist, optionally filtered by phase."""
        if phase:
            return [c for c in self.checklist if c["phase"].lower() == phase.lower()]
        return self.checklist

    def format_checklist(self, phase: Optional[str] = None) -> str:
        """Format checklist as markdown."""
        items = self.get_checklist(phase)

        lines = ["# CloudFormation Deployment Checklist\n"]

        current_phase = None
        for item in items:
            if item["phase"] != current_phase:
                current_phase = item["phase"]
                lines.append(f"\n## {current_phase} Phase\n")

            severity_icon = {
                "critical": "🔴",
                "required": "🔴",
                "high": "🟠",
                "medium": "🟡",
                "low": "🟢"
            }.get(item["severity"], "⚪")

            lines.append(f"- [ ] {severity_icon} **{item['id']}**: {item['item']}")

        return "\n".join(lines)

    # -------------------------------------------------------------------------
    # Stack Operations Commands
    # -------------------------------------------------------------------------

    def create_stack_command(self, template_path: str, stack_name: str,
                              parameters: Optional[Dict[str, str]] = None,
                              tags: Optional[Dict[str, str]] = None) -> str:
        """Generate command to create a stack."""
        cmd = [
            "aws", "cloudformation", "create-stack",
            "--stack-name", stack_name,
            "--template-body", f"file://{template_path}",
            "--capabilities", "CAPABILITY_NAMED_IAM"
        ]

        if parameters:
            params = " ".join(
                f"ParameterKey={k},ParameterValue={v}"
                for k, v in parameters.items()
            )
            cmd.extend(["--parameters", params])

        if tags:
            tag_str = " ".join(
                f"Key={k},Value={v}"
                for k, v in tags.items()
            )
            cmd.extend(["--tags", tag_str])

        return " ".join(cmd)

    def delete_stack_command(self, stack_name: str) -> str:
        """Generate command to delete a stack."""
        return f"aws cloudformation delete-stack --stack-name {stack_name}"

    def describe_stack_command(self, stack_name: str) -> str:
        """Generate command to describe a stack."""
        return f"aws cloudformation describe-stacks --stack-name {stack_name}"

    def list_exports_command(self) -> str:
        """Generate command to list all exports."""
        return "aws cloudformation list-exports"

    # -------------------------------------------------------------------------
    # Intrinsic Function Helpers
    # -------------------------------------------------------------------------

    def ref(self, logical_id: str) -> str:
        """Generate Ref intrinsic function."""
        return f"!Ref {logical_id}"

    def get_att(self, logical_id: str, attribute: str) -> str:
        """Generate GetAtt intrinsic function."""
        return f"!GetAtt {logical_id}.{attribute}"

    def sub(self, string: str) -> str:
        """Generate Sub intrinsic function."""
        return f'!Sub "{string}"'

    def join(self, delimiter: str, values: List[str]) -> str:
        """Generate Join intrinsic function."""
        return f"!Join [{delimiter}, [{', '.join(values)}]]"

    def if_condition(self, condition: str, true_value: str, false_value: str) -> str:
        """Generate If intrinsic function."""
        return f"!If [{condition}, {true_value}, {false_value}]"

    def find_in_map(self, map_name: str, key1: str, key2: str) -> str:
        """Generate FindInMap intrinsic function."""
        return f"!FindInMap [{map_name}, {key1}, {key2}]"

    def import_value(self, export_name: str) -> str:
        """Generate ImportValue intrinsic function."""
        return f"!ImportValue {export_name}"

    def select(self, index: int, values: str) -> str:
        """Generate Select intrinsic function."""
        return f"!Select [{index}, {values}]"

    # -------------------------------------------------------------------------
    # Cost Estimation
    # -------------------------------------------------------------------------

    def estimate_cost(self, template_content: str,
                      region: str = "us-east-1") -> CostEstimate:
        """
        Estimate monthly cost for a CloudFormation template.
        Parses YAML/JSON template and calculates costs based on resources.
        """
        resources = []
        assumptions = [
            "Prices are for us-east-1 region (on-demand)",
            "Estimates assume 730 hours/month (24/7 operation)",
            "Data transfer costs not included",
            "Free tier not applied",
        ]

        try:
            # Try yaml first, fall back to json
            try:
                import yaml
                template = yaml.safe_load(template_content)
            except ImportError:
                # Fall back to JSON parsing for JSON templates
                template = json.loads(template_content)
        except Exception:
            return CostEstimate(
                template_name="unknown",
                total_monthly=0,
                total_yearly=0,
                resources=[],
                assumptions=["Error parsing template"],
                region=region
            )

        template_resources = template.get("Resources", {})

        for logical_id, resource_def in template_resources.items():
            resource_type = resource_def.get("Type", "")
            properties = resource_def.get("Properties", {})

            cost = self._estimate_resource_cost(
                logical_id, resource_type, properties
            )
            if cost:
                resources.append(cost)

        total_monthly = sum(r.monthly_cost for r in resources)
        total_yearly = total_monthly * 12

        return CostEstimate(
            template_name=template.get("Description", "Unnamed Template")[:50],
            total_monthly=round(total_monthly, 2),
            total_yearly=round(total_yearly, 2),
            resources=resources,
            assumptions=assumptions,
            region=region
        )

    def _estimate_resource_cost(self, logical_id: str, resource_type: str,
                                 properties: Dict[str, Any]) -> Optional[ResourceCost]:
        """Estimate cost for a single resource."""
        hours_per_month = 730

        # EC2 Instances
        if resource_type == "AWS::EC2::Instance":
            instance_type = properties.get("InstanceType", "t3.medium")
            hourly = AWS_PRICING["ec2"].get(instance_type, 0.05)
            monthly = hourly * hours_per_month
            return ResourceCost(
                resource_type=resource_type,
                logical_id=logical_id,
                monthly_cost=round(monthly, 2),
                hourly_cost=hourly,
                cost_factors={"instance_type": instance_type},
                notes=f"{instance_type} instance"
            )

        # RDS Instances
        if resource_type in ["AWS::RDS::DBInstance", "AWS::RDS::DBCluster"]:
            instance_class = properties.get("DBInstanceClass", "db.t3.medium")
            hourly = AWS_PRICING["rds"].get(instance_class, 0.07)
            monthly = hourly * hours_per_month
            return ResourceCost(
                resource_type=resource_type,
                logical_id=logical_id,
                monthly_cost=round(monthly, 2),
                hourly_cost=hourly,
                cost_factors={"instance_class": instance_class},
                notes=f"{instance_class} database"
            )

        # NAT Gateway
        if resource_type == "AWS::EC2::NatGateway":
            hourly = AWS_PRICING["nat_gateway"]["hourly"]
            monthly = hourly * hours_per_month
            return ResourceCost(
                resource_type=resource_type,
                logical_id=logical_id,
                monthly_cost=round(monthly, 2),
                hourly_cost=hourly,
                cost_factors={},
                notes="NAT Gateway (+ data processing)"
            )

        # Application Load Balancer
        if resource_type == "AWS::ElasticLoadBalancingV2::LoadBalancer":
            hourly = AWS_PRICING["alb"]["hourly"]
            monthly = hourly * hours_per_month
            return ResourceCost(
                resource_type=resource_type,
                logical_id=logical_id,
                monthly_cost=round(monthly, 2),
                hourly_cost=hourly,
                cost_factors={},
                notes="ALB (+ LCU charges)"
            )

        # ECS Fargate
        if resource_type == "AWS::ECS::Service":
            # Estimate based on task count
            desired_count = properties.get("DesiredCount", 2)
            vcpu_hours = 0.25 * hours_per_month * desired_count  # Assume 0.25 vCPU
            gb_hours = 0.5 * hours_per_month * desired_count  # Assume 0.5 GB
            monthly = (vcpu_hours * AWS_PRICING["fargate"]["vcpu_hour"] +
                      gb_hours * AWS_PRICING["fargate"]["gb_hour"])
            return ResourceCost(
                resource_type=resource_type,
                logical_id=logical_id,
                monthly_cost=round(monthly, 2),
                cost_factors={"desired_count": desired_count},
                notes=f"Fargate ({desired_count} tasks)"
            )

        # Lambda Function
        if resource_type in ["AWS::Lambda::Function", "AWS::Serverless::Function"]:
            memory_mb = properties.get("MemorySize", 128)
            # Estimate 100K invocations/month, 1 second average
            monthly = (0.1 * AWS_PRICING["lambda"]["requests_1m"] +
                      100000 * (memory_mb / 1024) * AWS_PRICING["lambda"]["gb_second"])
            return ResourceCost(
                resource_type=resource_type,
                logical_id=logical_id,
                monthly_cost=round(monthly, 2),
                cost_factors={"memory_mb": memory_mb},
                notes=f"Lambda ({memory_mb}MB, est. 100K inv/mo)"
            )

        # EKS Cluster
        if resource_type == "AWS::EKS::Cluster":
            hourly = AWS_PRICING["eks"]["cluster_hour"]
            monthly = hourly * hours_per_month
            return ResourceCost(
                resource_type=resource_type,
                logical_id=logical_id,
                monthly_cost=round(monthly, 2),
                hourly_cost=hourly,
                cost_factors={},
                notes="EKS cluster management fee"
            )

        # EKS Node Group (managed nodes)
        if resource_type == "AWS::EKS::Nodegroup":
            instance_types = properties.get("InstanceTypes", ["t3.medium"])
            desired = properties.get("ScalingConfig", {}).get("DesiredSize", 2)
            instance_type = instance_types[0] if instance_types else "t3.medium"
            hourly = AWS_PRICING["ec2"].get(instance_type, 0.05)
            monthly = hourly * hours_per_month * desired
            return ResourceCost(
                resource_type=resource_type,
                logical_id=logical_id,
                monthly_cost=round(monthly, 2),
                hourly_cost=hourly * desired,
                cost_factors={"instance_type": instance_type, "node_count": desired},
                notes=f"EKS nodes ({desired}x {instance_type})"
            )

        # Step Functions
        if resource_type == "AWS::StepFunctions::StateMachine":
            # Estimate 10K transitions/month
            monthly = 10 * AWS_PRICING["stepfunctions"]["transitions_1k"]
            return ResourceCost(
                resource_type=resource_type,
                logical_id=logical_id,
                monthly_cost=round(monthly, 2),
                cost_factors={},
                notes="Step Functions (est. 10K transitions/mo)"
            )

        # EventBridge
        if resource_type == "AWS::Events::EventBus":
            # Estimate 1M events/month
            monthly = AWS_PRICING["eventbridge"]["events_1m"]
            return ResourceCost(
                resource_type=resource_type,
                logical_id=logical_id,
                monthly_cost=round(monthly, 2),
                cost_factors={},
                notes="EventBridge (est. 1M events/mo)"
            )

        # CloudWatch Log Group
        if resource_type == "AWS::Logs::LogGroup":
            # Estimate 1 GB/month ingestion
            monthly = AWS_PRICING["cloudwatch"]["log_gb"]
            return ResourceCost(
                resource_type=resource_type,
                logical_id=logical_id,
                monthly_cost=round(monthly, 2),
                cost_factors={},
                notes="CloudWatch Logs (est. 1GB/mo)"
            )

        # S3 Bucket (minimal cost, varies by usage)
        if resource_type == "AWS::S3::Bucket":
            # Estimate 10 GB storage
            monthly = 10 * AWS_PRICING["s3"]["standard_gb"]
            return ResourceCost(
                resource_type=resource_type,
                logical_id=logical_id,
                monthly_cost=round(monthly, 2),
                cost_factors={},
                notes="S3 bucket (est. 10GB storage)"
            )

        # DynamoDB Table (on-demand)
        if resource_type == "AWS::DynamoDB::Table":
            billing_mode = properties.get("BillingMode", "PAY_PER_REQUEST")
            if billing_mode == "PAY_PER_REQUEST":
                monthly = 5.0  # Estimate for light usage
                return ResourceCost(
                    resource_type=resource_type,
                    logical_id=logical_id,
                    monthly_cost=round(monthly, 2),
                    cost_factors={"billing_mode": billing_mode},
                    notes="DynamoDB on-demand (est. light usage)"
                )

        return None

    def format_cost_estimate(self, estimate: CostEstimate) -> str:
        """Format cost estimate as markdown report."""
        lines = [
            "# CloudFormation Cost Estimate\n",
            f"**Template:** {estimate.template_name}",
            f"**Region:** {estimate.region}",
            f"**Generated:** {estimate.generated_at}\n",
            "## Summary\n",
            f"| Period | Estimated Cost |",
            f"|--------|----------------|",
            f"| Monthly | ${estimate.total_monthly:,.2f} |",
            f"| Yearly | ${estimate.total_yearly:,.2f} |",
            "\n## Resource Breakdown\n",
            "| Resource | Type | Monthly Cost | Notes |",
            "|----------|------|--------------|-------|",
        ]

        for r in sorted(estimate.resources, key=lambda x: -x.monthly_cost):
            resource_type_short = r.resource_type.replace("AWS::", "").replace("::", "/")
            lines.append(
                f"| {r.logical_id} | {resource_type_short} | ${r.monthly_cost:,.2f} | {r.notes} |"
            )

        lines.append("\n## Assumptions\n")
        for assumption in estimate.assumptions:
            lines.append(f"- {assumption}")

        lines.append("\n## Disclaimer\n")
        lines.append("*This is an estimate based on simplified pricing models. ")
        lines.append("Actual costs may vary based on usage patterns, data transfer, ")
        lines.append("reserved capacity, and other factors. Use AWS Pricing Calculator ")
        lines.append("for more accurate estimates.*")

        return "\n".join(lines)

    # -------------------------------------------------------------------------
    # CDK TypeScript Generation
    # -------------------------------------------------------------------------

    def generate_cdk_typescript(self, template_content: str) -> str:
        """
        Generate AWS CDK TypeScript code from a CloudFormation template.
        """
        try:
            # Try yaml first, fall back to json
            try:
                import yaml
                template = yaml.safe_load(template_content)
            except ImportError:
                template = json.loads(template_content)
        except Exception:
            return "// Error: Could not parse template"

        lines = [
            "import * as cdk from 'aws-cdk-lib';",
            "import * as ec2 from 'aws-cdk-lib/aws-ec2';",
            "import * as ecs from 'aws-cdk-lib/aws-ecs';",
            "import * as ecs_patterns from 'aws-cdk-lib/aws-ecs-patterns';",
            "import * as rds from 'aws-cdk-lib/aws-rds';",
            "import * as s3 from 'aws-cdk-lib/aws-s3';",
            "import * as lambda from 'aws-cdk-lib/aws-lambda';",
            "import * as iam from 'aws-cdk-lib/aws-iam';",
            "import * as eks from 'aws-cdk-lib/aws-eks';",
            "import * as stepfunctions from 'aws-cdk-lib/aws-stepfunctions';",
            "import * as events from 'aws-cdk-lib/aws-events';",
            "import { Construct } from 'constructs';",
            "",
            "export interface StackProps extends cdk.StackProps {",
            "  environmentName: string;",
            "}",
            "",
            "export class GeneratedStack extends cdk.Stack {",
            "  constructor(scope: Construct, id: string, props: StackProps) {",
            "    super(scope, id, props);",
            "",
            "    const { environmentName } = props;",
            "",
        ]

        resources = template.get("Resources", {})

        for logical_id, resource_def in resources.items():
            resource_type = resource_def.get("Type", "")
            properties = resource_def.get("Properties", {})

            cdk_code = self._resource_to_cdk(logical_id, resource_type, properties)
            if cdk_code:
                lines.extend(["", cdk_code])

        lines.extend([
            "  }",
            "}",
            "",
            "// Usage:",
            "// const app = new cdk.App();",
            "// new GeneratedStack(app, 'MyStack', {",
            "//   environmentName: 'dev',",
            "//   env: { account: '123456789012', region: 'us-east-1' },",
            "// });",
        ])

        return "\n".join(lines)

    def _resource_to_cdk(self, logical_id: str, resource_type: str,
                          properties: Dict[str, Any]) -> Optional[str]:
        """Convert a single CloudFormation resource to CDK TypeScript."""
        var_name = self._to_camel_case(logical_id)

        # VPC
        if resource_type == "AWS::EC2::VPC":
            cidr = properties.get("CidrBlock", "10.0.0.0/16")
            return f"""    // {logical_id}
    const {var_name} = new ec2.Vpc(this, '{logical_id}', {{
      ipAddresses: ec2.IpAddresses.cidr('{cidr}'),
      maxAzs: 2,
      natGateways: 1,
      subnetConfiguration: [
        {{ name: 'Public', subnetType: ec2.SubnetType.PUBLIC, cidrMask: 24 }},
        {{ name: 'Private', subnetType: ec2.SubnetType.PRIVATE_WITH_EGRESS, cidrMask: 24 }},
      ],
    }});"""

        # ECS Cluster
        if resource_type == "AWS::ECS::Cluster":
            return f"""    // {logical_id}
    const {var_name} = new ecs.Cluster(this, '{logical_id}', {{
      clusterName: `${{environmentName}}-cluster`,
      containerInsights: true,
    }});"""

        # ECS Fargate Service
        if resource_type == "AWS::ECS::Service":
            desired = properties.get("DesiredCount", 2)
            return f"""    // {logical_id}
    const {var_name} = new ecs_patterns.ApplicationLoadBalancedFargateService(this, '{logical_id}', {{
      cluster: cluster,
      desiredCount: {desired},
      taskImageOptions: {{
        image: ecs.ContainerImage.fromRegistry('nginx:latest'),
      }},
      publicLoadBalancer: true,
    }});"""

        # S3 Bucket
        if resource_type == "AWS::S3::Bucket":
            return f"""    // {logical_id}
    const {var_name} = new s3.Bucket(this, '{logical_id}', {{
      bucketName: `${{cdk.Aws.ACCOUNT_ID}}-${{environmentName}}-bucket`,
      encryption: s3.BucketEncryption.S3_MANAGED,
      blockPublicAccess: s3.BlockPublicAccess.BLOCK_ALL,
      versioned: true,
      removalPolicy: cdk.RemovalPolicy.RETAIN,
    }});"""

        # Lambda Function
        if resource_type in ["AWS::Lambda::Function", "AWS::Serverless::Function"]:
            runtime = properties.get("Runtime", "python3.11")
            memory = properties.get("MemorySize", 256)
            timeout = properties.get("Timeout", 30)
            return f"""    // {logical_id}
    const {var_name} = new lambda.Function(this, '{logical_id}', {{
      functionName: `${{environmentName}}-{logical_id.lower()}`,
      runtime: lambda.Runtime.PYTHON_3_11,
      handler: 'index.handler',
      code: lambda.Code.fromInline('def handler(event, context): return {{"statusCode": 200}}'),
      memorySize: {memory},
      timeout: cdk.Duration.seconds({timeout}),
    }});"""

        # RDS Aurora Cluster
        if resource_type == "AWS::RDS::DBCluster":
            return f"""    // {logical_id}
    const {var_name} = new rds.DatabaseCluster(this, '{logical_id}', {{
      engine: rds.DatabaseClusterEngine.auroraPostgres({{
        version: rds.AuroraPostgresEngineVersion.VER_15_4,
      }}),
      credentials: rds.Credentials.fromGeneratedSecret('dbadmin'),
      defaultDatabaseName: 'appdb',
      serverlessV2MinCapacity: 0.5,
      serverlessV2MaxCapacity: 2,
      writer: rds.ClusterInstance.serverlessV2('writer'),
      vpc,
      vpcSubnets: {{ subnetType: ec2.SubnetType.PRIVATE_WITH_EGRESS }},
    }});"""

        # EKS Cluster
        if resource_type == "AWS::EKS::Cluster":
            return f"""    // {logical_id}
    const {var_name} = new eks.Cluster(this, '{logical_id}', {{
      clusterName: `${{environmentName}}-cluster`,
      version: eks.KubernetesVersion.V1_28,
      defaultCapacity: 2,
      defaultCapacityInstance: ec2.InstanceType.of(ec2.InstanceClass.T3, ec2.InstanceSize.MEDIUM),
    }});"""

        # Step Functions State Machine
        if resource_type == "AWS::StepFunctions::StateMachine":
            return f"""    // {logical_id}
    const {var_name} = new stepfunctions.StateMachine(this, '{logical_id}', {{
      stateMachineName: `${{environmentName}}-state-machine`,
      stateMachineType: stepfunctions.StateMachineType.STANDARD,
      definition: stepfunctions.Chain.start(
        new stepfunctions.Pass(this, 'StartState')
      ),
    }});"""

        # EventBridge Event Bus
        if resource_type == "AWS::Events::EventBus":
            return f"""    // {logical_id}
    const {var_name} = new events.EventBus(this, '{logical_id}', {{
      eventBusName: `${{environmentName}}-event-bus`,
    }});"""

        # IAM Role
        if resource_type == "AWS::IAM::Role":
            return f"""    // {logical_id}
    const {var_name} = new iam.Role(this, '{logical_id}', {{
      roleName: `${{environmentName}}-{logical_id.lower()}`,
      assumedBy: new iam.ServicePrincipal('lambda.amazonaws.com'),
    }});"""

        # Security Group
        if resource_type == "AWS::EC2::SecurityGroup":
            description = properties.get("GroupDescription", "Security group")
            return f"""    // {logical_id}
    const {var_name} = new ec2.SecurityGroup(this, '{logical_id}', {{
      vpc,
      description: '{description}',
      allowAllOutbound: true,
    }});"""

        # Default: return comment for unsupported resource
        return f"""    // TODO: {logical_id} ({resource_type})
    // Manual conversion required for this resource type"""

    def _to_camel_case(self, name: str) -> str:
        """Convert PascalCase to camelCase."""
        if not name:
            return name
        return name[0].lower() + name[1:]

    # -------------------------------------------------------------------------
    # StackSets Multi-Region Deployment
    # -------------------------------------------------------------------------

    def create_stack_set_command(self, config: StackSetConfig) -> str:
        """Generate AWS CLI command to create a StackSet."""
        cmd = [
            "aws", "cloudformation", "create-stack-set",
            "--stack-set-name", config.stack_set_name,
            "--template-body", f"file://{config.template_path}",
            "--capabilities", "CAPABILITY_NAMED_IAM",
            "--permission-model", config.permission_model,
        ]

        if config.parameters:
            params = " ".join(
                f"ParameterKey={k},ParameterValue={v}"
                for k, v in config.parameters.items()
            )
            cmd.extend(["--parameters", params])

        if config.auto_deployment and config.permission_model == "SERVICE_MANAGED":
            cmd.extend(["--auto-deployment", "Enabled=true,RetainStacksOnAccountRemoval=false"])

        return " ".join(cmd)

    def create_stack_instances_command(self, config: StackSetConfig) -> str:
        """Generate AWS CLI command to create stack instances across regions."""
        cmd = [
            "aws", "cloudformation", "create-stack-instances",
            "--stack-set-name", config.stack_set_name,
            "--regions", " ".join(config.regions),
        ]

        if config.accounts:
            cmd.extend(["--accounts", " ".join(config.accounts)])
        elif config.organizational_units:
            cmd.extend(["--deployment-targets",
                       f"OrganizationalUnitIds={','.join(config.organizational_units)}"])

        if config.operation_preferences:
            prefs = config.operation_preferences
            pref_parts = []
            if "max_concurrent" in prefs:
                pref_parts.append(f"MaxConcurrentCount={prefs['max_concurrent']}")
            if "failure_tolerance" in prefs:
                pref_parts.append(f"FailureToleranceCount={prefs['failure_tolerance']}")
            if "region_concurrency" in prefs:
                pref_parts.append(f"RegionConcurrencyType={prefs['region_concurrency']}")
            if pref_parts:
                cmd.extend(["--operation-preferences", ",".join(pref_parts)])

        return " ".join(cmd)

    def describe_stack_set_command(self, stack_set_name: str) -> str:
        """Generate command to describe a StackSet."""
        return f"aws cloudformation describe-stack-set --stack-set-name {stack_set_name}"

    def list_stack_instances_command(self, stack_set_name: str) -> str:
        """Generate command to list stack instances."""
        return (
            f"aws cloudformation list-stack-instances "
            f"--stack-set-name {stack_set_name}"
        )

    def delete_stack_instances_command(self, stack_set_name: str,
                                        regions: List[str],
                                        accounts: List[str]) -> str:
        """Generate command to delete stack instances."""
        return (
            f"aws cloudformation delete-stack-instances "
            f"--stack-set-name {stack_set_name} "
            f"--regions {' '.join(regions)} "
            f"--accounts {' '.join(accounts)} "
            f"--no-retain-stacks"
        )

    def generate_stackset_workflow(self, stack_set_name: str,
                                    template_path: str,
                                    regions: List[str],
                                    accounts: List[str]) -> str:
        """Generate complete StackSet deployment workflow."""
        config = StackSetConfig(
            stack_set_name=stack_set_name,
            template_path=template_path,
            regions=regions,
            accounts=accounts,
            operation_preferences={
                "max_concurrent": 5,
                "failure_tolerance": 1,
                "region_concurrency": "PARALLEL"
            }
        )

        workflow = f"""# StackSet Multi-Region Deployment Workflow
## Stack Set: {stack_set_name}
## Regions: {', '.join(regions)}
## Accounts: {', '.join(accounts)}

### Step 1: Create StackSet Definition

```bash
{self.create_stack_set_command(config)}
```

### Step 2: Wait for StackSet Creation

```bash
aws cloudformation describe-stack-set \\
  --stack-set-name {stack_set_name} \\
  --query 'StackSet.Status'
```

### Step 3: Create Stack Instances

```bash
{self.create_stack_instances_command(config)}
```

### Step 4: Monitor Deployment Progress

```bash
# Watch operation status
aws cloudformation list-stack-set-operations \\
  --stack-set-name {stack_set_name}

# Check instance status
{self.list_stack_instances_command(stack_set_name)}
```

### Step 5: Verify Deployment

```bash
# Check each region
for region in {' '.join(regions)}; do
  echo "Checking $region..."
  aws cloudformation list-stack-instances \\
    --stack-set-name {stack_set_name} \\
    --stack-instance-region $region
done
```

### Rollback Commands (if needed)

```bash
# Delete instances (keeps StackSet definition)
{self.delete_stack_instances_command(stack_set_name, regions, accounts)}

# Delete StackSet (after instances deleted)
aws cloudformation delete-stack-set --stack-set-name {stack_set_name}
```

### Best Practices

1. **Test First**: Deploy to a single region/account before multi-region
2. **Use Operation Preferences**: Control concurrency and failure tolerance
3. **Monitor**: Watch CloudFormation events during deployment
4. **Drift Detection**: Run periodic drift checks across regions
5. **Version Tags**: Tag StackSet with version for tracking

"""
        return workflow


# =============================================================================
# CLI INTERFACE
# =============================================================================

def print_banner():
    """Print CLI banner."""
    banner = """
╔══════════════════════════════════════════════════════════════════╗
║              CloudFormation Expert Agent                          ║
║                                                                   ║
║  Infrastructure as Code | Change Sets | Drift Detection | Guard ║
╚══════════════════════════════════════════════════════════════════╝
"""
    print(banner)


def cmd_demo(agent: CloudFormationExpertAgent):
    """Run demonstration."""
    print("\n## CloudFormation Expert Agent Demo\n")

    # Show available patterns
    print("### Available Template Patterns\n")
    for pattern in agent.list_patterns():
        print(f"  - {pattern}")

    # Generate VPC template
    print("\n### Generating VPC Template\n")
    vpc_template = agent.generate_template("vpc")
    print("```yaml")
    print(vpc_template[:1500] + "...")
    print("```")

    # Show guard rules
    print("\n### Security Guard Rules\n")
    for rule in agent.list_guard_rules():
        print(f"  - {rule}")

    # Show change set workflow
    print("\n### Change Set Workflow\n")
    print("```bash")
    print("# 1. Create change set")
    print(agent.create_change_set("template.yaml", "my-stack"))
    print("\n# 2. Describe change set")
    print(agent.describe_change_set_command("my-stack", "my-stack-changeset-20240101"))
    print("\n# 3. Execute change set (after review)")
    print(agent.execute_change_set_command("my-stack", "my-stack-changeset-20240101"))
    print("```")

    # Show drift detection
    print("\n### Drift Detection\n")
    print("```bash")
    print(agent.detect_drift_command("my-stack"))
    print(agent.describe_drift_command("my-stack"))
    print("```")

    print("\n### Demo Complete!")


def cmd_generate(agent: CloudFormationExpertAgent, pattern: str):
    """Generate a template from a pattern."""
    template = agent.generate_template(pattern)
    if template:
        print(template)
    else:
        print(f"Unknown pattern: {pattern}")
        print(f"\nAvailable patterns: {', '.join(agent.list_patterns())}")


def cmd_lint(agent: CloudFormationExpertAgent, template_path: str):
    """Lint a template."""
    print(f"\n## Linting: {template_path}\n")

    results = agent.lint_template(template_path)

    if not results:
        print("✅ No issues found!")
        return

    errors = [r for r in results if r.level == "error"]
    warnings = [r for r in results if r.level == "warning"]

    print(f"Found {len(errors)} errors, {len(warnings)} warnings\n")

    for result in results:
        icon = "❌" if result.level == "error" else "⚠️"
        print(f"{icon} [{result.rule}] Line {result.line}: {result.message}")


def cmd_validate(agent: CloudFormationExpertAgent, template_path: str):
    """Validate template with Guard rules."""
    print(f"\n## Validating: {template_path}\n")

    results = agent.validate_with_guard(template_path)

    passed = [r for r in results if r.status == "PASS"]
    failed = [r for r in results if r.status == "FAIL"]
    skipped = [r for r in results if r.status == "SKIP"]

    print(f"Results: {len(passed)} passed, {len(failed)} failed, {len(skipped)} skipped\n")

    for result in results:
        icon = "✅" if result.status == "PASS" else "❌" if result.status == "FAIL" else "⏭️"
        print(f"{icon} {result.rule_name}: {result.message}")


def cmd_changeset(agent: CloudFormationExpertAgent, template_path: str, stack_name: str):
    """Generate change set commands."""
    print(f"\n## Change Set Workflow for {stack_name}\n")

    print("### Step 1: Create Change Set\n")
    print("```bash")
    print(agent.create_change_set(template_path, stack_name))
    print("```")

    change_set_name = f"{stack_name}-changeset-{datetime.now().strftime('%Y%m%d%H%M%S')}"

    print("\n### Step 2: Describe Change Set (review changes)\n")
    print("```bash")
    print(agent.describe_change_set_command(stack_name, change_set_name))
    print("```")

    print("\n### Step 3: Execute Change Set (after review)\n")
    print("```bash")
    print(agent.execute_change_set_command(stack_name, change_set_name))
    print("```")

    print("\n### Step 4: Monitor Stack Events\n")
    print("```bash")
    print(f"aws cloudformation describe-stack-events --stack-name {stack_name}")
    print("```")


def cmd_guard_rules(agent: CloudFormationExpertAgent):
    """Display guard rules."""
    print("\n## CloudFormation Guard Security Rules\n")

    for name in agent.list_guard_rules():
        print(f"### {name}\n")
        print("```")
        print(agent.guard_rules[name])
        print("```")


def cmd_checklist(agent: CloudFormationExpertAgent, phase: Optional[str] = None):
    """Display deployment checklist."""
    print(agent.format_checklist(phase))


def cmd_cost(agent: CloudFormationExpertAgent, template_path: str):
    """Estimate costs for a template."""
    print(f"\n## Estimating Costs: {template_path}\n")

    try:
        with open(template_path, 'r') as f:
            template_content = f.read()
    except FileNotFoundError:
        print(f"Error: Template file not found: {template_path}")
        return

    estimate = agent.estimate_cost(template_content)
    print(agent.format_cost_estimate(estimate))


def cmd_cdk(agent: CloudFormationExpertAgent, template_path: str):
    """Generate CDK TypeScript from template."""
    print(f"\n## Generating CDK TypeScript: {template_path}\n")

    try:
        with open(template_path, 'r') as f:
            template_content = f.read()
    except FileNotFoundError:
        print(f"Error: Template file not found: {template_path}")
        return

    cdk_code = agent.generate_cdk_typescript(template_content)
    print("```typescript")
    print(cdk_code)
    print("```")


def cmd_stackset(agent: CloudFormationExpertAgent, template_path: str,
                  stack_set_name: str, regions: str, accounts: str):
    """Generate StackSet deployment workflow."""
    region_list = [r.strip() for r in regions.split(",")]
    account_list = [a.strip() for a in accounts.split(",")]

    workflow = agent.generate_stackset_workflow(
        stack_set_name=stack_set_name,
        template_path=template_path,
        regions=region_list,
        accounts=account_list
    )
    print(workflow)


def main():
    """Main entry point."""
    import argparse

    parser = argparse.ArgumentParser(
        description="CloudFormation Expert Agent",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s --demo                         Run demonstration
  %(prog)s --generate vpc                 Generate VPC template
  %(prog)s --generate ecs-fargate         Generate ECS Fargate template
  %(prog)s --generate s3-secure           Generate secure S3 template
  %(prog)s --generate lambda              Generate Lambda template
  %(prog)s --generate rds-aurora          Generate Aurora template
  %(prog)s --generate eks                 Generate EKS cluster template
  %(prog)s --generate stepfunctions       Generate Step Functions template
  %(prog)s --generate eventbridge         Generate EventBridge template
  %(prog)s --lint template.yaml           Lint template with cfn-lint
  %(prog)s --validate template.yaml       Validate with Guard rules
  %(prog)s --changeset template.yaml --stack-name mystack
  %(prog)s --guard-rules                  Show Guard security rules
  %(prog)s --checklist                    Show deployment checklist
  %(prog)s --checklist --phase Deploy     Filter checklist by phase
  %(prog)s --cost template.yaml           Estimate monthly costs
  %(prog)s --cdk template.yaml            Generate CDK TypeScript code
  %(prog)s --stackset template.yaml --stack-set-name my-set --regions us-east-1,us-west-2 --accounts 123456789012
        """
    )

    parser.add_argument("--demo", action="store_true",
                        help="Run demonstration")
    parser.add_argument("--generate", metavar="PATTERN",
                        help="Generate template from pattern")
    parser.add_argument("--list-patterns", action="store_true",
                        help="List available patterns")
    parser.add_argument("--lint", metavar="TEMPLATE",
                        help="Lint template with cfn-lint")
    parser.add_argument("--validate", metavar="TEMPLATE",
                        help="Validate template with Guard rules")
    parser.add_argument("--changeset", metavar="TEMPLATE",
                        help="Generate change set commands")
    parser.add_argument("--stack-name", metavar="NAME",
                        help="Stack name for change set")
    parser.add_argument("--guard-rules", action="store_true",
                        help="Show CloudFormation Guard rules")
    parser.add_argument("--checklist", action="store_true",
                        help="Show deployment checklist")
    parser.add_argument("--phase", metavar="PHASE",
                        help="Filter checklist by phase")
    # New Batch 3 options
    parser.add_argument("--cost", metavar="TEMPLATE",
                        help="Estimate monthly costs for template")
    parser.add_argument("--cdk", metavar="TEMPLATE",
                        help="Generate CDK TypeScript from template")
    parser.add_argument("--stackset", metavar="TEMPLATE",
                        help="Generate StackSet multi-region deployment workflow")
    parser.add_argument("--stack-set-name", metavar="NAME",
                        help="StackSet name for multi-region deployment")
    parser.add_argument("--regions", metavar="REGIONS",
                        help="Comma-separated list of regions (e.g., us-east-1,us-west-2)")
    parser.add_argument("--accounts", metavar="ACCOUNTS",
                        help="Comma-separated list of AWS account IDs")

    args = parser.parse_args()

    print_banner()

    agent = CloudFormationExpertAgent()

    if args.demo:
        cmd_demo(agent)
    elif args.generate:
        cmd_generate(agent, args.generate)
    elif args.list_patterns:
        print("\n## Available Template Patterns\n")
        for pattern in agent.list_patterns():
            print(f"  - {pattern}")
    elif args.lint:
        cmd_lint(agent, args.lint)
    elif args.validate:
        cmd_validate(agent, args.validate)
    elif args.changeset:
        if not args.stack_name:
            print("Error: --stack-name required with --changeset")
            sys.exit(1)
        cmd_changeset(agent, args.changeset, args.stack_name)
    elif args.guard_rules:
        cmd_guard_rules(agent)
    elif args.checklist:
        cmd_checklist(agent, args.phase)
    elif args.cost:
        cmd_cost(agent, args.cost)
    elif args.cdk:
        cmd_cdk(agent, args.cdk)
    elif args.stackset:
        if not args.stack_set_name or not args.regions or not args.accounts:
            print("Error: --stack-set-name, --regions, and --accounts required with --stackset")
            sys.exit(1)
        cmd_stackset(agent, args.stackset, args.stack_set_name, args.regions, args.accounts)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
