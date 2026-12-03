"""Common version history API."""

from copy import copy
from dataclasses import dataclass
from weakref import WeakValueDictionary


@dataclass(frozen=True)
class _Version:
    parent_id: int | None
    state: object


class _History:
    def __init__(self, initial_state: object):
        self.versions = {0: _Version(parent_id=None, state=initial_state)}
        self.next_id = 1
        self.views = WeakValueDictionary()

    def children_by_parent(self) -> dict[int, list[int]]:
        children: dict[int, list[int]] = {}
        for version_id, version in self.versions.items():
            if version.parent_id is not None:
                children.setdefault(version.parent_id, []).append(version_id)
        return children


class PersistentStructure:
    """Base class for persistent data structures."""

    def __init__(self, initial_state: object = None):
        self._history = _History(initial_state)
        self._version_id = 0
        self._redo_ids: list[int] = []
        self._history.views[id(self)] = self

    def _record_version(self, state: object) -> None:
        version_id = self._history.next_id
        self._history.versions[version_id] = _Version(self._version_id, state)
        self._history.next_id += 1
        self._version_id = version_id
        self._redo_ids.clear()

    def _current_state(self) -> object:
        return self._history.versions[self._version_id].state

    def _fork_version(self, state: object):
        result = copy(self)
        result._redo_ids = []
        result._record_version(state)
        self._history.views[id(result)] = result
        return result

    def undo(self) -> None:
        parent_id = self.parent_version_id()
        if parent_id is not None:
            self._redo_ids.append(self._version_id)
            self._version_id = parent_id

    def redo(self) -> None:
        if self._redo_ids:
            self._version_id = self._redo_ids.pop()

    def version_tree(self) -> str:
        """Вернуть дерево версий с отметкой текущей версии."""
        children = self._history.children_by_parent()

        root_marker = " *" if self._version_id == 0 else ""
        lines = [f"0{root_marker}"]
        pending: list[tuple[int, str, bool]] = []

        def queue_children(parent_id: int, prefix: str) -> None:
            child_ids = children.get(parent_id, [])
            for position in range(len(child_ids) - 1, -1, -1):
                pending.append((child_ids[position], prefix, position == len(child_ids) - 1))

        queue_children(0, "")
        while pending:
            version_id, prefix, is_last = pending.pop()
            connector = "└── " if is_last else "├── "
            marker = " *" if self._version_id == version_id else ""
            lines.append(f"{prefix}{connector}{version_id}{marker}")
            queue_children(version_id, prefix + ("    " if is_last else "│   "))
        return "\n".join(lines)

    def checkout(self, version_id: int) -> None:
        """Переключиться на версию с указанным ID."""
        if version_id not in self._history.versions:
            raise KeyError(version_id)
        self._version_id = version_id
        self._redo_ids.clear()

    def current_version_id(self) -> int:
        """Вернуть ID текущей версии."""
        return self._version_id

    def can_undo(self) -> bool:
        """Проверить, доступна ли отмена."""
        return self.parent_version_id() is not None

    def can_redo(self) -> bool:
        """Проверить, доступен ли повтор."""
        return bool(self._redo_ids)

    def checkout_latest(self) -> None:
        """Переключиться на версию с наибольшим ID."""
        self.checkout(max(self._history.versions))

    def delete_branch(self, version_id: int) -> None:
        """Удалить указанную версию и всех её потомков."""
        if version_id not in self._history.versions:
            raise KeyError(version_id)
        if version_id == 0:
            raise ValueError("cannot delete the root version")

        children = self._history.children_by_parent()
        removed = set()
        pending = [version_id]
        while pending:
            current = pending.pop()
            removed.add(current)
            pending.extend(children.get(current, ()))

        views = list(self._history.views.values())
        if any(view._version_id in removed for view in views):
            raise ValueError("branch contains an active version")

        for view in views:
            # redo() reads from the end of the stack.
            for index in range(len(view._redo_ids) - 1, -1, -1):
                if view._redo_ids[index] in removed:
                    del view._redo_ids[:index + 1]
                    break
        for removed_id in removed:
            del self._history.versions[removed_id]

    def parent_version_id(self) -> int | None:
        """Вернуть ID родителя текущей версии."""
        return self._history.versions[self._version_id].parent_id

    def ancestor_version_ids(self) -> list[int]:
        """Вернуть ID предков текущей версии от родителя до корня."""
        ancestors = []
        parent_id = self.parent_version_id()
        while parent_id is not None:
            ancestors.append(parent_id)
            parent_id = self._history.versions[parent_id].parent_id
        return ancestors

    def child_version_ids(self, version_id: int | None = None) -> list[int]:
        """Вернуть ID детей указанной или текущей версии."""
        if version_id is None:
            version_id = self._version_id
        if version_id not in self._history.versions:
            raise KeyError(version_id)
        return [
            child_id
            for child_id, version in self._history.versions.items()
            if version.parent_id == version_id
        ]
