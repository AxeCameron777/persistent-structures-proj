import unittest

from persistent_structures._avl import AVLTree


class AVLTreeTests(unittest.TestCase):
    def assert_balanced(self, node):
        if node is None:
            return 0, 0
        left_height, left_size = self.assert_balanced(node.left)
        right_height, right_size = self.assert_balanced(node.right)
        height = 1 + max(left_height, right_height)
        size = 1 + left_size + right_size
        self.assertLessEqual(abs(left_height - right_height), 1)
        self.assertEqual(node.height, height)
        self.assertEqual(node.size, size)
        return height, size

    def test_empty_tree_and_missing_keys(self):
        tree = AVLTree()
        self.assertEqual(len(tree), 0)
        self.assertEqual(list(tree.items()), [])
        with self.assertRaises(KeyError):
            tree[1]
        with self.assertRaises(KeyError):
            tree.remove(1)

    def test_single_and_double_rotations(self):
        for keys in [(3, 2, 1), (1, 2, 3), (3, 1, 2), (1, 3, 2)]:
            with self.subTest(keys=keys):
                tree = AVLTree()
                for key in keys:
                    tree = tree.set(key, str(key))
                self.assertEqual(tree._root.key, 2)
                self.assertEqual(list(tree.items()), [(1, "1"), (2, "2"), (3, "3")])
                self.assert_balanced(tree._root)

    def test_replace_and_remove_preserve_previous_versions(self):
        original = AVLTree().set(2, "two").set(1, "one").set(3, None)
        updated = original.set(1, "new")
        removed = original.remove(1)

        self.assertEqual(original[1], "one")
        self.assertEqual(updated[1], "new")
        self.assertIsNone(removed[3])
        self.assertEqual(len(updated), 3)
        self.assertEqual(len(removed), 2)
        with self.assertRaises(KeyError):
            removed[1]
        self.assertIs(updated._root.right, original._root.right)
        self.assertIs(removed._root.right, original._root.right)

    def test_insertions_and_deletions_match_reference(self):
        tree = AVLTree()
        reference = {}
        for key in range(64):
            tree = tree.set(key, str(key))
            reference[key] = str(key)
            self.assert_balanced(tree._root)

        for key in [31, *range(0, 64, 2), *range(1, 31, 2), *range(33, 64, 2)]:
            with self.subTest(removed=key):
                tree = tree.remove(key)
                del reference[key]
                self.assertEqual(list(tree.items()), sorted(reference.items()))
                self.assertEqual(len(tree), len(reference))
                self.assert_balanced(tree._root)


if __name__ == "__main__":
    unittest.main()