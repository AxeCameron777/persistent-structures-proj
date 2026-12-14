"""Внутреннее персистентное AVL-дерево для хранения пар ключ–значение."""

from __future__ import annotations

from dataclasses import dataclass, field, replace


@dataclass(frozen=True, slots=True, eq=False)
class _Node:
    key: object
    value: object
    left: _Node | None = None
    right: _Node | None = None
    height: int = field(init=False)
    size: int = field(init=False)

    def __post_init__(self):
        object.__setattr__(self, "height", 1 + max(_height(self.left), _height(self.right)))
        object.__setattr__(self, "size", 1 + _size(self.left) + _size(self.right))


def _height(node):
    return node.height if node is not None else 0


def _size(node):
    return node.size if node is not None else 0


def _balance_factor(node):
    return _height(node.left) - _height(node.right)


def _rotate_left(node):
    pivot = node.right
    return replace(pivot, left=replace(node, right=pivot.left))


def _rotate_right(node):
    pivot = node.left
    return replace(pivot, right=replace(node, left=pivot.right))


def _rebalance(node):
    balance = _balance_factor(node)
    if balance > 1:
        if _balance_factor(node.left) < 0:
            node = replace(node, left=_rotate_left(node.left))
        return _rotate_right(node)
    if balance < -1:
        if _balance_factor(node.right) > 0:
            node = replace(node, right=_rotate_right(node.right))
        return _rotate_left(node)
    return node


def _set(node, key, value):
    if node is None:
        return _Node(key, value)
    if key < node.key:
        return _rebalance(replace(node, left=_set(node.left, key, value)))
    if node.key < key:
        return _rebalance(replace(node, right=_set(node.right, key, value)))
    return replace(node, value=value)


def _remove_min(node):
    if node.left is None:
        return node, node.right

    minimum, left = _remove_min(node.left)
    return minimum, _rebalance(replace(node, left=left))


def _remove(node, key):
    if node is None:
        raise KeyError(key)
    if key < node.key:
        return _rebalance(replace(node, left=_remove(node.left, key)))
    if node.key < key:
        return _rebalance(replace(node, right=_remove(node.right, key)))
    if node.left is None:
        return node.right
    if node.right is None:
        return node.left

    successor, right = _remove_min(node.right)
    return _rebalance(_Node(successor.key, successor.value, node.left, right))


@dataclass(frozen=True, slots=True, eq=False)
class AVLTree:
    """Упорядоченное дерево с неизменяемыми узлами.

    Две версии разделяют поддеревья, которых не коснулось обновление.
    Ключи сравниваются через <, по одному ключу на позицию в порядке.
    """

    _root: _Node | None = field(default=None, repr=False)

    def __len__(self):
        return _size(self._root)

    def __getitem__(self, key):
        node = self._root
        while node is not None:
            if key < node.key:
                node = node.left
            elif node.key < key:
                node = node.right
            else:
                return node.value
        raise KeyError(key)

    def set(self, key, value) -> AVLTree:
        """Вернуть дерево с добавленной или обновлённой парой."""
        return AVLTree(_set(self._root, key, value))

    def remove(self, key) -> AVLTree:
        """Вернуть дерево без ключа. Отсутствующий ключ вызывает KeyError."""
        return AVLTree(_remove(self._root, key))

    def items(self):
        """Перебрать пары в порядке ключей."""
        stack = []
        node = self._root
        while node is not None or stack:
            while node is not None:
                stack.append(node)
                node = node.left
            node = stack.pop()
            yield node.key, node.value
            node = node.right