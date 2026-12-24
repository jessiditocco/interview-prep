# Binary Search Trees

A **binary search tree (BST)** is a binary tree with one extra rule that keeps it **sorted**:

> For **every** node: all values in its **left** subtree are **smaller**, and all values in its **right** subtree are **greater**.

> Builds on [09 — Binary Trees](09_trees__binary_tree.md) and [06 — Binary Search](06_binary_search.md).

## The BST property

The rule is **recursive**: it applies to every node, not just the root. That's what makes a BST behave like a sorted array.

```
  Valid BST                Not a BST
      4                        4
     / \                      / \
    2   6                    2   6
   / \   \                  / \
  1   3   7                1   5   ← 5 > 4, but it's in 4's LEFT subtree
```

The right-hand tree is a trap: `5 > 2`, so it looks fine next to its parent. But it sits in `4`'s left subtree, so it breaks the rule. **Compare against every ancestor, not just the parent.**

## Why use a BST?

| Operation | Sorted array | BST (balanced) |
|---|---|---|
| Search | O(log n) (binary search) | O(log n) |
| Insert | O(n) (shift elements) | O(log n) |
| Delete | O(n) (shift elements) | O(log n) |

BSTs keep sorted-array-speed search **and** make insert and delete fast.

## Search

The idea is the same as binary search: compare with the current node and throw away the half that can't hold the target.

| Compare `target` with `root.val` | Do this |
|---|---|
| `root` is `None` | Return `False` (not found) |
| `target > root.val` | Search the **right** subtree |
| `target < root.val` | Search the **left** subtree |
| `target == root.val` | Return `True` (found) |

```python
def search(root: TreeNode | None, target: int) -> bool:
    if not root:
        return False

    if target > root.val:
        return search(root.right, target)
    elif target < root.val:
        return search(root.left, target)
    else:
        return True
```

- **Base cases:** reaching `None` returns not found, and a matching value returns found.
- **Recursive cases:** go left or right. Whatever the recursive call returns is passed straight back up.

### Walkthrough

Tree `[2, 1, 3, null, null, null, 4]`:

```
        2
       / \
      1   3
           \
            4
```

**Search for 3 (found):**

| Step | Node | Compare | Action |
|---|---|---|---|
| 1 | 2 | 3 > 2 | Go right (skip the left subtree) |
| 2 | 3 | 3 == 3 | Return `True` |

**Search for 0 (not found):**

| Step | Node | Compare | Action |
|---|---|---|---|
| 1 | 2 | 0 < 2 | Go left |
| 2 | 1 | 0 < 1 | Go left |
| 3 | `None` | — | Return `False` |

## Time complexity: depends on the shape

Search costs **O(h)**, where `h` is the tree's height. How big `h` gets depends on the tree's shape:

| Shape | Height | Search |
|---|---|---|
| **Balanced:** left and right subtree heights differ by at most 1 at every node | ~log n | **O(log n)**, since each step discards about half the nodes |
| **Skewed:** every node has only one child, like a linked list | n | **O(n)** |

```
  Balanced (h = 3)          Skewed (h = 4)
        4                   1
       / \                   \
      2   6                   2
     / \ / \                   \
    1  3 5  7                   3
                                 \
                                  4
```

Inserting already-sorted data into a plain BST produces the skewed shape. Self-balancing trees (AVL, red-black) exist to prevent this. Their internals rarely come up in interviews, but you should know why they exist.

**Space:** the recursive version uses O(h) call-stack space, which is O(log n) when balanced and O(n) when skewed.

## Insert

Walk down the tree like a search until you hit an empty spot (`None`), then put the new node there. New values always land as a **leaf**, which is the simplest way to keep the tree sorted.

> There's often more than one valid BST. Inserting `6` into `[4]` could give `4 → right 6` or `6 → left 4`. Both are valid, but adding as a leaf is far easier, so that's what we do.

| Compare `val` with `root.val` | Do this |
|---|---|
| `root` is `None` | Return a **new node**. This is where it gets attached |
| `val > root.val` | Insert into the **right** subtree |
| `val < root.val` | Insert into the **left** subtree |
| `val == root.val` | Do nothing (no duplicates) |

```python
def insert(root: TreeNode | None, val: int) -> TreeNode:
    """Insert val and return the root of the BST."""
    if not root:
        return TreeNode(val)

    if val > root.val:
        root.right = insert(root.right, val)
    elif val < root.val:
        root.left = insert(root.left, val)
    return root
```

- **The key trick:** the recursive result is **assigned back** to `root.left` / `root.right`. When the call reaches `None` it returns the new node, and the parent's assignment links it in.
- On the way back up, every other node just returns **itself**, so those assignments leave the tree unchanged.

### Walkthrough

Start with `[4]`, insert `6`, then insert `5`:

```
  Start      Insert 6      Insert 5
    4           4             4
                 \             \
                  6             6
                               /
                              5
```

| Insert | Path | Result |
|---|---|---|
| 6 | 6 > 4 → right is `None` | 6 becomes 4's right child |
| 5 | 5 > 4 → go right; 5 < 6 → left is `None` | 5 becomes 6's left child |

## Remove

First search for the node. Once found, what you do depends on how many children it has.

| Target node has | Do this |
|---|---|
| **0 children** (leaf) | Return `None`. The parent's pointer becomes `None` |
| **1 child** | Return that **child**. It takes the node's place |
| **2 children** | Copy the **in-order successor's** value into the node, then remove the successor from the right subtree |

**In-order successor** = the **left-most node in the right subtree**, i.e. the smallest value that's bigger than the target. Putting it in the target's spot keeps everything on the left smaller and everything on the right bigger.

```python
def min_value_node(root: TreeNode) -> TreeNode:
    """Return the left-most (smallest) node in the tree."""
    curr = root
    while curr.left:
        curr = curr.left
    return curr


def remove(root: TreeNode | None, val: int) -> TreeNode | None:
    """Remove val and return the root of the BST."""
    if not root:
        return None

    if val > root.val:
        root.right = remove(root.right, val)
    elif val < root.val:
        root.left = remove(root.left, val)
    else:
        if not root.left:
            return root.right
        elif not root.right:
            return root.left
        else:
            min_node = min_value_node(root.right)
            root.val = min_node.val
            root.right = remove(root.right, min_node.val)
    return root
```

- **0 and 1 child share code:** `if not root.left: return root.right` handles both a leaf (returns `None`) and a node with only a right child.
- **2 children:** we don't move nodes around; we just **overwrite the value** and then delete the successor. The successor has no left child (it's the left-most), so removing it is always the easy 0/1-child case.
- Same **assign-back** trick as insert: whatever a call returns replaces that subtree.

### Walkthrough

All three cases on this tree:

```
        4
       / \
      3   6
     /   / \
    2   5   7
```

**Case 1a: remove 2 (leaf).** 3's left pointer becomes `None`.

```
        4
       / \
      3   6
         / \
        5   7
```

**Case 1b: remove 3 (one child) from the original tree.** 3 returns its only child `2`, so 4's left now points to 2.

```
        4
       / \
      2   6
         / \
        5   7
```

**Case 2: remove 6 (two children) from the original tree.**

| Step | What happens |
|---|---|
| 1 | 6 > 4 → go right, find 6 |
| 2 | 6 has two children → successor = left-most node of 6's right subtree, which is `7` (it has no left child) |
| 3 | Copy 7 into the node: it now holds 7 |
| 4 | Remove the old 7 from the right subtree (a leaf) |

```
        4
       / \
      3   7
     /   /
    2   5
```

## Insert and remove complexity

Both are a search down the tree plus O(1) work (insert) or one extra trip down the right subtree (remove), so they're **O(h)**, the same as search.

| | Balanced | Skewed |
|---|---|---|
| Time | O(log n) | O(n) |
| Space (recursive call stack) | O(log n) | O(n) |

## Cheat sheet

```python
def search(root, target):
    if not root:
        return False
    if target > root.val:
        return search(root.right, target)
    if target < root.val:
        return search(root.left, target)
    return True


def insert(root, val):
    if not root:
        return TreeNode(val)
    if val > root.val:
        root.right = insert(root.right, val)
    elif val < root.val:
        root.left = insert(root.left, val)
    return root


def remove(root, val):
    if not root:
        return None
    if val > root.val:
        root.right = remove(root.right, val)
    elif val < root.val:
        root.left = remove(root.left, val)
    else:
        if not root.left:
            return root.right
        if not root.right:
            return root.left
        succ = root.right
        while succ.left:
            succ = succ.left
        root.val = succ.val
        root.right = remove(root.right, succ.val)
    return root
```

| Concept | Remember |
|---|---|
| BST rule | Left subtree < node < right subtree, at **every** node |
| Validity trap | Check against all ancestors, not just the parent |
| Search | Go right if bigger, left if smaller |
| Insert | Search down to `None`, return a new node there; always lands as a leaf |
| Assign-back trick | `root.left = insert(root.left, val)`: the returned subtree relinks the tree |
| Remove, 0/1 child | Return the other child (or `None`) |
| Remove, 2 children | Copy the in-order successor (left-most of right subtree), then remove it |
| Insert / remove time | O(h), same as search |
| Time | O(h): O(log n) balanced, O(n) skewed |
| Space (recursive) | O(h) call stack |
| vs. sorted array | Same search speed, but O(log n) insert and delete instead of O(n) |
