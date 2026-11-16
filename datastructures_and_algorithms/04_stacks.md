# Stacks

A **stack** is a list where you can only add or remove items at **one end**, called the **top**. Think of a stack of plates: you put plates on top and take them off the top.

This is called **LIFO**: **L**ast **I**n, **F**irst **O**ut. The last item you pushed is the first one you pop.

> Stacks are usually built on a dynamic array. See [03 — Arrays](03_arrays.md).

## Operations

| Operation | What it does | Cost |
|---|---|---|
| **push(x)** | Add `x` to the top | `O(1)` amortized |
| **pop()** | Remove and return the top item | `O(1)` |
| **peek()** / top | Look at the top item without removing it | `O(1)` |
| **is_empty()** | Check if there's anything in it | `O(1)` |
| Search for a value | Not what stacks are for; you'd have to scan | `O(n)` |

```
push(1)   push(2)   push(3)   pop() → 3   peek() → 2

                      [3]  ← top
            [2]       [2]       [2]  ← top    [2]  ← top
  [1]       [1]       [1]       [1]           [1]
```

## Why a dynamic array works

All the action happens at one end. If the **top of the stack is the end of the array**, then:

- push = append to the end → `O(1)` amortized (sometimes it resizes)
- pop = remove from the end → `O(1)`, nothing shifts

Never use the **start** of the array as the top. Adding or removing at index 0 shifts every item, which is `O(n)`.

## Building one

```python
class Stack:
    """A LIFO stack backed by a Python list."""

    def __init__(self) -> None:
        self.items: list[int] = []

    def push(self, x: int) -> None:
        """Add x to the top."""
        self.items.append(x)

    def pop(self) -> int:
        """Remove and return the top item."""
        return self.items.pop()

    def peek(self) -> int:
        """Return the top item without removing it."""
        return self.items[-1]

    def is_empty(self) -> bool:
        """Return True if the stack has no items."""
        return len(self.items) == 0
```

## In Python, just use a `list`

In interviews you don't need a `Stack` class. A plain `list` already does everything:

| Stack operation | Python |
|---|---|
| push | `stack.append(x)` |
| pop | `stack.pop()` |
| peek | `stack[-1]` |
| is empty | `not stack` |
| size | `len(stack)` |

```python
stack = []
stack.append(1)   # [1]
stack.append(2)   # [1, 2]
stack[-1]         # 2   (peek)
stack.pop()       # 2   → [1]
if not stack:     # check before popping or peeking
    ...
```

## When to reach for a stack

Use one when you need to **remember things and come back to the most recent one first**.

| Clue in the problem | Example |
|---|---|
| Matching pairs, nesting | Valid parentheses `({[]})` |
| "Undo" or "go back" | Browser back button, text editor undo |
| Evaluate an expression | Reverse Polish notation `["2", "1", "+", "3", "*"]` |
| Reverse something | Push everything, then pop it all |
| Track a running min/max as you push/pop | Min Stack |
| "Next greater / smaller element" | Daily Temperatures (monotonic stack) |
| Recursion done by hand | Iterative DFS |

### Example: valid parentheses

Every closing bracket must match the **most recent** unmatched opening bracket, which is exactly what the top of a stack holds.

```python
def is_valid(s: str) -> bool:
    # Map each closer to the opener it needs.
    pairs = {")": "(", "]": "[", "}": "{"}
    stack = []
    for ch in s:
        if ch in pairs:
            # Closer: the top must be its matching opener.
            if not stack or stack[-1] != pairs[ch]:
                return False
            stack.pop()
        else:
            stack.append(ch)
    # Anything left over was never closed.
    return not stack
# Time: O(n)   Space: O(n)
```

```
s = "([])"

read (  → push         stack: (
read [  → push         stack: ( [
read ]  → top is [ ✓   stack: (
read )  → top is ( ✓   stack: (empty)
end: stack empty → valid
```

## Gotchas

- **Popping or peeking an empty stack** raises `IndexError`. Check `if stack:` first.
- **Leftover items at the end** often mean the answer is "no" (e.g. an unclosed `(`).
- **Top = end of the list.** Using `insert(0, x)` / `pop(0)` makes every operation `O(n)`.
- **Stack vs. queue:** a stack is LIFO (last in, first out). A queue is FIFO (first in, first out). For a queue, use `collections.deque`.
- **Recursion uses a stack too** (the call stack). Very deep recursion can hit Python's recursion limit (about 1000), so an explicit stack is sometimes safer.

## Cheat sheet

- Stack = LIFO. Only touch the top.
- push, pop and peek are all `O(1)` (push is amortized because the array sometimes resizes).
- In Python: `append` to push, `pop()` to pop, `[-1]` to peek, `not stack` for empty.
- Reach for a stack for matching pairs, undo, expression evaluation, and "most recent first" problems.
- NeetCode problems: *Baseball Game*, *Valid Parentheses*, *Min Stack*, *Evaluate Reverse Polish Notation*, *Daily Temperatures*.
