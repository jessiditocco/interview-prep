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
```

| Concept | Remember |
|---|---|
| BST rule | Left subtree < node < right subtree, at **every** node |
| Validity trap | Check against all ancestors, not just the parent |
| Search | Go right if bigger, left if smaller |
| Time | O(h): O(log n) balanced, O(n) skewed |
| Space (recursive) | O(h) call stack |
| vs. sorted array | Same search speed, but O(log n) insert and delete instead of O(n) |
