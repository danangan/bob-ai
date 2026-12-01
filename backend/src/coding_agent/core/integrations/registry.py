from .base import Integration
from .jira.integration import JiraIntegration

INTEGRATIONS: list[Integration] = [JiraIntegration()]
