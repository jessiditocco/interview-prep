# Binary Trees

A **binary tree** is a set of nodes connected by pointers, like a linked list. The difference is that each node has up to **two** children, a **left** and a **right**, and we draw the pointers going *down* rather than across.

> Builds on [07 — Linked Lists](07_linked_lists.md). A `TreeNode` is basically a `ListNode` with `left`/`right` in place of `next`/`prev`.

## The `TreeNode`

| Attribute | What it holds |
|---|---|
| `val` | The node's value (any data type) |
| `left` | The left child, or `None` |
| `right` | The right child, or `None` |

```
      TreeNode
┌──────┬───────┬───────┐
│ left │  val  │ right │
└──────┴───────┴───────┘
```

```python
class TreeNode:
    def __init__(self, val):
        self.val = val
        self.left = None
        self.right = None
```

## Building one from scratch

```python
root = TreeNode(2)
root.left = TreeNode(1)
root.right = TreeNode(3)
root.right.left = TreeNode(4)
```

```
        2        ← root
       / \
      1   3
         /
        4
```

## Linked list vs. binary tree

| | Linked list | Binary tree |
|---|---|---|
| Pointers per node | `next` (+ `prev` if doubly) | `left`, `right` |
| Shape | Straight line | Branches downward |
| Pointer direction | Can go both ways (doubly) | **Parent → child only** |
| Cycles | Possible | **Never allowed** |
| Starting node | `head` | `root` |

Because there are no cycles, a binary tree is mathematically a **connected, undirected graph with no cycles**. One consequence: every (finite) tree is guaranteed to have at least one **leaf**.

> Graphs get their own guide later.

## Terminology

We'll use this tree for every example below:

```
        2          depth 1
       / \
      1   3        depth 2
         /
        4          depth 3
```

| Term | Meaning | In the example |
|---|---|---|
| **Root** | Top node; has no parent. Every node is reachable from it. | `2` |
| **Leaf** | Node with **no** children. Always on the last level, but can appear on others too. | `1`, `4` |
| **Non-leaf (internal)** | Node with **at least one** child (left *or* right is enough). | `2`, `3` |
| **Children** | A node's left and right nodes. | Children of `2` are `1` and `3` |
| **Parent** | The node directly above. | `3` is the parent of `4` |
| **Ancestor** | Any node on the path *above* a node (parent, grandparent, …). | `2` and `3` are ancestors of `4` |
| **Descendant** | A child, or a child of a descendant (anything *below*). | `1`, `3`, `4` are descendants of `2` |

### Height (measured **down** to the lowest leaf)

The height of a node is the length of the **longest path from that node down to a leaf**. The height of the tree is the height of the root.

There are two conventions, so **clarify which one in interviews**:

| Convention | Single node | Example tree (`2 → 3 → 4`) |
|---|---|---|
| Count **nodes** | 1 | 3 |
| Count **edges** | 0 | 2 |

Edges-height = nodes-height − 1.

Heights of each node (counting nodes):

```
        2  h=3
       / \
 h=1  1   3  h=2
         /
        4  h=1
```

### Depth (measured **up** to the root)

The depth of a node is how many nodes are on the path from the root down to it, **including itself**. The root has depth 1 (or 0 if counting edges).

| Node | Depth |
|---|---|
| `2` | 1 |
| `1`, `3` | 2 |
| `4` | 3 |

> **Height vs. depth:** height looks *down* (to the deepest leaf), depth looks *up* (to the root). The tree's max depth equals its height.

### Handy fact

A tree with `n` nodes has exactly **`n − 1` edges**. Every node except the root has exactly one edge going up to its parent.

## Cheat sheet

```python
class TreeNode:
    def __init__(self, val):
        self.val = val
        self.left = None
        self.right = None


def is_leaf(node: TreeNode) -> bool:
    return node.left is None and node.right is None
```

| Concept | Remember |
|---|---|
| Root | Top, no parent |
| Leaf | No children |
| Ancestor / descendant | Above / below on the same path |
| Height | Longest path **down** to a leaf |
| Depth | Distance **up** to the root |
| Nodes vs. edges | Height/depth differ by 1; ask which convention |
| Edges in a tree | `n − 1` |
| Cycles | Never; pointers only go parent → child |
