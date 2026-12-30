# Breadth-First Search (Trees)

**Breadth-first search (BFS)** is the other main way to visit **every** node in a tree (or graph). In trees it's also called **level-order traversal**.

> **The idea:** visit all nodes on level 0 (the root), then all nodes on level 1, then level 2, and so on, going **left to right** across each level.

DFS goes **deep** first. BFS goes **wide** first.

> Builds on [04 — Stacks](04_stacks.md) and [11 — Depth-First Search](11_trees__depth_first_search.md).

## Example tree

Same BST as the DFS guide:

```
        4          ← level 0
       / \
      3   6        ← level 1
     /   / \
    2   5   7      ← level 2
```

| Traversal | Output |
|---|---|
| BFS (level order) | `[4, 3, 6, 2, 5, 7]` |
| BFS grouped by level | `[[4], [3, 6], [2, 5, 7]]` |
| DFS preorder (for comparison) | `[4, 3, 2, 6, 5, 7]` |

## The key tool: a queue

DFS uses a **stack** (or the call stack): last in, first out. BFS uses a **queue**: first in, first out. Nodes are processed in the order they were discovered, which is exactly level by level.

In Python, use `collections.deque`. `popleft()` is O(1). (Don't use `list.pop(0)`: it's O(n) because every element shifts.)

| | DFS | BFS |
|---|---|---|
| Data structure | Stack / recursion | Queue (`deque`) |
| Order | Deep first | Level by level |
| Natural style | Recursive | Iterative |

## BFS: the basic version

1. Put the root in the queue.
2. While the queue isn't empty: pop the front node, visit it, push its children (left, then right).

```python
from collections import deque


def bfs(root: TreeNode | None) -> list[int]:
    if not root:
        return []

    output: list[int] = []
    queue = deque([root])

    while queue:
        node = queue.popleft()
        output.append(node.val)
        if node.left:
            queue.append(node.left)
        if node.right:
            queue.append(node.right)

    return output
```

Walkthrough on the example tree:

| Pop | Visit | Queue after pushing children |
|---|---|---|
| — | — | `[4]` |
| 4 | 4 | `[3, 6]` |
| 3 | 3 | `[6, 2]` |
| 6 | 6 | `[2, 5, 7]` |
| 2 | 2 | `[5, 7]` |
| 5 | 5 | `[7]` |
| 7 | 7 | `[]` |

## BFS level by level (the interview favourite)

Many problems need to know **which level** each node is on (level order lists, right side view, max depth, zigzag...). Trick: at the start of each loop, `len(queue)` is exactly the number of nodes on the current level. Process that many, and you've done one full level.

```python
def level_order(root: TreeNode | None) -> list[list[int]]:
    if not root:
        return []

    levels: list[list[int]] = []
    queue = deque([root])

    while queue:
        level: list[int] = []
        for _ in range(len(queue)):   # only this level's nodes
            node = queue.popleft()
            level.append(node.val)
            if node.left:
                queue.append(node.left)
            if node.right:
                queue.append(node.right)
        levels.append(level)

    return levels
```

- `range(len(queue))` is evaluated **once**, before the loop. Children pushed during the loop belong to the next level and aren't counted.

## Time and space complexity

| | Complexity | Why |
|---|---|---|
| **Time** | O(n) | Every node is added to and removed from the queue once |
| **Space** | O(w) | The queue holds at most one level at a time; `w` is the max width |

| Tree shape | Max width `w` | Space |
|---|---|---|
| Balanced / complete | ~n / 2 (the bottom level) | O(n) |
| Skewed (basically a linked list) | 1 | O(1) |

Note this is the **opposite** of DFS: DFS space is O(h), so it's great for wide, balanced trees and bad for skewed ones. BFS is the reverse.

## When to use BFS vs. DFS

| Use BFS when... | Use DFS when... |
|---|---|
| The problem talks about **levels** or **rows** | You need inorder / preorder / postorder |
| You want the **shortest path** / minimum depth (BFS finds the closest nodes first) | You need to explore whole paths (root-to-leaf sums, path problems) |
| You want the first / last node on each level (e.g. right side view) | A recursive solution is shorter and cleaner |

## Cheat sheet

| Concept | Remember |
|---|---|
| BFS idea | Visit level by level, left to right |
| Data structure | Queue: `collections.deque`, use `popleft()` |
| Loop | Pop front, visit, push left child then right child |
| Empty tree | Return early: `if not root: return []` |
| Level-by-level trick | `for _ in range(len(queue)):` processes exactly one level |
| Shortest path | BFS reaches the closest nodes first |
| Time | O(n): every node enqueued and dequeued once |
| Space | O(w): up to O(n) for a balanced tree, O(1) for a skewed one |
| vs. DFS | DFS = stack, deep first, O(h) space; BFS = queue, wide first, O(w) space |
