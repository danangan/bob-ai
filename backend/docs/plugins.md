# Plugins

A plugin gives the agent more tools. To add one:

1. Create a class in [core/plugins](../src/coding_agent/core/plugins) that has everything in the `Plugin` protocol in [base.py](../src/coding_agent/core/plugins/base.py). The [Jira plugin](../src/coding_agent/core/plugins/jira/plugin.py) is an example.
2. Add it to `PLUGINS` in [registry.py](../src/coding_agent/core/plugins/registry.py).

Its guide, variables and tools are then shown in Settings, and it's disabled until the user enables it. Plugins are part of the app: they can't be installed while it's running, and **they aren't isolated from it**.

```python
class ExamplePlugin:
    id: str = "example"
    name: str = "Example"
    description: str = "A guide for the user, as **Markdown**."
    variables: Sequence[PluginVariable] = (
        PluginVariable("EXAMPLE_API_TOKEN", "Where to find it", secret=True),
    )

    def create_tools(self, get_variable: GetVariable) -> list[BaseTool]:
        @tool
        def example_search(query: str) -> str:
            """Tells the agent what this does and when to use it."""
            return search(query, token=get_variable("EXAMPLE_API_TOKEN"))

        return [example_search]
```

## Rules

- **Names:** variables start with the ID in capitals (`EXAMPLE_`), and tools start with the ID (`example_`). Otherwise, the app doesn't start, or the plugin's tools aren't used.
- **Variables:** only call `get_variable` while a tool runs, and don't keep its values. It only returns variables the plugin declares. Secrets have to be saved as secrets.
- **Errors:** raise `PluginError` with a message that helps the agent. The agent and the logs get it, so never include a secret. For other errors, they only get the type.
- **Where tools run:** in the backend, not in the sandbox. Don't let the agent choose which server gets a secret. Use HTTPS, set a timeout, and don't follow redirects.
- **Changes:** say "Only use this if you were asked to" in the descriptions of tools that change something. If it isn't clear whether a change worked, say so in the error, so that it isn't made twice.

[PluginManager](../src/coding_agent/core/plugins/manager.py) connects plugins to the [secrets and variables](../src/coding_agent/core/store/variable.py), which don't depend on plugins. Enabled plugins that aren't set up are skipped.
