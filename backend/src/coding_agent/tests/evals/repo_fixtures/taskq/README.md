# taskq

In-memory task scheduler with priorities and dependencies.

```python
from taskq import Scheduler

s = Scheduler()
s.add("build", priority=1)
s.add("test", priority=2, depends_on=["build"])
s.add("lint", priority=5)

s.next_ready()  # 'lint': highest priority among tasks whose dependencies are done
s.complete("lint")
s.next_ready()  # 'build'
s.complete("build")
s.next_ready()  # 'test'
```

Rules:

- Higher `priority` runs first; ties go to the task added first.
- A task is ready when every task in `depends_on` is completed.
- `next_ready()` returns `None` when no pending task is ready.
- `add` raises `ValueError` for a duplicate name or an unknown dependency.
- `complete` raises `KeyError` for an unknown task.

## Development

Requires Python 3.8+, no third-party dependencies.

```sh
python3 -m unittest
```
