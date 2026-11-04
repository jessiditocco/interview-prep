# Big O Notation

Big O describes **how the cost of an algorithm grows as the input grows**. "Cost" is usually time (number of steps) or space (extra memory). It's not about exact seconds — it's about the *shape* of the growth.

> If I double the input, roughly how much more work does this do?

## The rules of thumb

1. **Drop constants.** `O(2n)` → `O(n)`. `O(500)` → `O(1)`.
2. **Drop non-dominant terms.** `O(n² + n)` → `O(n²)`.
3. **Different inputs get different variables.** Looping over `a` then `b` is `O(a + b)`, not `O(n)`. Nested loops over them is `O(a * b)`.
4. **Sequential steps add, nested steps multiply.**
5. **Interviews usually mean worst case** unless you say otherwise (it's good to mention average case when it differs, e.g. hash maps).

## Common complexities (fastest → slowest)

| Big O | Name | How it works (roughly) | n = 1,000 → roughly | Typical example |
|---|---|---|---|---|
| `O(1)` | Constant | Same amount of work no matter how big the input is | 1 | Index into a list, dict lookup |
| `O(log n)` | Logarithmic | Cuts the input in half each step, so doubling n adds just one more step | ~10 | Binary search |
| `O(n)` | Linear | Work grows with the size of the input: touch each element about once | 1,000 | Single loop over input |
| `O(n log n)` | Linearithmic | Does `log n` rounds of `O(n)` work (or `O(log n)` work for each of n elements) | ~10,000 | Sorting (`sorted`, merge sort) |
| `O(n²)` | Quadratic | For every element, look at every other element; doubling n makes it 4× slower | 1,000,000 | Nested loops over the same input |
| `O(2ⁿ)` | Exponential | Each element doubles the work (include it or not); one more element = 2× slower | astronomically large | All subsets, naive recursive Fibonacci |
| `O(n!)` | Factorial | Tries every possible ordering: n choices, then n-1, then n-2, ... | even worse | All permutations |

## Examples in Python

### O(1) — constant

```python
def first(items):
    return items[0]  # same work no matter how long the list is
```

### O(log n) — logarithmic

Each step cuts the problem in half.

```python
def binary_search(nums, target):
    lo, hi = 0, len(nums) - 1
    while lo <= hi:
        mid = (lo + hi) // 2
        if nums[mid] == target:
            return mid
        if nums[mid] < target:
            lo = mid + 1
        else:
            hi = mid - 1
    return -1
```

### O(n) — linear

```python
def total(nums):
    s = 0
    for x in nums:  # touches each element once
        s += x
    return s
```

### O(n log n)

```python
def sort_then_scan(nums):
    nums = sorted(nums)          # O(n log n)
    for x in nums:               # O(n)
        ...
    # O(n log n + n) → O(n log n)
```

### O(n²) — quadratic

```python
def has_duplicate(nums):
    for i in range(len(nums)):
        for j in range(i + 1, len(nums)):  # nested over the same input
            if nums[i] == nums[j]:
                return True
    return False
```

Same problem in `O(n)` time by trading space for time:

```python
def has_duplicate(nums):
    seen = set()          # O(n) extra space
    for x in nums:
        if x in seen:     # O(1) average lookup
            return True
        seen.add(x)
    return False
```

### O(2ⁿ) — exponential

Each call branches into two more calls.

```python
def fib(n):
    if n < 2:
        return n
    return fib(n - 1) + fib(n - 2)
```

Add memoization and it drops to `O(n)` time, `O(n)` space.

## Space complexity

Space complexity counts the **extra** memory your algorithm uses as input grows (usually not counting the input itself).

```python
def squares(nums):
    return [x * x for x in nums]  # O(n) space for the new list

def sum_in_place(nums):
    s = 0                          # O(1) space
    for x in nums:
        s += x
    return s
```

**Don't forget the call stack.** Recursion uses space for every call that's waiting to return:

```python
def count_down(n):
    if n == 0:
        return
    count_down(n - 1)  # n frames on the stack → O(n) space
```

## Python gotchas — hidden costs

Built-ins aren't free. Common ones to know:

| Operation | Cost | Note |
|---|---|---|
| `lst[i]`, `lst.append(x)`, `lst.pop()` | `O(1)` | `append` is amortized `O(1)` |
| `lst.pop(0)`, `lst.insert(0, x)` | `O(n)` | Shifts everything — use `collections.deque` |
| `x in lst` | `O(n)` | Linear scan |
| `x in set` / `x in dict` | `O(1)` average | `O(n)` worst case (rare) |
| `lst[a:b]` (slicing) | `O(b - a)` | Creates a copy — watch out inside loops/recursion |
| `s1 + s2` (strings) | `O(len(s1) + len(s2))` | Strings are immutable; building in a loop can be `O(n²)` — use `"".join(...)` |
| `sorted(lst)` / `lst.sort()` | `O(n log n)` | `sorted` also uses `O(n)` space |
| `min(lst)`, `max(lst)`, `sum(lst)` | `O(n)` | Easy to miss inside a loop |
| `heapq.heappush` / `heappop` | `O(log n)` | `heapify` is `O(n)` |
| `deque.appendleft` / `popleft` | `O(1)` | |

## Amortized time

Some operations are *usually* cheap but *occasionally* expensive. **Amortized time** is the average cost per operation over a long sequence of operations: you spread the rare expensive costs across all the cheap ones.

> Think of it like a $1,200 yearly subscription. One month you pay a lot, but averaged out it's $100/month.

### Example: `list.append`

A Python list is backed by a fixed-size array with some spare room at the end.

- **Room left?** Put the item in the next empty slot → `O(1)`.
- **Full?** Allocate a bigger array (roughly double the size), copy every element over, then add the item → `O(n)` for that one append.

Here's what happens when the capacity doubles each time (1 → 2 → 4 → 8 ...):

```
append #:   1   2   3   4   5   6   7   8   9  ...
copies:     0   1   2   0   4   0   0   0   8  ...
                 ↑   ↑       ↑               ↑
               resize happens when the array is full
```

After `n` appends, the total copy work is `1 + 2 + 4 + ... + n`, which adds up to less than `2n`. Add the `n` cheap inserts and the total is under `3n`. That's `O(n)` total, so `O(n) / n` = **`O(1)` amortized per append**.

The key is that the array grows by a *multiple* (doubling), not by a fixed amount. If it grew by only 1 slot each time, every append would copy everything, and n appends would cost `O(n²)` in total.

### Amortized vs. average vs. worst case

| Term | Meaning | Example |
|---|---|---|
| **Worst case** | The most a *single* operation can cost | One `append` that triggers a resize: `O(n)` |
| **Amortized** | Guaranteed average over a *sequence* of operations, no luck involved | `append`: `O(1)` amortized |
| **Average case** | Expected cost assuming typical/random input, so it depends on probability | `dict` lookup: `O(1)` average, `O(n)` worst if many keys collide |

Amortized is a promise: *any* sequence of n operations costs at most `O(n)` in total. Average case is about likely inputs, and an unlucky input can still be slow.

### Other amortized examples

- **`dict` / `set` inserts:** they also resize and rehash when they get too full → `O(1)` amortized.
- **Queue built from two stacks:** moving items from the "in" stack to the "out" stack costs `O(n)`, but each item moves at most once → `O(1)` amortized per operation.
- **Monotonic stack problems:** a `while` loop inside a `for` loop *looks* like `O(n²)`, but each element is pushed once and popped at most once → `O(n)` total.

### Interview tip

Say "`O(1)` amortized" rather than just "`O(1)`" for things like `append`. It shows you know a single call can occasionally be slow. Also watch for the monotonic stack pattern: a nested loop isn't automatically `O(n²)`. Count how many times each element is actually processed in total.

## How to analyze code in an interview

1. Identify the input size(s): `n`, or `m` and `n` for multiple inputs.
2. Look at loops: how many times does each run? Nested → multiply.
3. Look at recursion: (number of calls) × (work per call). Stack depth → space.
4. Watch for hidden costs in built-ins (slicing, `in` on a list, string concatenation).
5. Drop constants and smaller terms.
6. State both **time and space**, and say *why* in one sentence.

## Cheat sheet

- Halving each step → `log n`
- One pass → `n`
- Sort first → at least `n log n`
- Nested loop over same data → `n²`
- Recursion branching `b` ways, depth `d` → `O(bᵈ)`
- Hash set/map to avoid a nested loop → trade `O(n)` space for `O(n)` time
- Recursion depth `d` → at least `O(d)` space
