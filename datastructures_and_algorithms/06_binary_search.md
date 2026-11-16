# Binary Search

**Binary search** finds a value in a **sorted** array by cutting the search space in half again and again.

Think of looking up a word in a dictionary. You open it in the middle, decide whether your word is in the left or right half, and repeat with that half. You never read every page.

> Binary search only works because the data is **sorted**. Sorting is what tells you which half to throw away. See [03 — Arrays](03_arrays.md).

There are two common types of binary search problem:

| Type | What you're given | What you're doing |
|---|---|---|
| **Search Array** | A sorted array and a `target` | Find the target's index (or `-1` if it's missing) |
| **Search Range** | A range of numbers (e.g. 1–100) and a way to check a guess, but no array | Find the correct number in that range |

## The three variables

| Name | Meaning |
|---|---|
| `L` (aka `low`, `left`) | Left-most index of the current search space |
| `R` (aka `high`, `right`) | Right-most index of the current search space |
| `mid` | `(L + R) // 2`, the index that splits the search space in half |

At first the search space is the whole array: `L = 0`, `R = len(arr) - 1`.

At each step, compare `arr[mid]` to `target`:

| Comparison | Where the target must be | Move |
|---|---|---|
| `target > arr[mid]` | Right half (bigger numbers) | `L = mid + 1` |
| `target < arr[mid]` | Left half (smaller numbers) | `R = mid - 1` |
| `target == arr[mid]` | Found it | `return mid` |

Each step throws away half of what's left.

## 1. Search Array

```python
def binary_search(arr: list[int], target: int) -> int:
    """Return the index of target in sorted arr, or -1 if missing."""
    L, R = 0, len(arr) - 1

    while L <= R:
        mid = (L + R) // 2

        if target > arr[mid]:
            L = mid + 1       # target is in the right half
        elif target < arr[mid]:
            R = mid - 1       # target is in the left half
        else:
            return mid        # found it
    return -1                 # L passed R: search space is empty
# Time: O(log n)   Space: O(1)
```

### Target exists

`arr = [1, 2, 3, 4, 5, 6, 7, 8]`, `target = 5`

```
index:  0  1  2  3  4  5  6  7
value:  1  2  3  4  5  6  7  8

L  R  mid  arr[mid]  compare   move
0  7  3    4         5 > 4     L = 4   (drop the left half)
4  7  5    6         5 < 6     R = 4   (drop the right half)
4  4  4    5         5 == 5    return 4 ✓
```

### Target doesn't exist

Same array, `target = 9`

```
L  R  mid  arr[mid]  compare   move
0  7  3    4         9 > 4     L = 4
4  7  5    6         9 > 6     L = 6
6  7  6    7         9 > 7     L = 7
7  7  7    8         9 > 8     L = 8
8  7  -    -         L > R     stop → return -1
```

When `L > R`, the search space is empty, so the target isn't in the array. Here `L` ended up past the end of the array.

## 2. Search Range

Imagine your friend picks a number from 1 to 100 and you have to guess it. After each guess they tell you **too big**, **too small**, or **correct**. That's binary search, just over a **range of numbers** instead of an array.

Usually the problem gives you a function that checks a guess, and you treat it as a **black box**. For example:

```python
def is_correct(n: int) -> int:
    """Return 1 if n is too big, -1 if too small, 0 if correct."""
    if n > 10:       # hardcoded answer: 10
        return 1
    elif n < 10:
        return -1
    else:
        return 0
```

The search is the same loop as before. You just call the function instead of comparing with `arr[mid]`:

```python
def binary_search_range(low: int, high: int) -> int:
    """Return the correct number in [low, high], or -1 if none."""
    while low <= high:
        mid = (low + high) // 2
        result = is_correct(mid)

        if result > 0:
            high = mid - 1    # too big → go lower
        elif result < 0:
            low = mid + 1     # too small → go higher
        else:
            return mid
    return -1
# Time: O(log n), n = size of the range   Space: O(1)
```

```
binary_search_range(1, 100), answer = 10

low  high  mid  result      move
1    100   50   too big     high = 49
1    49    25   too big     high = 24
1    24    12   too big     high = 11
1    11    6    too small   low = 7
7    11    9    too small   low = 10
10   11    10   correct     return 10 ✓
```

The tricky part of range problems is **spotting** that they're binary search. If a guess can tell you "too big / too small / correct", you can binary search the range.

## Why it's O(log n)

Each step halves the search space, like merge sort splitting an array. If `x` is the number of halvings needed to get down to 1 item:

```
n / 2^x = 1   →   2^x = n   →   x = log₂(n)
```

| n | Max steps (≈ log₂ n) |
|---|---|
| 8 | 3 |
| 1,000 | 10 |
| 1,000,000 | 20 |
| 1,000,000,000 | 30 |

- **Time:** `O(log n)`
- **Space:** `O(1)`, just a few pointers

## Gotchas

- **The array must be sorted.** On unsorted data, binary search gives wrong answers.
- **Use `while L <= R`, not `<`.** When `L == R` there's still one item left to check (like the last step in the "target exists" example).
- **Use `mid + 1` and `mid - 1`, not `mid`.** You've already checked `mid`. Setting `L = mid` or `R = mid` can loop forever.
- **Use `//`, not `/`.** An index must be an integer.
- **Integer overflow:** in languages like Java or C++, `L + R` can overflow on huge arrays. The safe version is `mid = L + (R - L) // 2`. Python integers don't overflow, but interviewers like hearing you know this.
- **Call the check function once per loop.** Store the result (`result = is_correct(mid)`) instead of calling it in both the `if` and the `elif`.

## Cheat sheet

- Binary search = halve a **sorted** search space each step → `O(log n)` time, `O(1)` space.
- Setup: `L, R = 0, len(arr) - 1`, loop `while L <= R`, `mid = (L + R) // 2`.
- Target bigger → `L = mid + 1`. Target smaller → `R = mid - 1`. Equal → `return mid`.
- `L > R` → not found, return `-1`.
- **Search Array:** compare to `arr[mid]`. **Search Range:** call the given check function on `mid`.
- Safe mid in other languages: `L + (R - L) // 2`.
- NeetCode problems: *Binary Search*, *Search Insert Position*, *Guess Number Higher or Lower*, *First Bad Version*, *Sqrt(x)*.
