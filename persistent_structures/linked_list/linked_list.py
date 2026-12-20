"""Персистентный двусвязный список с хранением узлов в AVL-дереве."""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import cast

from .._avl import AVLTree
from ..base import PersistentStructure


@dataclass(frozen=True, slots=True)
class _ListNode:
    value: object
    previous_id: int | None
    next_id: int | None


@dataclass(frozen=True, slots=True)
class _ListState:
    nodes: AVLTree
    first_id: int | None = None
    last_id: int | None = None
    next_node_id: int = 0


@dataclass(frozen=True, slots=True, eq=False)
class Cursor:
    """Курсор, привязанный к версии списка."""

    _state: _ListState
    _node_id: int

    @property
    def _node(self) -> _ListNode:
        return self._state.nodes[self._node_id]

    @property
    def value(self):
        return self._node.value

    def next(self) -> Cursor | None:
        node_id = self._node.next_id
        return Cursor(self._state, node_id) if node_id is not None else None

    def previous(self) -> Cursor | None:
        node_id = self._node.previous_id
        return Cursor(self._state, node_id) if node_id is not None else None


class PersistentLinkedList(PersistentStructure):
    """Двусвязный список, изменения которого создают новые версии."""

    def __init__(self):
        super().__init__(_ListState(AVLTree()))

    @property
    def _state(self) -> _ListState:
        return cast(_ListState, self._current_state())

    def __len__(self):
        return len(self._state.nodes)

    def __iter__(self):
        state = self._state
        return self._walk(state, state.first_id, reverse=False)

    def __reversed__(self):
        state = self._state
        return self._walk(state, state.last_id, reverse=True)

    @staticmethod
    def _walk(state, node_id, *, reverse):
        while node_id is not None:
            node = state.nodes[node_id]
            yield node.value
            node_id = node.previous_id if reverse else node.next_id

    def first(self) -> Cursor | None:
        state = self._state
        return Cursor(state, state.first_id) if state.first_id is not None else None

    def last(self) -> Cursor | None:
        state = self._state
        return Cursor(state, state.last_id) if state.last_id is not None else None

    def append(self, value):
        state = self._state
        return self._insert_between(state, state.last_id, None, value)

    def prepend(self, value):
        state = self._state
        return self._insert_between(state, None, state.first_id, value)

    def _insert_between(self, state, previous_id, next_id, value):
        node_id = state.next_node_id
        nodes = state.nodes.set(node_id, _ListNode(value, previous_id, next_id))
        if previous_id is not None:
            nodes = nodes.set(previous_id, replace(nodes[previous_id], next_id=node_id))
        if next_id is not None:
            nodes = nodes.set(next_id, replace(nodes[next_id], previous_id=node_id))

        return self._fork_version(_ListState(
            nodes,
            first_id=node_id if previous_id is None else state.first_id,
            last_id=node_id if next_id is None else state.last_id,
            next_node_id=node_id + 1,
        ))

    @staticmethod
    def _node_at(state, cursor):
        if not isinstance(cursor, Cursor) or cursor._state is not state:
            raise ValueError("cursor must belong to the current list version")
        return cursor._node

    def insert_before(self, cursor, value):
        state = self._state
        node = self._node_at(state, cursor)
        return self._insert_between(state, node.previous_id, cursor._node_id, value)

    def insert_after(self, cursor, value):
        state = self._state
        node = self._node_at(state, cursor)
        return self._insert_between(state, cursor._node_id, node.next_id, value)

    def remove(self, cursor):
        state = self._state
        node = self._node_at(state, cursor)
        previous_id, next_id = node.previous_id, node.next_id
        nodes = state.nodes.remove(cursor._node_id)

        if previous_id is not None:
            nodes = nodes.set(previous_id, replace(nodes[previous_id], next_id=next_id))
        if next_id is not None:
            nodes = nodes.set(next_id, replace(nodes[next_id], previous_id=previous_id))

        return self._fork_version(replace(
            state,
            nodes=nodes,
            first_id=next_id if previous_id is None else state.first_id,
            last_id=previous_id if next_id is None else state.last_id,
        ))