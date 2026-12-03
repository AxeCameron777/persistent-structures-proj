"""Персистентный массив с блочным хранением."""

from dataclasses import dataclass
from itertools import chain
from operator import index as to_index
from typing import cast

from ..base import PersistentStructure


_BLOCK_SIZE = 32


@dataclass(frozen=True)
class _ArrayState:
    blocks: tuple[tuple[object, ...], ...]
    size: int


class PersistentArray(PersistentStructure):
    """Массив, версии которого могут разделять неизменяемые блоки."""

    def __init__(self):
        super().__init__(_ArrayState((), 0))

    @property
    def _state(self) -> _ArrayState:
        return cast(_ArrayState, self._current_state())

    def __len__(self):
        return self._state.size

    def __iter__(self):
        return chain.from_iterable(self._state.blocks)

    @staticmethod
    def _locate(index, size):
        index = to_index(index)
        if index < 0:
            index += size
        if not 0 <= index < size:
            raise IndexError("array index out of range")
        return divmod(index, _BLOCK_SIZE)

    def __getitem__(self, index):
        state = self._state
        block, offset = self._locate(index, state.size)
        return state.blocks[block][offset]

    def __setitem__(self, index, value):
        state = self._state
        block, offset = self._locate(index, state.size)
        old_block = state.blocks[block]
        new_block = old_block[:offset] + (value,) + old_block[offset + 1:]
        blocks = state.blocks[:block] + (new_block,) + state.blocks[block + 1:]
        self._record_version(_ArrayState(blocks, state.size))

    def append(self, value):
        state = self._state
        if state.size % _BLOCK_SIZE == 0:
            blocks = state.blocks + ((value,),)
        else:
            last = state.blocks[-1] + (value,)
            blocks = state.blocks[:-1] + (last,)
        return self._fork_version(_ArrayState(blocks, state.size + 1))

    def pop(self):
        state = self._state
        if state.size == 0:
            raise IndexError("pop from empty array")
        last = state.blocks[-1][:-1]
        blocks = state.blocks[:-1] + ((last,) if last else ())
        return self._fork_version(_ArrayState(blocks, state.size - 1))
