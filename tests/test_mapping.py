import unittest

from persistent_structures import PersistentMap


def make_map(*items):
    mapping = PersistentMap()
    for key, value in items:
        mapping[key] = value
    return mapping


class MappingTests(unittest.TestCase):

    def test_empty_map(self):
        mapping = PersistentMap()
        self.assertEqual(len(mapping), 0)
        self.assertEqual(list(mapping), [])
        self.assertEqual(list(mapping.items()), [])

    def test_insert_and_replace_preserve_size_and_order(self):
        mapping = make_map(("c", 3), ("a", 1), ("b", 2))
        mapping["b"] = None
        self.assertEqual(len(mapping), 3)
        self.assertIsNone(mapping["b"])
        self.assertEqual(list(mapping), ["a", "b", "c"])
        self.assertEqual(list(mapping.items()), [("a", 1), ("b", None), ("c", 3)])

    def test_remove_returns_new_map_and_preserves_old_map(self):
        base = make_map((2, "b"), (1, "a"), (3, "c"))
        left, right = base.remove(2), base.remove(3)
        self.assertEqual(list(left.items()), [(1, "a"), (3, "c")])
        self.assertEqual(list(right.items()), [(1, "a"), (2, "b")])
        self.assertEqual(list(base.items()), [(1, "a"), (2, "b"), (3, "c")])
        self.assertEqual(len(left), 2)

    def test_missing_keys_raise_key_error(self):
        mapping = make_map(("a", 1))
        with self.assertRaises(KeyError):
            mapping["missing"]
        with self.assertRaises(KeyError):
            mapping.remove("missing")

    def test_ordered_insertions_and_deletions_match_reference(self):
        for keys in (range(64), reversed(range(64))):
            mapping = make_map(*((key, key * 10) for key in keys))
            expected = {key: key * 10 for key in range(64)}
            for key in range(0, 64, 2):
                mapping = mapping.remove(key)
                del expected[key]
            self.assertEqual(list(mapping.items()), sorted(expected.items()))
            self.assertEqual(len(mapping), len(expected))
            for key, value in expected.items():
                self.assertEqual(mapping[key], value)

    def test_nested_update_undo_restores_outer_version(self):
        inner = make_map(("x", 1))
        outer = make_map(("inner", inner))
        replacement = inner.remove("x")
        replacement["x"] = 2
        outer["inner"] = replacement
        self.assertEqual(outer["inner"]["x"], 2)
        outer.undo()
        self.assertEqual(outer["inner"]["x"], 1)
        outer.redo()
        self.assertEqual(outer["inner"]["x"], 2)

    def test_iterators_keep_their_version_after_assignment_and_checkout(self):
        mapping = make_map(("b", 2), ("a", 1))
        original_id = mapping.current_version_id()
        keys = iter(mapping)
        items = mapping.items()

        mapping["b"] = 20
        mapping["c"] = 3
        updated_id = mapping.current_version_id()
        updated_items = mapping.items()

        mapping.checkout(original_id)
        self.assertEqual(list(mapping.items()), [("a", 1), ("b", 2)])

        mapping.checkout(updated_id)
        self.assertEqual(list(keys), ["a", "b"])
        self.assertEqual(list(items), [("a", 1), ("b", 2)])

        mapping.undo()
        self.assertEqual(list(mapping.items()), [("a", 1), ("b", 20)])
        self.assertEqual(list(updated_items), [("a", 1), ("b", 20), ("c", 3)])