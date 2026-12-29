# Depth-First Search (Trees)

**Depth-first search (DFS)** is a way to visit **every** node in a tree (or graph). It's one of the most common algorithms in coding interviews.

> **The idea:** pick a direction (say left) and keep following pointers as far down as you can until you hit `None`. Then **backtrack** to the parent and go right. Repeat until every node is visited.

As the name says: go as **deep** as possible before you backtrack.

> Builds on [09 — Binary Trees](09_trees__binary_tree.md) and [10 — Binary Search Trees](10_trees__binary_search_tree.md).

## The three traversals

All three visit every node. The only difference is **when** you visit the current node relative to its subtrees. ("Visit" can mean anything: print it, add it to a list, do some work on it.)

| Traversal | Order | Memory hook |
|---|---|---|
| **Inorder** | Left → **Node** → Right | Node is *in* the middle |
| **Preorder** | **Node** → Left → Right | Node comes *pre* (before) children |
| **Postorder** | Left → Right → **Node** | Node comes *post* (after) children |

DFS is most naturally written with **recursion**, but it can also be done iteratively with a **stack** (see below).

## Example tree

All examples below use this BST:

```
        4
       / \
      3   6
     /   / \
    2   5   7
```

| Traversal | Output |
|---|---|
| Inorder | `[2, 3, 4, 5, 6, 7]` |
| Preorder | `[4, 3, 2, 6, 5, 7]` |
| Postorder | `[2, 3, 5, 7, 6, 4]` |

## Inorder traversal

Visit the whole **left** subtree, then the **node**, then the whole **right** subtree.

```python
def inorder(root: TreeNode | None) -> None:
    if not root:
        return
    inorder(root.left)
    print(root.val)
    inorder(root.right)
```

Output: `[2, 3, 4, 5, 6, 7]`, which is **sorted**.

**Why sorted?** Because of the BST property. All smaller values are to the left, so we keep going left and don't hit the base case until we reach the **left-most node**, which is also the **smallest**. We visit it, go back up to visit the parent, then visit the right subtree.

- ⚠️ Inorder only gives sorted output if the tree is a **BST**. On a plain binary tree the order is just "left, node, right".
- Handy trick: an inorder traversal of a BST builds a **sorted array** in O(n).

## Preorder traversal

Visit the **node** first, then the **left** subtree, then the **right** subtree.

```python
def preorder(root: TreeNode | None) -> None:
    if not root:
        return
    print(root.val)
    preorder(root.left)
    preorder(root.right)
```

Output: `[4, 3, 2, 6, 5, 7]`. The root always comes **first**.

## Postorder traversal

Visit the **left** subtree, then the **right** subtree, and the **node** last.

```python
def postorder(root: TreeNode | None) -> None:
    if not root:
        return
    postorder(root.left)
    postorder(root.right)
    print(root.val)
```

Output: `[2, 3, 5, 7, 6, 4]`. The root always comes **last**.

## Spot the pattern

The three functions are identical except for **where the `print` line sits**:

```python
def dfs(root):
    if not root:          # base case: fell off the tree
        return
    # print here  -> preorder
    dfs(root.left)
    # print here  -> inorder
    dfs(root.right)
    # print here  -> postorder
```

## Iterative version (with a stack)

Recursion uses the call stack behind the scenes. You can do the same thing with your own stack. Example: iterative inorder.

```python
def inorder_iterative(root: TreeNode | None) -> list[int]:
    result: list[int] = []
    stack: list[TreeNode] = []
    curr = root

    while curr or stack:
        while curr:               # go as far left as possible
            stack.append(curr)
            curr = curr.left
        curr = stack.pop()        # backtrack to the parent
        result.append(curr.val)   # visit it
        curr = curr.right         # then go right

    return result
```

## Time and space complexity

Same for all three traversals.

| | Complexity | Why |
|---|---|---|
| **Time** | O(n) | Every node is visited exactly once, no matter the tree's shape |
| **Space** | O(h) | The call stack (or your stack) holds at most one node per level |

Where `h` is the height of the tree:

| Tree shape | Height `h` | Space |
|---|---|---|
| Balanced | log n | O(log n) |
| Skewed (basically a linked list) | n | O(n) |

## Cheat sheet

| Concept | Remember |
|---|---|
| DFS idea | Go as deep as possible, then backtrack |
| Base case | `if not root: return` |
| Inorder | Left → Node → Right (sorted for a BST) |
| Preorder | Node → Left → Right (root first) |
| Postorder | Left → Right → Node (root last) |
| Only difference | Where the "visit" line sits relative to the two recursive calls |
| Recursive vs. iterative | Recursion is simplest; iterative uses an explicit stack |
| Time | O(n): every node visited once |
| Space | O(h): O(log n) balanced, O(n) skewed |
