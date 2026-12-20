import unittest

from persistent_structures import PersistentArray, PersistentLinkedList, PersistentMap


def append_to_map(mapping, value):
    mapping[0] = value
    return mapping


SCENARIOS = (
    (PersistentArray, PersistentArray.append, list),
    (PersistentLinkedList, PersistentLinkedList.append, list),
    (PersistentMap, append_to_map, lambda mapping: list(mapping.items())),
)


class VersionHistoryTests(unittest.TestCase):
    def test_root_has_id_zero_and_no_links(self):
        for factory, change, read in SCENARIOS:
            with self.subTest(structure=factory.__name__):
                v = factory()
                self.assertEqual(v.current_version_id(), 0)
                self.assertIsNone(v.parent_version_id())
                self.assertEqual(v.ancestor_version_ids(), [])
                self.assertEqual(v.child_version_ids(), [])
                self.assertFalse(v.can_undo())
                self.assertFalse(v.can_redo())
                v.undo()
                v.redo()
                v.checkout_latest()
                self.assertEqual(v.current_version_id(), 0)

    def test_undo_and_redo_replay_multiple_steps(self):
        for factory, change, read in SCENARIOS:
            with self.subTest(structure=factory.__name__):
                v = change(change(factory(), "a"), "b")
                latest = read(v)
                v.undo()
                self.assertEqual(v.current_version_id(), 1)
                self.assertTrue(v.can_redo())
                v.undo()
                self.assertEqual(v.current_version_id(), 0)
                self.assertFalse(v.can_undo())
                v.redo()
                self.assertEqual(v.current_version_id(), 1)
                v.redo()
                self.assertEqual(v.current_version_id(), 2)
                self.assertEqual(read(v), latest)
                self.assertFalse(v.can_redo())

    def test_branching_keeps_old_versions_and_clears_redo(self):
        for factory, change, read in SCENARIOS:
            with self.subTest(structure=factory.__name__):
                v = change(change(factory(), "a"), "b")
                old = read(v)
                v.undo()
                v = change(v, "c")
                new = read(v)
                self.assertFalse(v.can_redo())
                v.redo()
                self.assertEqual(v.current_version_id(), 3)
                self.assertEqual(v.parent_version_id(), 1)
                self.assertEqual(v.ancestor_version_ids(), [1, 0])
                self.assertEqual(v.child_version_ids(0), [1])
                self.assertEqual(v.child_version_ids(1), [2, 3])
                self.assertEqual(v.child_version_ids(2), [])
                self.assertEqual(v.child_version_ids(), [])
                self.assertEqual(v.version_tree().splitlines(), ["0", "└── 1", "    ├── 2", "    └── 3 *"])
                v.checkout(2)
                self.assertEqual(read(v), old)
                v.checkout_latest()
                self.assertEqual(v.current_version_id(), 3)
                self.assertEqual(read(v), new)

    def test_checkout_clears_redo_and_undo_uses_selected_parent(self):
        for factory, change, read in SCENARIOS:
            with self.subTest(structure=factory.__name__):
                v = change(change(factory(), "a"), "b")
                v.undo()
                self.assertTrue(v.can_redo())
                v.checkout(2)
                self.assertFalse(v.can_redo())
                v.undo()
                self.assertEqual(v.current_version_id(), 1)

    def test_unknown_ids_raise_key_error(self):
        for factory, change, read in SCENARIOS:
            with self.subTest(structure=factory.__name__):
                v = factory()
                for action in (v.checkout, v.delete_branch, v.child_version_ids):
                    with self.assertRaises(KeyError):
                        action(999)
                self.assertEqual(v.current_version_id(), 0)

    def test_cannot_delete_root_or_ancestor_of_current_version(self):
        for factory, change, read in SCENARIOS:
            with self.subTest(structure=factory.__name__):
                v = change(change(factory(), "a"), "b")
                for version_id in (0, 1, 2):
                    with self.assertRaises(ValueError):
                        v.delete_branch(version_id)
                self.assertEqual(v.current_version_id(), 2)

    def test_delete_branch_removes_descendants_and_truncates_redo(self):
        for factory, change, read in SCENARIOS:
            with self.subTest(structure=factory.__name__):
                v = change(change(change(factory(), "a"), "b"), "c")
                v.undo()
                v.undo()
                v.undo()
                v.delete_branch(2)
                self.assertTrue(v.can_redo())
                v.redo()
                self.assertEqual(v.current_version_id(), 1)
                self.assertFalse(v.can_redo())
                self.assertEqual(v.child_version_ids(), [])
                for version_id in (2, 3):
                    with self.assertRaises(KeyError):
                        v.checkout(version_id)
                v.checkout_latest()
                self.assertEqual(v.current_version_id(), 1)
                v = change(v, "d")
                self.assertEqual(v.current_version_id(), 4)

    def test_delete_unrelated_branch_preserves_redo(self):
        base = PersistentArray().append("base")
        kept = base.append("kept")
        kept_id = kept.current_version_id()
        removed = base.append("removed")
        removed_id = removed.current_version_id()
        kept.undo()
        removed.undo()

        base.delete_branch(removed_id)

        self.assertEqual(base.child_version_ids(), [kept_id])
        self.assertFalse(removed.can_redo())
        self.assertTrue(kept.can_redo())
        kept.redo()
        self.assertEqual(kept.current_version_id(), kept_id)
        self.assertEqual(list(kept), ["base", "kept"])