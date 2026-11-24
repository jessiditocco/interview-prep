# Linked Lists

A **linked list** stores items in order, like an array. The difference is how it stores them: instead of one block of memory, it's a chain of separate objects called **nodes**, and each node points to the next one.

> Compare with [03 — Arrays](03_arrays.md), which store items side by side in memory.

## The `ListNode`

Each node has two attributes:

| Attribute | What it holds |
|---|---|
| `val` | The node's value (an int, a string, etc.) |
| `next` | A reference to the next node, or `None` if it's the last one |

```
 ListNode
┌───────┬──────┐
│  val  │ next ─┼──→ (next node)
└───────┴──────┘
```

```python
class ListNode:
    def __init__(self, val):
        self.val = val
        self.next = None
```

## Building a linked list from scratch

Create the nodes, then connect them with their `next` pointers. Only the **last** node's `next` stays `None`.

```python
node1 = ListNode("red")
node2 = ListNode("blue")
node3 = ListNode("green")

node1.next = node2
node2.next = node3
node3.next = None   # already None by default; it marks the end
```

```
head                         tail
 ↓                            ↓
[red] ──→ [blue] ──→ [green] ──→ None
```

### Where the nodes live in memory

Array items sit next to each other in memory. Linked list nodes **don't**. Each node can be anywhere, and the `next` pointer stores the address of the next one. That's fine, because you always find the next node by following the pointer, not by computing an index.

```
Memory (addresses made up)

0x10  [red   | next=0x48]
 ...
0x48  [blue  | next=0x20]   ← nodes are scattered,
 ...                           pointers hold them together
0x20  [green | next=None]
```

This is why linked lists **can't do `list[i]`**: to reach the i-th node you have to walk there from the start.

## Head and tail

- **head** points to the first node. It's your way into the list.
- **tail** points to the last node. Keeping it lets you append in `O(1)`.
- With only one node, `head` and `tail` point to the **same** node.

## Traversal

Start at the head and follow `next` until you hit `None`.

```python
cur = head
while cur:
    print(cur.val)
    cur = cur.next
```

| Step | What happens |
|---|---|
| `cur = head` | Start at the first node |
| `while cur:` | Keep going until `cur` is `None` (the end) |
| `cur = cur.next` | Move to the next node |

Time: `O(n)`, where n is the number of nodes.

## Circular linked list

If the last node points back to the first node instead of `None`, the list is **circular**:

```
[red] ──→ [blue] ──→ [green]
  ↑                     │
  └─────────────────────┘
```

The traversal loop above would **never end**, since `cur` never becomes `None`.

## Appending (insert at the tail)

Inserting is `O(1)` because nothing shifts. You only change a couple of pointers. With a `tail` pointer, appending to the end is two lines:

```python
new_node = ListNode("purple")
tail.next = new_node   # 1. old tail points to the new node
tail = new_node        # 2. move tail to the new node
```

```
Before:  [red] → [blue] → [green] → None
                            ↑ tail

Step 1:  [red] → [blue] → [green] → [purple] → None
                            ↑ tail

Step 2:  [red] → [blue] → [green] → [purple] → None
                                       ↑ tail
```

> **The `O(1)` catch:** this assumes you already have a reference to the node where you're inserting (here, `tail`). If you first have to walk the list to find that spot, it's `O(n)`.

## Deleting

To delete a node, make the node **before** it skip over it. That's one pointer change, so `O(1)`.

Delete `blue` (the node after `head`):

```python
head.next = head.next.next
```

`head.next` is `blue`, so `head.next.next` is `green`. Now `red` points straight to `green`.

```
Before:  [red] ──→ [blue] ──→ [green] → None

After:   [red] ─────────────→ [green] → None
                   [blue]   (nothing points here anymore)
```

In general, to delete the node after `prev`:

```python
prev.next = prev.next.next
```

Nothing points to `blue` anymore, so Python's garbage collector frees it. (In C you'd have to `free` it yourself.)

> **Same catch as inserting:** it's `O(1)` only if you already have a reference to the node *before* the one you're deleting. Finding it first is `O(n)`.

## Time complexity

| Operation | Cost | Note |
|---|---|---|
| Access the i-th node | `O(n)` | No indexing; walk from the head |
| Search for a value | `O(n)` | Check nodes one by one |
| Insert | `O(1)`* | *If you already have a reference to the spot |
| Delete | `O(1)`* | *If you already have a reference to the node before it |
| Append at tail | `O(1)` | If you keep a `tail` pointer |

## Linked list vs. array

| | Array | Linked list |
|---|---|---|
| Memory | One contiguous block | Nodes scattered, linked by pointers |
| Access `[i]` | `O(1)` | `O(n)` |
| Insert / delete in the middle | `O(n)` (shift items) | `O(1)`* (change pointers) |
| Append at end | `O(1)` amortized | `O(1)` with a tail pointer |

## Gotchas

- **Check for `None` before following `next`.** `cur.next.next` crashes with `AttributeError` if `cur.next` is `None`.
- **Don't lose the head.** Traverse with a separate `cur` variable. If you move `head` itself, you can't get back to the start.
- **Update `tail` when you append** (and when you delete the last node), or it points at the wrong node.
- **One-node and empty lists** are the usual edge cases. With one node, `head` and `tail` are the same node.
- **Circular lists loop forever** with a plain `while cur:` traversal.

## Cheat sheet

- A linked list is a chain of `ListNode`s, each with `val` and `next`. The last node's `next` is `None`.
- `head` = first node, `tail` = last node.
- Traverse: `cur = head` then `while cur: cur = cur.next`, which is `O(n)`.
- Append: `tail.next = new` then `tail = new`, which is `O(1)`.
- Delete the node after `prev`: `prev.next = prev.next.next`, which is `O(1)`.
- Access and search are `O(n)`. Insert and delete are `O(1)` only if you already have a reference to the right node.
