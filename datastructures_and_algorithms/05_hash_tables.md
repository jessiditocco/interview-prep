# Hash Tables

A **hash table** stores **key → value** pairs and can find any key in `O(1)` time on average. In Python, `dict` and `set` are hash tables.

> Hash tables are built on top of arrays. See [03 — Arrays](03_arrays.md) first.

## Why they matter

Finding something in an unsorted list means checking every item: `O(n)`. A hash table jumps straight to where the key should be: `O(1)`. That's why "use a hash map" is the fix for so many `O(n²)` brute-force solutions.

```python
# List: O(n) — scans every item
"bob" in ["amy", "bob", "cat"]

# Set: O(1) average — jumps straight to the right slot
"bob" in {"amy", "bob", "cat"}
```

## How it works

Under the hood there's a plain array of slots (called **buckets**). To decide which slot a key goes in:

1. Run the key through a **hash function**, which turns it into a big integer.
2. Use `% capacity` to shrink that integer down to a valid index.
3. Store the key and value in that slot.

```
capacity = 8

key "bob" → hash("bob") = 9182736451 → 9182736451 % 8 = 3 → slot 3
key "amy" → hash("amy") = 4410293847 → 4410293847 % 8 = 7 → slot 7

index:   0     1     2     3              4     5     6     7
       [   ] [   ] [   ] [bob: 25]      [   ] [   ] [   ] [amy: 31]
```

*(Hash numbers made up for the example.)*

To **look up** `"bob"`, do the same math again: hash it, `% 8`, and go straight to slot 3. No searching needed.

A good hash function always gives the **same output for the same key**, and spreads different keys out evenly across the slots.

## Collisions

Sometimes two different keys land in the same slot. That's a **collision**. There are two common ways to handle it:

| Approach | How it works |
|---|---|
| **Chaining** | Each slot holds a small list. Colliding keys are added to that slot's list. |
| **Open addressing** | If the slot is taken, try another slot (e.g. the next one) until you find an empty one. Python's `dict` uses this. |

```
Chaining: "bob" and "cat" both hash to slot 3

index 3: [bob: 25] → [cat: 40]
```

### Open addressing example

Each slot holds **one** item. On a collision, step forward to the next slot (wrapping around at the end) until you find an empty one. This is called **linear probing**.

```
capacity 8. "bob", "cat" and "dan" all hash to slot 3.

insert bob → slot 3 empty         → put it in 3
insert cat → 3 taken, try 4       → put it in 4
insert dan → 3 taken, 4 taken     → put it in 5

index:  0   1   2    3      4      5     6   7
       [ ] [ ] [ ] [bob]  [cat]  [dan]  [ ] [ ]
```

**Lookup** follows the same path: to find `dan`, start at slot 3 and step forward until you hit `dan` (found) or an **empty slot** (not in the table).

**Deleting** can't just empty the slot. If you cleared slot 4 (`cat`), a lookup for `dan` would stop at the empty slot 4 and wrongly say "not found." Instead, the slot is marked **deleted** (a "tombstone"), so lookups keep stepping past it.

Python's `dict` uses open addressing with a smarter probe order than "next slot," but the idea is the same.

Either way, a lookup may have to check a few items in that slot. With a good hash function and enough space, that's only a handful of checks, so it's still `O(1)` **on average**.

**Worst case:** if every key collides into the same slot, you're back to scanning a list → `O(n)`. This is rare in practice, but it's why we say "`O(1)` average."

## Resizing (load factor)

The **load factor** is how full the table is: `number of items / capacity`. As it fills up, collisions get more likely and lookups slow down.

So when the table gets too full, it **resizes**:
1. Create a bigger array (Python's `dict` resizes when it's about 2/3 full).
2. **Rehash** every key into the new array. Their slots change, because `% capacity` uses the new capacity.

Resizing is `O(n)`, but it happens rarely, so inserts are **`O(1)` amortized**. It's the same idea as a dynamic array growing (see [01 — Big O](01_big_o_notation.md#amortized-time)).

## Building one

A simple hash map (from NeetCode) using **open addressing** with linear probing. Keys are strings.

- `size` = how many pairs are stored. `capacity` = length of the array underneath.
- The table doubles once it's half full, so there's always an empty slot to stop at.

```python
class Pair:
    """One key/value entry in the map."""

    def __init__(self, key: str, val: int) -> None:
        self.key = key
        self.val = val


class HashMap:
    """A string-keyed hash map using open addressing (linear probing)."""

    def __init__(self) -> None:
        self.size = 0
        self.capacity = 2
        self.map: list[Pair | None] = [None, None]

    def hash(self, key: str) -> int:
        """Sum the ASCII codes of the key's characters, then % capacity."""
        index = 0
        for c in key:
            index += ord(c)
        return index % self.capacity

    def get(self, key: str) -> int | None:
        """Return the value for key, or None if it's missing."""
        index = self.hash(key)
        # This assumes we're using open addressing.
        # Step forward until we find the key or hit an empty slot.
        while self.map[index] is not None:
            if self.map[index].key == key:
                return self.map[index].val
            index = (index + 1) % self.capacity  # wrap around at the end
        return None

    def put(self, key: str, val: int) -> None:
        """Add a key, or update it if it's already there."""
        index = self.hash(key)
        while True:
            # 1. Empty slot: insert here.
            if self.map[index] is None:
                self.map[index] = Pair(key, val)
                self.size += 1
                if self.size >= self.capacity // 2:
                    self.rehash()
                return
            # 2. Same key: update its value.
            if self.map[index].key == key:
                self.map[index].val = val
                return
            # 3. Taken by a different key: try the next slot.
            index = (index + 1) % self.capacity

    def remove(self, key: str) -> None:
        """Delete key if it's there."""
        if not self.get(key):
            return
        index = self.hash(key)
        while True:
            if self.map[index].key == key:
                # Bug: this leaves a hole. A later get() for a key that
                # probed past this slot stops early at the hole.
                self.map[index] = None
                self.size -= 1
                return
            index = (index + 1) % self.capacity

    def rehash(self) -> None:
        """Double the capacity and re-insert every pair into new slots."""
        self.capacity = 2 * self.capacity
        old_map = self.map
        self.map = [None] * self.capacity
        self.size = 0
        for pair in old_map:
            if pair:
                self.put(pair.key, pair.val)

    def print_all(self) -> None:
        """Print every key/value pair."""
        for pair in self.map:
            if pair:
                print(pair.key, pair.val)


m = HashMap()
m.put("bob", 25)
m.put("cat", 40)
m.put("bob", 30)   # updates bob
m.get("bob")       # 30
m.get("zed")       # None
m.remove("cat")
m.get("cat")       # None
```

- `get`, `put` and `remove` usually check only a few slots → `O(1)` average.
- `rehash` re-inserts everything → `O(n)`, but rarely, so `put` is `O(1)` amortized.

**Known bugs** (kept on purpose, they're good to talk about):

- **Holes from `remove`:** setting a slot to `None` can cut a probe chain short, as explained in the open addressing example above. The fix is a "deleted" marker (tombstone) that `get` skips past and `put` can reuse.
- **`if not self.get(key)`** treats a stored value of `0` as missing, so `remove` won't delete it. Use `if self.get(key) is None` instead.
- **Weak hash:** summing ASCII codes means anagrams like `"cat"` and `"act"` always collide.

NeetCode practice: *Design HashMap*, *Design HashSet*.

## Hashable keys

A key must be **hashable**: its hash can never change. In practice, that means **immutable** types.

| Can be a key | Can't be a key |
|---|---|
| `int`, `float`, `str`, `bool`, `tuple` (of hashable items), `frozenset` | `list`, `dict`, `set` |

Why? If you used a list as a key and then changed it, its hash would change, and the table would look in the wrong slot.

```python
seen = {}
seen[(1, 2)] = "ok"     # tuple: fine
seen[[1, 2]] = "nope"   # TypeError: unhashable type: 'list'

# Common fix: convert the list to a tuple first
seen[tuple([1, 2])] = "ok"
```

## Python's hash table tools

### `dict`: key → value

```python
ages = {"amy": 31, "bob": 25}

# Add or update a key
ages["cat"] = 40

# Read a key. Raises KeyError if the key is missing.
ages["amy"]                # 31

# .get() returns a default instead of raising an error
ages.get("zed", 0)         # 0

# Check whether a key exists
"bob" in ages              # True

# Remove a key
del ages["bob"]

# Loop over keys, values, or both
for name, age in ages.items():
    print(name, age)
```

Since Python 3.7, a `dict` remembers the order keys were inserted in.

### `set`: keys only, no values

Use a set when you only care whether something is present.

```python
seen = set()
seen.add(5)
5 in seen         # True
seen.remove(5)    # raises KeyError if missing; use .discard(5) to avoid that

# Build a set from a list (removes duplicates)
set([1, 2, 2, 3])   # {1, 2, 3}
```

### `Counter`: counting made easy

```python
from collections import Counter

# Counts how many times each item appears
counts = Counter("hello")    # {'l': 2, 'h': 1, 'e': 1, 'o': 1}

# Missing keys return 0 instead of raising KeyError
counts["z"]                  # 0

# The n most common items
counts.most_common(1)        # [('l', 2)]

# Two Counters compare equal if they have the same counts
Counter("abc") == Counter("cab")   # True
```

### `defaultdict`: auto-create missing keys

```python
from collections import defaultdict

# A missing key is created automatically using list() → []
groups = defaultdict(list)
groups["a"].append("apple")    # no need to check whether "a" exists first
groups["a"].append("avocado")
# {'a': ['apple', 'avocado']}

# defaultdict(int) starts missing keys at 0 — handy for counting
counts = defaultdict(int)
counts["x"] += 1
```

### Operation costs

| Operation | Average | Worst | Notes |
|---|---|---|---|
| `d[key]`, `d[key] = v`, `del d[key]` | `O(1)` | `O(n)` | |
| `key in d`, `x in s` | `O(1)` | `O(n)` | Compare: `x in list` is `O(n)` |
| `s.add(x)`, `s.remove(x)` | `O(1)` | `O(n)` | |
| `len(d)` | `O(1)` | `O(1)` | |
| Loop over all items | `O(n)` | `O(n)` | |
| `Counter(items)`, `set(items)` | `O(n)` | | Builds from n items |
| `sorted(d)` | `O(n log n)` | | Hash tables aren't sorted |

**Space:** a hash table with n items uses `O(n)` space. Hash tables often trade extra space for faster time.

## Common patterns

### 1. "Have I seen this before?" (set)

Replace a nested loop that compares every pair with one pass and a set.

```python
def first_repeat(words: list[str]) -> str | None:
    # Remember every word we've passed. If we see one again, it's a repeat.
    seen = set()
    for w in words:
        if w in seen:
            return w
        seen.add(w)
    return None

first_repeat(["a", "b", "c", "b"])   # "b"
# Time: O(n) instead of O(n²)   Space: O(n)
```

### 2. Counting (dict / Counter)

```python
def word_counts(words: list[str]) -> dict[str, int]:
    counts = {}
    for w in words:
        # .get(w, 0) handles the first time we see a word
        counts[w] = counts.get(w, 0) + 1
    return counts

word_counts(["a", "b", "a"])   # {'a': 2, 'b': 1}
# Time: O(n)   Space: O(k) for k distinct words
```

### 3. Grouping by a key (defaultdict)

Pick something that items in the same group share, and use it as the key.

```python
from collections import defaultdict

def group_by_length(words: list[str]) -> dict[int, list[str]]:
    groups = defaultdict(list)
    for w in words:
        groups[len(w)].append(w)
    return groups

group_by_length(["hi", "cat", "yo", "dog"])
# {2: ['hi', 'yo'], 3: ['cat', 'dog']}
# Time: O(n)   Space: O(n)
```

### 4. Store what you've seen, look up what you need

Walk through the list once. For each item, work out what its partner would have to be, and check whether that partner appeared *earlier*. Then add the current item to the set. (If you need the partner's position too, use a dict of value → index instead.)

```python
def has_pair_with_difference(nums: list[int], diff: int) -> bool:
    # For each n, check whether n - diff appeared earlier.
    seen = set()
    for n in nums:
        if n - diff in seen:
            return True
        seen.add(n)
    return False

has_pair_with_difference([5, 1, 9, 3], 4)   # True: at 9, 9 - 4 = 5 is already in seen
# Time: O(n)   Space: O(n)
```

**Where these show up on NeetCode:** *Contains Duplicate* (1), *Valid Anagram* (2), *Group Anagrams* (3), *Two Sum* (4), *Top K Frequent Elements* (2).

## Gotchas

- **`d[key]` on a missing key raises `KeyError`.** Use `.get(key, default)`, `in`, `Counter` or `defaultdict`.
- **Lists can't be keys.** Convert to a `tuple` first.
- **Don't add or remove keys while looping over a dict.** Python raises `RuntimeError`. Loop over `list(d)` instead.
- **Hash tables aren't sorted.** If you need sorted keys, `sorted(d)` costs `O(n log n)`.
- **"`O(1)`" means average case.** Say "`O(1)` average" in interviews.
- **Don't forget the space.** A hash table that holds the input is `O(n)` extra space.
- **For letters only (`a`–`z`)**, a `[0] * 26` array works too, and it's `O(1)` space (see [guide 02](02_memory_primitives_and_strings.md)).

## Cheat sheet

- Hash table = array + hash function. `hash(key) % capacity` → slot.
- Lookup, insert and delete are `O(1)` average, `O(n)` worst case (everything collides).
- Collisions are handled by chaining (a list per slot) or open addressing (try another slot).
- It resizes when too full → inserts are `O(1)` amortized.
- Keys must be hashable (immutable): `int`, `str`, `tuple` yes; `list`, `dict`, `set` no.
- `dict` for key → value, `set` for "is it there?", `Counter` for counts, `defaultdict` for grouping.
- Classic move: trade `O(n)` space for turning `O(n²)` into `O(n)`.
