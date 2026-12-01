from .base import Plugin
from .jira.plugin import JiraPlugin

PLUGINS: list[Plugin] = [JiraPlugin()]
