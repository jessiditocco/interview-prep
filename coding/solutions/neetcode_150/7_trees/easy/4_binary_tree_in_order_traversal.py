r"""
Problem: Binary Tree Inorder Traversal
Link: https://neetcode.io/problems/binary-tree-inorder-traversal/question

Given the root of a binary tree, return the inorder traversal of its
node values (left subtree, then node, then right subtree).

    root = [1, 2, 3, 4, 5, 6, 7]  ->  [4, 2, 5, 1, 6, 3, 7]
    root = [1, None, 2, 3]        ->  [1, 3, 2]
    root = []                     ->  []

Approach 1 (recursive):
    A helper DFS appends to a shared output list:
        - node is None  ->  return (fell off the tree)
        - recurse left, append node.val, recurse right
    The append sits between the two recursive calls, which is what
    makes it inorder.

Approach 2 (iterative, explicit stack):
    Do what the call stack does, by hand:
        1. Push nodes while going as far left as possible.
        2. Pop one: that's the next node to visit (append its value).
        3. Move to its right child and repeat.
    Loop while there's a current node OR nodes left on the stack.

        Tree:    1        stack after going left: [1, 2, 4]
                / \       pop 4 -> visit, go right (None)
               2   3      pop 2 -> visit, go right (5) -> push 5
              / \         pop 5 -> visit ... pop 1 -> visit, go to 3
             4   5        output: [4, 2, 5, 1, 3]

Time:  O(n) — every node is pushed / visited exactly once.
Space: O(h) — recursion call stack or explicit stack, not counting the
       output list. h is O(log n) for a balanced tree, but O(n) for a
       skewed one.

Gotchas:
    - Empty tree: both versions return [].
    - Iterative loop condition must be `curr or stack`. Using only
      `stack` never starts (it's empty at first); using only `curr`
      stops as soon as you hit a None right child.
    - Inorder is only sorted when the tree is a BST.

Alternatives:
    - Morris traversal — O(n) time, O(1) space, by temporarily
      threading right pointers back to the inorder successor.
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


def inorder_traversal_recursive(root: TreeNode | None) -> list[int]:
    """
    Return the inorder traversal of a binary tree, recursively.

        Input: [1, None, 2, 3]  ->  [1, 3, 2]
    """
    output: list[int] = []

    def inorder(node: TreeNode | None) -> None:
        """Append node values in left, node, right order to output."""
        if not node:
            return
        inorder(node.left)
        output.append(node.val)
        inorder(node.right)

    inorder(root)
    return output


def inorder_traversal_iterative(root: TreeNode | None) -> list[int]:
    """
    Return the inorder traversal of a binary tree, using a stack.

        Input: [1, None, 2, 3]  ->  [1, 3, 2]
    """
    stack: list[TreeNode] = []
    output: list[int] = []
    curr = root

    while curr or stack:
        while curr:
            stack.append(curr)
            curr = curr.left

        curr = stack.pop()
        output.append(curr.val)
        curr = curr.right

    return output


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


if __name__ == "__main__":
    cases: list[tuple[list[int | None], list[int]]] = [
        ([1, 2, 3, 4, 5, 6, 7], [4, 2, 5, 1, 6, 3, 7]),
        ([1, None, 2, 3], [1, 3, 2]),
        ([], []),
        ([1], [1]),
        ([4, 3, 6, 2, None, 5, 7], [2, 3, 4, 5, 6, 7]),  # BST -> sorted
    ]
    for values, expected in cases:
        assert inorder_traversal_recursive(from_list(values)) == expected
        assert inorder_traversal_iterative(from_list(values)) == expected
    print("All tests passed")
