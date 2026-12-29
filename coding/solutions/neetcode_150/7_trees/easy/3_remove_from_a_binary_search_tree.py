r"""
Problem: Delete Node in a BST
Link: https://neetcode.io/problems/delete-node-in-a-bst/question

Given the root of a BST and a key, delete the node with that key (if
present) and return the root, which may have changed. Any valid BST is
accepted, since there can be several ways to delete.

    root = [5, 3, 9, 1, 4], key = 3  ->  [5, 4, 9, 1]
    root = [5, 3, 6, None, 4, None, 10, None, None, 7], key = 3
        ->  [5, 4, 6, None, None, None, 10, 7]

Approach (recursive, search then delete):
    Search for the node first:
        - node is None    ->  key isn't in the tree, return None
        - key > node.val  ->  delete from the right subtree
        - key < node.val  ->  delete from the left subtree
        - key == node.val ->  found it, delete based on its children:
            - 0 or 1 child: return the non-null child (or None) so the
              parent sets its left/right pointer to it.
            - 2 children: copy the minimum of the right subtree (the
              in-order successor) into this node, then delete that
              successor from the right subtree.
    The recursive result is assigned back to node.left / node.right,
    which relinks the tree after a deletion.

        Delete 3 (two children) from:      5
                                          / \
                                         3   9
                                        / \
                                       1   4

        min of 3's right subtree = 4  ->  copy 4 into node 3, then
        delete the old 4 (a leaf):         5
                                          / \
                                         4   9
                                        /
                                       1

Time:  O(h) — one trip down to the key, plus at most one more trip
       down its right subtree for the successor. h is O(log n) for a
       balanced tree, but O(n) for a skewed one.
Space: O(h) — recursion call stack.

Gotchas:
    - Key not in the tree: the search falls off at None and nothing
      changes.
    - Deleting the root can change the root, so the caller must use
      the return value: root = delete_node(root, key).
    - The successor isn't always a leaf. It has no left child (it's
      the left-most node), but it can have a right child. Deleting it
      is still the easy 0/1-child case.
    - Only one subtree is ever explored, never both.

Alternatives:
    - Use the in-order predecessor (max of the left subtree) instead
      of the successor — same complexity.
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


def find_minimum(node: TreeNode) -> TreeNode:
    """
    Return the left-most (smallest) node in a non-empty BST.

        Input: [4, 2, 6, 1]  ->  node 1
    """
    curr = node
    while curr.left:
        curr = curr.left
    return curr


def delete_node(root: TreeNode | None, key: int) -> TreeNode | None:
    """
    Delete the node with value key from a BST and return the root.

        Input: [5, 3, 9, 1, 4], key = 3  ->  [5, 4, 9, 1]
    """
    if root is None:
        return None

    if key > root.val:
        root.right = delete_node(root.right, key)
    elif key < root.val:
        root.left = delete_node(root.left, key)
    else:
        if not root.right:
            return root.left
        elif not root.left:
            return root.right
        else:
            min_node = find_minimum(root.right)
            root.val = min_node.val
            root.right = delete_node(root.right, min_node.val)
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
    # Two children: replaced by its successor (4).
    tree = from_list([5, 3, 9, 1, 4])
    assert to_list(delete_node(tree, 3)) == [5, 4, 9, 1]

    # One child: 3 is replaced by its only child (4).
    tree = from_list([5, 3, 6, None, 4, None, 10, None, None, 7])
    assert to_list(delete_node(tree, 3)) == [5, 4, 6, None, None, None, 10, 7]

    # Delete the root; its successor (6) has a right child, not a leaf.
    tree = from_list([5, 3, 6, None, 4, None, 10, None, None, 7])
    assert to_list(delete_node(tree, 5)) == [6, 3, 10, None, 4, 7]

    # Key not in the tree, and deleting the only node.
    tree = from_list([5, 3, 9, 1, 4])
    assert to_list(delete_node(tree, 100)) == [5, 3, 9, 1, 4]
    assert delete_node(from_list([1]), 1) is None
    print("All tests passed")
