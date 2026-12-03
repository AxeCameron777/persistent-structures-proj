"""Персистентная структура данных."""

from ..base import PersistentStructure


class PersistentLinkedList(PersistentStructure):
    """Персистентная структура данных."""

    def __len__(self):
        pass

    def __iter__(self):
        pass

    def __reversed__(self):
        pass

    def first(self):
        pass

    def last(self):
        pass

    def append(self, value):
        pass

    def prepend(self, value):
        pass

    def insert_before(self, cursor, value):
        pass

    def insert_after(self, cursor, value):
        pass

    def remove(self, cursor):
        pass


class Cursor:
    """Курсор, привязанный к версии списка."""

    @property
    def value(self):
        pass

    def next(self):
        pass

    def previous(self):
        pass
