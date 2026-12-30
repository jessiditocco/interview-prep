# Tree Maps and Tree Sets

A **set** stores unique keys. A **map** stores unique keys, each paired with a value. Both can be built on a **binary search tree**. When they are, they're called a **tree set** and a **tree map**, and they keep their keys **sorted**.

> **The idea:** a BST already supports fast search, insert and delete and keeps everything in order. A set is just a BST of keys. A map is a BST where each node also carries a value.

> Builds on [05 — Hash Tables](05_hash_tables.md), [10 — Binary Search Trees](10_trees__binary_search_tree.md) and [11 — Depth-First Search](11_trees__depth_first_search.md).

## Set vs. map

| | Stores | Example |
|---|---|---|
| **Set** | Unique keys only | `{"alice", "bob", "carol"}` |
| **Map** | Unique keys → values | `{"alice": 31, "bob": 25, "carol": 40}` |

As a BST, a map node looks like this. The tree is ordered by **key**; the value just comes along for the ride.

```python
class TreeNode:
    def __init__(self, key, val):
        self.key = key
        self.val = val
        self.left = None
        self.right = None
```

```
Tree map (ordered by name)

          ("bob", 25)
          /          \
 ("alice", 31)   ("carol", 40)
```

## Operations

All of these are the BST operations from guide 10, comparing on `key`.

| Operation | How | Time (balanced) |
|---|---|---|
| Lookup `get(key)` | BST search | O(log n) |
| Insert / update `put(key, val)` | BST insert; if the key exists, overwrite its value | O(log n) |
| Delete `remove(key)` | BST remove | O(log n) |
| Iterate in sorted order | **Inorder** DFS | O(n) |
| Min / max key | Left-most / right-most node | O(log n) |

- **Sorted iteration** comes for free: inorder traversal of a BST visits keys smallest to largest.

```python
def sorted_keys(root: TreeNode | None) -> list:
    result = []

    def inorder(node):
        if not node:
            return
        inorder(node.left)
        result.append(node.key)
        inorder(node.right)

    inorder(root)
    return result
```

- ⚠️ These times assume a **balanced** tree. Real libraries use self-balancing trees (red-black, AVL) so the height stays O(log n). A plain BST can degrade to O(n) if keys are inserted in sorted order.

## Tree map vs. hash map

The other way to build a map or set is a hash table (Python's `dict` and `set`).

| | Hash map / set | Tree map / set |
|---|---|---|
| Lookup / insert / delete | **O(1)** average | O(log n) |
| Keys kept sorted? | ❌ No | ✅ Yes |
| Iterate in sorted order | O(n log n) (sort first) | **O(n)** |
| Min / max, next bigger / smaller key | O(n) scan | **O(log n)** |
| Key requirement | Hashable | Comparable (`<`) |

**Rule of thumb:** use a hash map by default. Use a tree map when you need the keys **in order**: sorted output, smallest / largest key, or "the closest key above or below x".

## In each language

| Language | Tree map | Tree set |
|---|---|---|
| Java | `TreeMap` | `TreeSet` |
| C++ | `std::map` | `std::set` |
| Python | ❌ none built in | ❌ none built in |

Python's `dict` and `set` are **hash-based**. (A `dict` remembers *insertion* order, which is not the same as sorted order.) For a sorted map in Python, use the third-party `sortedcontainers` library, which is available on LeetCode:

```python
from sortedcontainers import SortedDict, SortedSet

ages = SortedDict({"carol": 40, "alice": 31})
ages["bob"] = 25
list(ages.keys())         # ['alice', 'bob', 'carol'] — always sorted
ages.peekitem(0)          # ('alice', 31) — smallest key
ages.peekitem(-1)         # ('carol', 40) — largest key

nums = SortedSet([5, 1, 9])
nums.add(3)
list(nums)                # [1, 3, 5, 9]
nums.bisect_left(4)       # 2 — index where 4 would go (next bigger is 5)
```

If you can't use a library, common workarounds are: sort the keys of a `dict` when you need them (`sorted(d)`), or use a `heapq` if you only ever need the min (or max).

## Cheat sheet

| Concept | Remember |
|---|---|
| Set | Unique keys |
| Map | Unique keys → values |
| Tree map / set | Built on a (self-balancing) BST, ordered by key |
| Operations | Get / put / remove are BST search / insert / remove: O(log n) |
| Sorted iteration | Inorder traversal: O(n) |
| Min / max | Left-most / right-most node |
| vs. hash map | Hash: O(1) but unordered. Tree: O(log n) but sorted |
| When to use | You need keys in order, min / max, or closest key |
| Python | `dict` / `set` are hash-based; use `sortedcontainers.SortedDict` / `SortedSet` |
| Java / C++ | `TreeMap` / `TreeSet`, `std::map` / `std::set` |
