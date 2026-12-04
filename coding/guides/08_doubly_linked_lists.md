# Doubly Linked Lists

A **doubly linked list** is a linked list where each node points **both ways**: to the next node *and* to the previous one. You can walk it forward or backward, and you can delete a node using only a reference to that node.

> Builds on [07 — Linked Lists](07_linked_lists.md). If "singly linked list" is new, start there.

## The `ListNode`

Each node now has three attributes:

| Attribute | What it holds |
|---|---|
| `val` | The node's value |
| `next` | The next node, or `None` if it's the last one |
| `prev` | The previous node, or `None` if it's the first one |

```
      ListNode
┌──────┬───────┬──────┐
│ prev │  val  │ next │
└──────┴───────┴──────┘
```

```python
class ListNode:
    def __init__(self, val):
        self.val = val
        self.next = None
        self.prev = None
```

## Building one from scratch

Connect each pair of neighbors in **both directions**.

```python
node1 = ListNode("red")
node2 = ListNode("blue")
node3 = ListNode("green")

node1.next = node2
node2.prev = node1

node2.next = node3
node3.prev = node2
```

```
        head                          tail
         ↓                             ↓
None ← [red] ⇄ [blue] ⇄ [green] → None
```

- `head.prev` is `None` and `tail.next` is `None`.
- For every pair of neighbors `a ⇄ b`: `a.next is b` **and** `b.prev is a`. Keep this true after every change.

## Traversal

Forward from the head, or **backward from the tail**. Backward traversal is something a singly linked list can't do.

```python
# Forward
cur = head
while cur:
    print(cur.val)
    cur = cur.next

# Backward
cur = tail
while cur:
    print(cur.val)
    cur = cur.prev
```

Both are `O(n)`.

## Inserting

The rule: **set the new node's pointers first, then point the neighbors at it.** That way you never lose a reference you still need.

### Append at the tail

```python
new_node = ListNode("purple")
new_node.prev = tail   # 1. new node points back to old tail
tail.next = new_node   # 2. old tail points forward to new node
tail = new_node        # 3. move tail
```

### Prepend at the head

```python
new_node = ListNode("pink")
new_node.next = head   # 1. new node points forward to old head
head.prev = new_node   # 2. old head points back to new node
head = new_node        # 3. move head
```

### Insert after a node `a` (in the middle)

Four pointers change: two on the new node, one on each neighbor.

```python
b = a.next
new_node.prev = a      # 1
new_node.next = b      # 2
a.next = new_node      # 3
b.prev = new_node      # 4
```

```
Before:  [a] ⇄ [b]

After:   [a] ⇄ [new] ⇄ [b]
```

All of these are `O(1)` if you already have the node reference.

## Deleting

The big win: **you only need a reference to the node itself.** With a singly linked list, you need the node *before* it, which often means an `O(n)` walk to find it.

Delete `node`:

```python
node.prev.next = node.next   # left neighbor skips over node
node.next.prev = node.prev   # right neighbor skips back over node
```

```
Before:  [red] ⇄ [blue] ⇄ [green]

After:   [red] ⇄ [green]
                 [blue]   (nothing points here anymore)
```

> **Careful:** if `node` is the head, `node.prev` is `None`, and if it's the tail, `node.next` is `None`. Either line then crashes. You have to special-case the ends **or** use dummy nodes (next section).

With the edge cases handled by hand:

```python
# Method on a list class that tracks self.head and self.tail
def remove(self, node):
    if node.prev:
        node.prev.next = node.next
    else:
        self.head = node.next     # deleting the head
    if node.next:
        node.next.prev = node.prev
    else:
        self.tail = node.prev     # deleting the tail
```

## Dummy (sentinel) nodes: the trick that removes edge cases

Put a fake node at each end that holds no real data. Real nodes always sit **between** them, so every real node has a non-`None` `prev` and `next`, and the special cases disappear.

```
[dummy head] ⇄ [red] ⇄ [blue] ⇄ [green] ⇄ [dummy tail]
```

```python
class DoublyLinkedList:
    def __init__(self):
        self.head = ListNode(None)   # dummy
        self.tail = ListNode(None)   # dummy
        self.head.next = self.tail
        self.tail.prev = self.head

    def insert_before(self, node, new_node):
        """Insert new_node right before node."""
        prev = node.prev
        new_node.prev = prev
        new_node.next = node
        prev.next = new_node
        node.prev = new_node

    def append(self, new_node):
        self.insert_before(self.tail, new_node)

    def prepend(self, new_node):
        self.insert_before(self.head.next, new_node)

    def remove(self, node):
        node.prev.next = node.next
        node.next.prev = node.prev

    def is_empty(self):
        return self.head.next is self.tail
```

| | Without dummies | With dummies |
|---|---|---|
| Empty list | `head = tail = None` | `head.next is tail` |
| Delete head / tail | Special case | Same code as any node |
| Insert into empty list | Special case | Same code as any node |
| Real first / last node | `head` / `tail` | `head.next` / `tail.prev` |

> Use dummy nodes in interviews. They cost two extra nodes and save you from most `None` bugs.

## Where it shows up: LRU cache

The classic doubly linked list interview problem is the **LRU (Least Recently Used) cache**: `get` and `put` in `O(1)`.

| Piece | Job |
|---|---|
| **Hash map** `key → node` | Find any node in `O(1)` |
| **Doubly linked list** | Keep usage order: most recent at one end, least recent at the other |

- On `get` / `put`: `remove(node)` then `append(node)` to mark it most recent. Both are `O(1)` because you have the node from the map and don't need its predecessor.
- When over capacity: evict `head.next` (least recent) and delete its key from the map. Store the key in the node so you can do this.

This only works because a doubly linked list can delete a node in `O(1)` given just that node.

Python's `collections.OrderedDict` is built the same way (a hash map plus a doubly linked list), and `collections.deque` is a doubly linked list of blocks.

## Time complexity

| Operation | Singly | Doubly |
|---|---|---|
| Access the i-th node | `O(n)` | `O(n)` (can start from whichever end is closer) |
| Search for a value | `O(n)` | `O(n)` |
| Insert after a known node | `O(1)` | `O(1)` |
| Insert before a known node | `O(n)` (need the previous node) | `O(1)` |
| Delete a known node | `O(n)` (need the previous node) | `O(1)` |
| Append / prepend | `O(1)` with `head` and `tail` | `O(1)` |
| Delete the tail | `O(n)` (need the node before tail) | `O(1)` via `tail.prev` |
| Traverse backward | Not possible | `O(n)` |

## Singly vs. doubly

| | Singly | Doubly |
|---|---|---|
| Pointers per node | 1 (`next`) | 2 (`next`, `prev`) |
| Memory | Less | One extra pointer per node |
| Pointer updates per insert/delete | Fewer, so fewer bugs | Twice as many to keep in sync |
| Best for | Stacks, simple forward-only problems | LRU cache, deques, browser history, undo/redo |

## Gotchas

- **Update both directions.** Forgetting `b.prev = new_node` (or the matching `next`) leaves the list consistent going forward but broken going backward. These bugs are hard to spot.
- **Order matters when inserting.** Set the new node's pointers first, then the neighbors'. If you overwrite `a.next` first, you lose your reference to `b`.
- **Ends are `None`.** `node.prev.next` crashes on the head and `node.next.prev` crashes on the tail. Use dummy nodes or check for `None`.
- **Update `head` / `tail`** when you insert or delete at the ends (not needed with dummies, since they never move).
- **Don't return or count dummy nodes.** The real data is `head.next` through `tail.prev`.
- **LRU cache:** store the key in the node, or you can't remove the evicted entry from the hash map.

## Cheat sheet

- Each node has `val`, `next`, and `prev`. For neighbors `a ⇄ b`: `a.next is b` and `b.prev is a`.
- Traverse forward with `cur.next` or backward from `tail` with `cur.prev`, which is `O(n)`.
- Insert `new` between `a` and `b`: set `new.prev = a`, `new.next = b`, then `a.next = new`, `b.prev = new`, which is `O(1)`.
- Delete `node`: `node.prev.next = node.next` and `node.next.prev = node.prev`, which is `O(1)` with **no predecessor search**.
- Use **dummy head and tail nodes** to remove all the empty-list and end-of-list special cases.
- Hash map + doubly linked list = **LRU cache** with `O(1)` `get` and `put`.
