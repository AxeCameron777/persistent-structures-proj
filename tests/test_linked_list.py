import unittest

from persistent_structures import PersistentLinkedList


def make_list(*values):
    linked = PersistentLinkedList()
    for value in values:
        linked = linked.append(value)
    return linked


class LinkedListTests(unittest.TestCase):

    def test_empty_list_has_no_cursors(self):
        linked = PersistentLinkedList()
        self.assertEqual(len(linked), 0)
        self.assertEqual(list(linked), [])
        self.assertEqual(list(reversed(linked)), [])
        self.assertIsNone(linked.first())
        self.assertIsNone(linked.last())

    def test_append_prepend_and_walk_both_directions(self):
        base = make_list("b")
        linked = base.prepend("a").append("c")
        self.assertEqual(len(linked), 3)
        self.assertEqual(list(linked), ["a", "b", "c"])
        self.assertEqual(list(reversed(linked)), ["c", "b", "a"])
        self.assertEqual(list(base), ["b"])
        first, last = linked.first(), linked.last()
        self.assertEqual(first.value, "a")
        self.assertEqual(first.next().value, "b")
        self.assertIsNone(first.previous())
        self.assertEqual(last.value, "c")
        self.assertEqual(last.previous().value, "b")
        self.assertIsNone(last.next())

    def test_insertion_before_and_after_at_edges_and_in_middle(self):
        base = make_list("a", "c")
        middle = base.insert_before(base.last(), "b")
        left = middle.insert_before(middle.first(), "start")
        right = middle.insert_after(middle.last(), "end")
        self.assertEqual(list(left), ["start", "a", "b", "c"])
        self.assertEqual(list(right), ["a", "b", "c", "end"])
        self.assertEqual(list(base.insert_after(base.first(), "b")), ["a", "b", "c"])
        self.assertEqual(list(base), ["a", "c"])

    def test_remove_middle_then_both_edges(self):
        base = make_list("a", "b", "c")
        shorter = base.remove(base.first().next())
        self.assertEqual(list(shorter), ["a", "c"])
        self.assertEqual(list(reversed(shorter)), ["c", "a"])
        for remaining in (shorter.remove(shorter.first()), shorter.remove(shorter.last())):
            self.assertEqual(len(remaining), 1)
            empty = remaining.remove(remaining.first())
            self.assertIsNone(empty.first())
            self.assertIsNone(empty.last())
            self.assertEqual(list(empty), [])
        self.assertEqual(list(base), ["a", "b", "c"])

    def test_cursor_from_another_version_is_rejected(self):
        base = make_list("a")
        linked = base.append("b")
        cursor = base.first()
        for operation in (
            lambda: linked.insert_before(cursor, "x"),
            lambda: linked.insert_after(cursor, "x"),
            lambda: linked.remove(cursor),
        ):
            with self.assertRaises(ValueError):
                operation()

    def test_cursors_and_iterators_keep_their_version_after_checkout(self):
        base = make_list("a", "b")
        base_id = base.current_version_id()
        left = base.prepend("left")
        right = base.append("right")
        left_id = left.current_version_id()
        cursor = left.first()
        forward = iter(left)
        backward = reversed(left)

        left.checkout(right.current_version_id())
        self.assertEqual(list(left), ["a", "b", "right"])
        self.assertEqual(list(forward), ["left", "a", "b"])
        self.assertEqual(list(backward), ["b", "a", "left"])
        self.assertEqual(cursor.value, "left")
        self.assertEqual(cursor.next().value, "a")
        with self.assertRaises(ValueError):
            left.remove(cursor)

        left.undo()
        self.assertEqual(left.current_version_id(), base_id)
        left.redo()
        self.assertEqual(list(left), ["a", "b", "right"])
        left.checkout(left_id)
        self.assertEqual(list(left.remove(cursor)), ["a", "b"])

    def test_cursor_from_unrelated_list_is_rejected(self):
        linked = make_list("same")
        other = make_list("same")
        with self.assertRaises(ValueError):
            linked.remove(other.first())