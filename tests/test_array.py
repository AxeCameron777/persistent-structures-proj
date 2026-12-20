import unittest

from persistent_structures import PersistentArray


def make_array(*values):
    array = PersistentArray()
    for value in values:
        array = array.append(value)
    return array


class ArrayTests(unittest.TestCase):

    def test_empty_array(self):
        array = PersistentArray()
        self.assertEqual(len(array), 0)
        self.assertEqual(list(array), [])

    def test_append_keeps_source_and_independent_branches(self):
        base = make_array(1)
        left = base.append(2)
        right = base.append(3)
        self.assertEqual(list(base), [1])
        self.assertEqual(list(left), [1, 2])
        self.assertEqual(list(right), [1, 3])

    def test_index_reads_on_both_sides_of_block_boundary(self):
        array = make_array(*range(100))
        self.assertEqual(len(array), 100)
        for index in (0, 31, 32, 63, 64, 99):
            with self.subTest(index=index):
                self.assertEqual(array[index], index)

    def test_assignment_changes_only_selected_element(self):
        array = make_array(*range(70))
        array[32] = None
        expected = list(range(70))
        expected[32] = None
        self.assertEqual(list(array), expected)
        array.undo()
        self.assertEqual(list(array), list(range(70)))

    def test_pop_across_block_boundary_preserves_source(self):
        array = make_array(*range(65))
        shorter = array.pop().pop()
        self.assertEqual(list(shorter), list(range(63)))
        self.assertEqual(list(array), list(range(65)))

    def test_pop_from_singleton_returns_empty_array(self):
        array = make_array(1)
        self.assertEqual(list(array.pop()), [])
        self.assertEqual(list(array), [1])

    def test_invalid_index_and_empty_pop_raise_index_error(self):
        for array, index in ((PersistentArray(), 0), (make_array(1), 1)):
            with self.subTest(index=index):
                with self.assertRaises(IndexError):
                    array[index]
                with self.assertRaises(IndexError):
                    array[index] = "invalid"
        with self.assertRaises(IndexError):
            PersistentArray().pop()

    def test_negative_indices_read_and_update(self):
        array = make_array("a", "b", "c")
        self.assertEqual(array[-1], "c")
        self.assertEqual(array[-3], "a")

        array[-2] = "updated"
        self.assertEqual(list(array), ["a", "updated", "c"])
        array.undo()
        self.assertEqual(list(array), ["a", "b", "c"])

        with self.assertRaises(IndexError):
            array[-4]