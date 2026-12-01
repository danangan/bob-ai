# Integrations

An integration gives the agent more tools. To add one:

1. Create a class in [core/integrations](../src/coding_agent/core/integrations) that has everything in the `Integration` protocol in [base.py](../src/coding_agent/core/integrations/base.py). The [Jira integration](../src/coding_agent/core/integrations/jira/integration.py) is an example.
2. Add it to `INTEGRATIONS` in [registry.py](../src/coding_agent/core/integrations/registry.py).

Its guide, variables and tools are then shown in Settings, and it's disabled until the user enables it. Integrations are part of the app: they can't be installed while it's running, and **they aren't isolated from it**.

```python
class ExampleIntegration:
    id: str = "example"
    name: str = "Example"
    description: str = "A guide for the user, as **Markdown**."
    variables: Sequence[IntegrationVariable] = (
        IntegrationVariable("EXAMPLE_API_TOKEN", "Where to find it", secret=True),
    )

    def create_tools(self, get_variable: GetVariable) -> list[BaseTool]:
        @tool
        def example_search(query: str) -> str:
            """Tells the agent what this does and when to use it."""
            return search(query, token=get_variable("EXAMPLE_API_TOKEN"))

        return [example_search]
```

## Rules

- **Names:** variables start with the ID in capitals (`EXAMPLE_`), and tools start with the ID (`example_`). Otherwise, the app doesn't start, or the integration's tools aren't used.
- **Variables:** only call `get_variable` while a tool runs, and don't keep its values. It only returns variables the integration declares. Secrets have to be saved as secrets.
- **Errors:** raise `IntegrationError` with a message that helps the agent. The agent and the logs get it, so never include a secret. For other errors, they only get the type.
- **Where tools run:** in the backend, not in the sandbox. Don't let the agent choose which server gets a secret. Use HTTPS, set a timeout, and don't follow redirects.
- **Changes:** say "Only use this if you were asked to" in the descriptions of tools that change something. If it isn't clear whether a change worked, say so in the error, so that it isn't made twice.

[IntegrationManager](../src/coding_agent/core/integrations/manager.py) connects integrations to the [secrets and variables](../src/coding_agent/core/variables/store.py), which don't depend on integrations. Enabled integrations that aren't set up are skipped.
