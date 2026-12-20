"""Персистентный ассоциативный массив на AVL-дереве."""

from typing import cast

from .._avl import AVLTree
from ..base import PersistentStructure


class PersistentMap(PersistentStructure):
    """Упорядоченная карта с общей историей версий."""

    def __init__(self):
        super().__init__(AVLTree())

    @property
    def _state(self) -> AVLTree:
        return cast(AVLTree, self._current_state())

    def __len__(self):
        return len(self._state)

    def __iter__(self):
        return (key for key, _ in self.items())

    def __getitem__(self, key):
        return self._state[key]

    def items(self):
        return self._state.items()

    def __setitem__(self, key, value):
        new_tree = self._state.set(key, value)
        self._record_version(new_tree)

    def remove(self, key):
        new_tree = self._state.remove(key)
        return self._fork_version(new_tree)