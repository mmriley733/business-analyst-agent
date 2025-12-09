"""
Enterprise Connectors

Integrations with enterprise systems, SaaS platforms, and databases.
"""

from .base import (
    Connector,
    ConnectorConfig,
    ConnectorStatus,
    ConnectionPool,
)

from .database import (
    DatabaseConnector,
    PostgreSQLConnector,
    MySQLConnector,
    MongoDBConnector,
)

from .saas import (
    SalesforceConnector,
    HubSpotConnector,
    JiraConnector,
    SlackConnector,
)

from .cloud import (
    AWSConnector,
    GCPConnector,
    AzureConnector,
)

from .file import (
    S3Connector,
    GCSConnector,
    FTPConnector,
)

__all__ = [
    # Base
    "Connector",
    "ConnectorConfig",
    "ConnectorStatus",
    "ConnectionPool",
    # Database
    "DatabaseConnector",
    "PostgreSQLConnector",
    "MySQLConnector",
    "MongoDBConnector",
    # SaaS
    "SalesforceConnector",
    "HubSpotConnector",
    "JiraConnector",
    "SlackConnector",
    # Cloud
    "AWSConnector",
    "GCPConnector",
    "AzureConnector",
    # File
    "S3Connector",
    "GCSConnector",
    "FTPConnector",
]
