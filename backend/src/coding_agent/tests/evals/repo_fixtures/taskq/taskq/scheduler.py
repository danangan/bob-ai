from dataclasses import dataclass, field
from typing import Dict, Iterable, List, Optional


@dataclass
class Task:
    name: str
    priority: int = 0
    depends_on: List[str] = field(default_factory=list)
    completed: bool = False


class Scheduler:
    def __init__(self) -> None:
        # dicts keep insertion order, which breaks priority ties
        self._tasks: Dict[str, Task] = {}

    def add(self, name: str, priority: int = 0, depends_on: Iterable[str] = ()) -> Task:
        if name in self._tasks:
            raise ValueError(f"duplicate task: {name}")
        deps = list(depends_on)
        for dep in deps:
            if dep not in self._tasks:
                raise ValueError(f"unknown dependency: {dep}")
        task = Task(name, priority, deps)
        self._tasks[name] = task
        return task

    def complete(self, name: str) -> None:
        self._tasks[name].completed = True

    def _is_ready(self, task: Task) -> bool:
        return not task.completed and all(
            self._tasks[dep].completed for dep in task.depends_on
        )

    def next_ready(self) -> Optional[str]:
        ready = [t for t in self._tasks.values() if self._is_ready(t)]
        if not ready:
            return None
        return max(ready, key=lambda t: t.priority).name

    def pending(self) -> List[str]:
        return [t.name for t in self._tasks.values() if not t.completed]
