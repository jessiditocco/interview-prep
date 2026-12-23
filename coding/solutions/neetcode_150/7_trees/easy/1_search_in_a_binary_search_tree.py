r"""
Problem: Search in a Binary Search Tree
Link: https://neetcode.io/problems/search-in-a-binary-search-tree/question

Given the root of a BST and a value val, return the node whose value
equals val (i.e. the subtree rooted there). Return None if no node has
that value.

    root = [6, 3, 9, 1, 4, 8, 12], val = 3  ->  [3, 1, 4]
    root = [6, 3, 9, 1, 4, 8, 12], val = 5  ->  []
    root = [5, 2, 8, None, 4, 7],  val = 8  ->  [8, 7]

Approach (iterative, BST property):
    Every value in the left subtree is smaller and every value in the
    right subtree is greater, so at each node only one side can hold
    val. Walk down from the root:
        - val > node.val  ->  go right
        - val < node.val  ->  go left
        - equal           ->  found, return the node
    If we fall off the tree (node is None), val isn't there.

        Search for 3 in:      6
                             / \
                            3   9
                           / \ / \
                          1  4 8  12

        node  compare  action
        6     3 < 6    go left
        3     3 == 3   return node 3

Time:  O(h) — one node per level; h is the tree's height. That's
       O(log n) for a balanced tree, but O(n) for a skewed one (which
       is basically a linked list).
Space: O(1) — only the current node pointer is stored.

Gotchas:
    - Return the node itself, not True/False or node.val.
    - Empty tree: the loop never runs and None is returned.
    - Only one subtree is ever explored. Don't search both sides,
      since that throws away the BST property and costs O(n).

Alternatives:
    - Recursion (search_bst_recursive below) — O(h) time, O(h) space
      for the call stack.
"""

from collections import deque


class TreeNode:
    """A node in a binary tree."""

    def __init__(
        self,
        val: int = 0,
        left: "TreeNode | None" = None,
        right: "TreeNode | None" = None,
    ):
        self.val = val
        self.left = left
        self.right = right


def search_bst(root: TreeNode | None, val: int) -> TreeNode | None:
    """
    Iteratively find the node with value val in a BST, or None.

        Input: [6, 3, 9, 1, 4, 8, 12], val = 3  ->  node 3 ([3, 1, 4])
    """
    while root:
        if val > root.val:
            root = root.right
        elif val < root.val:
            root = root.left
        else:
            return root

    return None


def search_bst_recursive(root: TreeNode | None, val: int) -> TreeNode | None:
    """
    Recursively find the node with value val in a BST, or None.

        Input: [6, 3, 9, 1, 4, 8, 12], val = 5  ->  None
    """
    if not root:
        return None

    if val > root.val:
        return search_bst_recursive(root.right, val)
    if val < root.val:
        return search_bst_recursive(root.left, val)
    return root


def from_list(values: list[int | None]) -> TreeNode | None:
    """
    Build a binary tree from a level-order list (None = missing node).

        Input: [5, 2, 8, None, 4]  ->  5 with children 2 (right 4) and 8
    """
    if not values or values[0] is None:
        return None

    root = TreeNode(values[0])
    queue = deque([root])
    i = 1
    while queue and i < len(values):
        node = queue.popleft()
        left = values[i] if i < len(values) else None
        if left is not None:
            node.left = TreeNode(left)
            queue.append(node.left)
        i += 1
        right = values[i] if i < len(values) else None
        if right is not None:
            node.right = TreeNode(right)
            queue.append(node.right)
        i += 1
    return root


def to_list(root: TreeNode | None) -> list[int | None]:
    """
    Convert a binary tree to a level-order list, trimming trailing Nones.

        Input: 8 with left child 7  ->  [8, 7]
    """
    values: list[int | None] = []
    queue = deque([root])
    while queue:
        node = queue.popleft()
        if node:
            values.append(node.val)
            queue.append(node.left)
            queue.append(node.right)
        else:
            values.append(None)
    while values and values[-1] is None:
        values.pop()
    return values


if __name__ == "__main__":
    for search in (search_bst, search_bst_recursive):
        tree = from_list([6, 3, 9, 1, 4, 8, 12])
        assert to_list(search(tree, 3)) == [3, 1, 4]
        assert search(tree, 5) is None
        assert to_list(search(from_list([5, 2, 8, None, 4, 7]), 8)) == [8, 7]
        assert search(None, 1) is None
    print("All tests passed")
