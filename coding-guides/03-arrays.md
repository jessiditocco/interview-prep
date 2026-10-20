# Arrays

An **array** is a list of items stored **side by side in memory**. It's the most basic data structure, and lots of others (hash tables, stacks, heaps) are built on top of it.

> See [02 — Memory, Primitives, Numbers & Strings](02-memory-primitives-and-strings.md) for how RAM and memory addresses work.

## Why arrays are fast to index

All items are the same size and stored one after another, so the address of any item can be calculated directly:

```
index:      0     1     2     3
address:  1000  1004  1008  1012     (4-byte ints)
value:    [ 5 ] [ 8 ] [ 2 ] [ 9 ]

address of item i = start + i * item_size
address of item 3 = 1000 + 3 * 4 = 1012
```

No searching is needed, so reading or writing `arr[i]` is `O(1)`.

## Static arrays

A **static array** has a **fixed size** that you pick when you create it. Languages like C and Java use these (`int arr[5]` in C).

- The memory is reserved up front and can't grow.
- If it's full and you need more room, you have to create a bigger array and copy everything over.

### Static array operations

| Operation | Cost | Why |
|---|---|---|
| Read / write `arr[i]` | `O(1)` | Address math |
| Insert / remove at the **end** (if there's room) | `O(1)` | Nothing else moves |
| Insert / remove in the **middle** or at the **start** | `O(n)` | Everything after it has to shift |
| Search for a value (unsorted) | `O(n)` | You have to check each item |
| Search for a value (sorted) | `O(log n)` | Binary search |

### Why inserting in the middle is `O(n)`

```
Insert 7 at index 1:

before:  [5] [8] [2] [9] [ ]
                          ↑ empty slot at the end

shift:   [5] [ ] [8] [2] [9]     8, 2, 9 each move one slot right
insert:  [5] [7] [8] [2] [9]
```

In the worst case (inserting at index 0), every item shifts. Removing works the same way in reverse: everything after the removed item shifts left to close the gap.

## Dynamic arrays

A **dynamic array** grows automatically as you add items. Under the hood it's still a static array, plus some extra logic:

1. Start with some capacity (e.g. room for 4 items).
2. Keep track of **length** (how many items are stored) and **capacity** (how many fit).
3. When `length == capacity` and you add another item:
   - allocate a new, bigger array (usually about 2× the size),
   - copy every item over → `O(n)`,
   - then add the new item.

```
capacity 4, full:  [1] [2] [3] [4]

append(5) → resize to capacity 8 and copy:
                   [1] [2] [3] [4] [5] [ ] [ ] [ ]
```

Resizing is `O(n)`, but it happens rarely. Averaged over many appends, each `append` is **`O(1)` amortized**. See the amortized time section in [01 — Big O Notation](01-big-o-notation.md#amortized-time).

**Python's `list` is a dynamic array.** (CPython grows it by about 12.5% plus a small amount instead of exactly doubling. Any growth by a percentage still gives `O(1)` amortized.)

### Python `list` operations

| Operation | Cost | Notes |
|---|---|---|
| `lst[i]`, `lst[i] = x` | `O(1)` | |
| `len(lst)` | `O(1)` | Length is stored, not counted |
| `lst.append(x)` | `O(1)` amortized | Occasionally resizes |
| `lst.pop()` | `O(1)` | Removes from the end |
| `lst.pop(i)`, `lst.insert(i, x)` | `O(n)` | Shifts everything after `i` |
| `lst.pop(0)`, `lst.insert(0, x)` | `O(n)` | Worst case: shifts everything. Use `collections.deque` instead |
| `x in lst`, `lst.index(x)`, `lst.remove(x)` | `O(n)` | Linear scan |
| `lst[a:b]` | `O(b - a)` | Makes a copy |
| `lst + other` | `O(n + m)` | Makes a new list |
| `lst.sort()`, `sorted(lst)` | `O(n log n)` | `sorted` returns a new list |
| `lst.reverse()` | `O(n)` | In place |
| `min`, `max`, `sum` | `O(n)` | |

### Static vs. dynamic

| | Static array | Dynamic array |
|---|---|---|
| Size | Fixed when created | Grows as needed |
| `append` | `O(1)` if there's room, impossible if full | `O(1)` amortized |
| Wasted space | None, if you size it right | Some unused capacity |
| Examples | C arrays, Java `int[]` | Python `list`, Java `ArrayList`, C++ `vector` |

In interviews you'll almost always use Python's `list`. Know static arrays so you can explain *why* things like `append` and `insert` cost what they do.

**Making a fixed-size list in Python** (you'll do this a lot, e.g. 26 letter counts):

```python
# 26 zeros, one slot per letter
counts = [0] * 26
```

## Python basics to know

```python
nums = [10, 20, 30, 40, 50]

# Negative indexes count from the end: -1 is the last item.
nums[-1]       # 50
nums[-2]       # 40

# Slicing: [start:stop:step]. stop is NOT included. Makes a copy.
nums[1:3]      # [20, 30]
nums[:2]       # [10, 20]   (first 2)
nums[-2:]      # [40, 50]   (last 2)
nums[::-1]     # [50, 40, 30, 20, 10]   (reversed copy)

# enumerate gives you the index and the value together.
for i, n in enumerate(nums):
    print(i, n)

# A list comprehension builds a new list in one line.
doubled = [n * 2 for n in nums]
evens = [n for n in nums if n % 2 == 0]
```

### 2D arrays (grids)

```python
rows, cols = 3, 4

# Correct: each row is its own list.
grid = [[0] * cols for _ in range(rows)]

# Wrong: all 3 rows point to the SAME list (see guide 02).
grid = [[0] * cols] * rows

# Access with grid[row][col].
grid[1][2] = 5

# Loop over every cell: O(rows * cols).
for r in range(rows):
    for c in range(cols):
        print(grid[r][c])
```

## Common patterns

### Reverse in place (two pointers)

```python
def reverse(nums: list[int]) -> None:
    # One pointer at each end; swap, then move both toward the middle.
    left, right = 0, len(nums) - 1
    while left < right:
        nums[left], nums[right] = nums[right], nums[left]
        left += 1
        right -= 1
# Time: O(n)   Space: O(1)
```

### Remove items in place (write pointer)

Instead of deleting (which shifts things, `O(n)` each time), keep a "write" index and copy the items you want to keep towards the front of the list. The items you don't want to read can be at the end, and k should return the first k items we want to keep.

```python
def remove_value(nums: list[int], val: int) -> int:
    # k marks the next slot to write a "keep" item into.
    k = 0
    for n in nums:
        if n != val:
            nums[k] = n
            k += 1
    # The first k items are the ones we kept.
    return k
# Time: O(n)   Space: O(1)
```

**Why not just delete each match?** With `nums = [3, 2, 2, 3]`, removing every `3`:

```
remove the 3 at index 0 → [2, 2, 3]       every later item shifts left
remove the 3 at index 2 → [2, 2]
```

Each delete shifts everything after it, which is `O(n)`. Deleting many items adds up to `O(n²)`.

**How the write pointer works:** there are two indexes:

- one that **reads** every item from left to right (the `for` loop),
- and `k`, which **writes**. It marks the next slot that a keeper should go into.

When the reader finds an item to keep, copy it to `nums[k]` and move `k` up by one. Items you don't want are just skipped.

Walkthrough with `nums = [3, 2, 2, 3]`, removing `3`:

```
start:   [3, 2, 2, 3]   k = 0

read 3 → skip it                           [3, 2, 2, 3]   k = 0
read 2 → keep: write it to nums[0], k = 1  [2, 2, 2, 3]
read 2 → keep: write it to nums[1], k = 2  [2, 2, 2, 3]
read 3 → skip it                           [2, 2, 2, 3]   k = 2
```

At the end, the first `k = 2` slots hold the kept items: `[2, 2]`. Whatever is after index `k` (`2, 3`) is leftover junk you ignore, which is why the function returns `k`: it tells you how much of the list is the real answer.

Each item is read once and written at most once, with no shifting, so it's `O(n)` time and `O(1)` extra space. This is NeetCode's *Remove Element*, and the same idea solves *Remove Duplicates from Sorted Array* and *Move Zeroes*.

### Prefix sums

**The problem:** you need the sum of many different ranges (e.g. "sum from index 1 to 3"). Looping over each range is `O(n)` per question.

**The trick:** build a list of running totals once. Then any range sum is just one subtraction.

```
nums:    [2, 4, 1, 3]
prefix:  [0, 2, 6, 7, 10]     prefix[i] = sum of the first i items
```

To get the sum of `nums[1..2]` (`4 + 1`), take the total up to index 2 and subtract the part before index 1:

```
prefix[3] = 2 + 4 + 1 = 7     (first 3 items)
prefix[1] = 2                 (first 1 item)
7 - 2 = 5                     (just 4 + 1)
```

The leading `0` in `prefix` means a range starting at index 0 still works: `prefix[j + 1] - prefix[0]`.

```python
def build_prefix(nums: list[int]) -> list[int]:
    # Each slot = previous running total + the next number.
    prefix = [0]
    for n in nums:
        prefix.append(prefix[-1] + n)
    return prefix


def range_sum(prefix: list[int], i: int, j: int) -> int:
    # Sum of nums[i..j], inclusive.
    return prefix[j + 1] - prefix[i]


prefix = build_prefix([2, 4, 1, 3])   # [0, 2, 6, 7, 10]
range_sum(prefix, 1, 2)               # 5
range_sum(prefix, 0, 3)               # 10
# Build: O(n) once.   Each range_sum: O(1).
```

They're two functions because the point is to **build once, then ask many times**. On NeetCode: *Range Sum Query - Immutable*, *Product of Array Except Self*.

## Gotchas

- **Off-by-one errors:** valid indexes are `0` to `len(nums) - 1`. `range(n)` stops at `n - 1`.
- **Empty input:** `nums[0]` crashes on `[]`. Check `if not nums:` first.
- **Changing a list while looping over it** skips items. Loop over a copy (`for x in nums[:]`) or build a new list instead.
- **Slicing copies:** `nums[1:]` inside a loop or recursion adds `O(n)` time and space each time. Pass indexes instead.
- **`pop(0)` / `insert(0, x)` in a loop** makes the whole thing `O(n²)`. Use `collections.deque`.
- **`x in lst` inside a loop** is `O(n)` each time, so `O(n²)` overall. Convert to a `set` first if you need fast lookups.
- **Grids:** use `[[0] * cols for _ in range(rows)]`, not `[[0] * cols] * rows`.

## Cheat sheet

- Arrays are stored side by side in memory → `O(1)` index access.
- Changes at the end are `O(1)`; changes at the start or middle are `O(n)` because items shift.
- Static array = fixed size. Dynamic array = resizes by copying into a bigger array → `append` is `O(1)` amortized.
- Python `list` is a dynamic array.
- Searching an unsorted array is `O(n)`; a sorted one is `O(log n)` with binary search.
- In-place tricks (two pointers, a write pointer) give `O(1)` extra space.
- Prefix sums: `O(n)` to build, then `O(1)` for any range sum.
