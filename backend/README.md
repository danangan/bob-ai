# BOB AI - Production grade coding Agent Setup 

Coding Agent built using Langchain and FastApi. User request a coding task on a repository, agent will built the solution and will create a pull request as a result.

## Implementation Phase

### Phase 1

- REST API interface
- User invoke agent via REST API interface
- Agent provision a sandbox VM to work on
- Agent pull repository into the workspace
- Agent create a solution on the workspace
- Agent create a branch, commit, and push the solution
- Agent create a pull request
- Basic agent loop
  - No validation loop
  - No human loop
  - No context manipulation

## Implementation Phase 2

- DB persistence
- Async worker architecture:
  - User create tasks, api put the task into a queue
  - Worker picks up the task and run agent to work on the task
- UI for:
  - Inspecting task statuses and see result
  - Inspecting errors
  - Inspecting sandboxes

### Implementation Phase 3

- Evaluator agent loop (extra evaluator)
- Human loop
- Building eval