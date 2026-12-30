r"""
Problem: Insert into a Binary Search Tree
Link: https://neetcode.io/problems/insert-into-a-binary-search-tree/question

Given the root of a BST and a value val, insert val into the tree and
return the root. val is guaranteed not to already be in the tree. Any
valid BST is accepted, since there can be several ways to insert.

    root = [5, 3, 9, 1, 4], val = 6  ->  [5, 3, 9, 1, 4, 6]
    root = [5, 3, 6, None, 4, None, 10, None, None, 7], val = 9
        ->  [5, 3, 6, None, 4, None, 10, None, None, 7, None, None, 9]

Approach 1 (recursive, add as a leaf):
    Search down the tree like a normal BST search until we hit an empty
    spot (None), then put the new node there.
        - node is None    ->  return TreeNode(val); this is the spot
        - val > node.val  ->  insert into the right subtree
        - val < node.val  ->  insert into the left subtree
    The recursive result is assigned back to node.left / node.right.
    When the call reaches None it returns the new node, and the
    parent's assignment links it in. Every other node returns itself,
    so those assignments leave the tree unchanged.

        Insert 6 into:      5
                           / \
                          3   9
                         / \  /
                        1  4 6   <- new leaf

        node  compare  action
        5     6 > 5    go right
        9     6 < 9    go left
        None  -        return TreeNode(6), becomes 9's left child

Approach 2 (iterative, walk to the parent then attach):
    Same search, but with a curr pointer instead of recursion. At each
    node, check whether the child we'd move to is empty:
        - empty   ->  attach TreeNode(val) there and return root
        - not     ->  move curr down to that child and keep going
    Better space than recursion: no call stack, just one pointer.

Time:  O(h) — both approaches visit one node per level; h is the
       tree's height. That's O(log n) for a balanced tree, but O(n)
       for a skewed one.
Space: O(h) recursive (call stack), O(1) iterative (one pointer).

Gotchas:
    - Empty tree: return the new node as the root.
    - Return the root, not the new node. Every call returns the node
      it was given (except the None case).
    - Use `root is None` or `not root`, not `root == None`.
    - Iterative: the empty-tree check must return early, since there's
      no parent to attach the new node to.
    - Iterative: attach to the child pointer (curr.left / curr.right)
      before moving; once curr is None you've lost the parent.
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


def insert_into_bst(root: TreeNode | None, val: int) -> TreeNode:
    """
    Insert val into a BST as a new leaf and return the root.

        Input: [5, 3, 9, 1, 4], val = 6  ->  [5, 3, 9, 1, 4, 6]
    """
    if not root:
        return TreeNode(val)

    if val > root.val:
        root.right = insert_into_bst(root.right, val)
    elif val < root.val:
        root.left = insert_into_bst(root.left, val)
    return root


def insert_into_bst_iterative(root: TreeNode | None, val: int) -> TreeNode:
    """
    Insert val into a BST as a new leaf, iteratively, and return the root.

        Input: [5, 3, 9, 1, 4], val = 6  ->  [5, 3, 9, 1, 4, 6]
    """
    if not root:
        return TreeNode(val)

    curr = root
    while True:
        if val > curr.val:
            if not curr.right:
                curr.right = TreeNode(val)
                return root
            curr = curr.right
        else:
            if not curr.left:
                curr.left = TreeNode(val)
                return root
            curr = curr.left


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
    for insert in (insert_into_bst, insert_into_bst_iterative):
        tree = from_list([5, 3, 9, 1, 4])
        assert to_list(insert(tree, 6)) == [5, 3, 9, 1, 4, 6]

        tree = from_list([5, 3, 6, None, 4, None, 10, None, None, 7])
        assert to_list(insert(tree, 9)) == [
            5,
            3,
            6,
            None,
            4,
            None,
            10,
            None,
            None,
            7,
            None,
            None,
            9,
        ]

        assert to_list(insert(None, 1)) == [1]
    print("All tests passed")
