from .base import Integration
from .confluence import ConfluenceIntegration
from .context7 import Context7Integration
from .gitlab import GitLabIntegration
from .jira.integration import JiraIntegration
from .linear import LinearIntegration
from .notion import NotionIntegration
from .sentry import SentryIntegration

# In the order they're shown, with each category's together
INTEGRATIONS: list[Integration] = [
    JiraIntegration(),
    LinearIntegration(),
    GitLabIntegration(),
    ConfluenceIntegration(),
    Context7Integration(),
    NotionIntegration(),
    SentryIntegration(),
]
