# Memory, Primitives, Numbers & Strings

How a computer actually stores data, and what that means for Python and for Big O.

## RAM in one picture

RAM is a giant row of numbered boxes. Each box holds **1 byte** (8 bits), and each box has an **address**.

```
address:  1000  1001  1002  1003  1004  1005 ...
value:    [01] [A3] [00] [FF] [7C] [12] ...
```

- **Bit:** a single 0 or 1.
- **Byte:** 8 bits, which can hold 2⁸ = 256 different values (0–255).
- **Address:** the box's number. The CPU can jump to any address directly, so reading any byte is `O(1)`. That's the "random access" in Random Access Memory.

Bigger values take several boxes in a row. A 64-bit (8-byte) integer takes 8 boxes side by side.

**Why arrays are `O(1)` to index:** an array stores its items in consecutive boxes, all the same size. To find item `i`:

```
address of item i = start address + i * item size
```

That's just one multiplication and one addition, no matter how big the array is.

## Primitive values

**Primitives** are the basic building blocks a language gives you. In lower-level languages (C, Java, Go), primitives are stored directly as raw bytes with a fixed size:

| Type | Typical size | Holds |
|---|---|---|
| `bool` | 1 byte | true / false |
| `char` | 1 byte (C) / 2 bytes (Java) | a single character code |
| `int` (32-bit) | 4 bytes | about −2.1 billion to 2.1 billion |
| `long` (64-bit) | 8 bytes | about ±9.2 × 10¹⁸ |
| `float` (32-bit) | 4 bytes | decimal, ~7 digits of precision |
| `double` (64-bit) | 8 bytes | decimal, ~15–16 digits of precision |

**Fixed size means fixed limits.** A 32-bit int can't go past 2,147,483,647. Going past it **overflows** and wraps around to a negative number. This is why some interview problems say "assume 32-bit integers" (e.g. *Reverse Integer*).

## Numbers in binary

### Integers

Computers store integers in base 2:

```
13 in binary = 1101  →  1·8 + 1·4 + 0·2 + 1·1 = 13
```

Negative numbers usually use **two's complement**: flip all the bits, then add 1. You rarely need the details, but it explains why the range of a signed int is lopsided: a 32-bit int goes from −2³¹ to 2³¹ − 1. Meaning, there is one more negative number than positive numbers that can be represented.

```python
# bin() converts a number to a binary string. "0b" is Python's prefix for binary.
# Place values double from right to left:  8  4  2  1
#                                           1  1  0  1  → 8 + 4 + 0 + 1 = 13
bin(13)          # '0b1101'

# int(string, base) goes the other way: read "1101" as base 2 → regular int.
# The base can be anything: int("ff", 16) == 255.
int("1101", 2)   # 13

# >> means shift right: moves every bit one place to the right, and the rightmost bit falls off.
#   1101 (13)  →  110 (6)
# Each place is now worth half as much, so this divides by 2 and rounds down (13 // 2).
# >> k divides by 2**k.
13 >> 1          # 6

# << means shift left: moves every bit one place to the left and fills the empty spot with 0.
#   1101 (13)  →  11010 (16 + 8 + 2 = 26)
# Each place is now worth double, so this multiplies by 2.
# << k multiplies by 2**k, so 1 << k is a quick way to get 2**k.
13 << 1          # 26

# & is bitwise AND: a result bit is 1 only where BOTH numbers have a 1.
#     1101 (13)
#   & 0001 (1)
#   = 0001 → 1
# AND-ing with 1 keeps only the last bit (the ones place). Every other place is even
# (2, 4, 8, ...), so the last bit alone tells you odd (1) or even (0). Same as n % 2.
13 & 1           # 1 → odd
```

Putting `& 1` and `>>` together counts the 1 bits in a number (NeetCode: *Number of 1 Bits*):

```python
def count_ones(n: int) -> int:
    count = 0
    while n:
        count += n & 1   # is the last bit a 1?
        n >>= 1          # shift it off and look at the next bit
    return count

count_ones(13)  # 3, because 1101 has three 1s
```

### Floats

Floats use the **IEEE 754** format: a sign, an exponent and a fraction, which is basically scientific notation in binary. Many decimals, like 0.1, can't be stored exactly in binary, just like 1/3 can't be written exactly in decimal (0.333...).

```python
0.1 + 0.2          # 0.30000000000000004
0.1 + 0.2 == 0.3   # False
```

**Gotcha:** never compare floats with `==`. Use a tolerance instead:

```python
import math
math.isclose(0.1 + 0.2, 0.3)  # True
```

If you need exact decimals (e.g. money), use integers (cents) or `decimal.Decimal`.

## How Python is different: everything is an object

In Python, even `5` is a full **object** that lives somewhere in memory. A variable doesn't hold the value itself; it holds a **reference** (a pointer) to that object.

```
x = 5

  x ──────►  ┌────────────────────┐
             │ int object          │
             │ type: int           │
             │ ref count: ...      │
             │ value: 5            │
             └────────────────────┘
```

That extra bookkeeping is why Python values are bigger than raw primitives:

```python
import sys
sys.getsizeof(0)       # 28 bytes  (a C int is 4 bytes)
sys.getsizeof(2**100)  # 40 bytes  (grows with the number)
sys.getsizeof(1.0)     # 24 bytes  (a C double is 8 bytes)
sys.getsizeof(True)    # 28 bytes
sys.getsizeof(None)    # 16 bytes
```

*(Sizes are from CPython 3.13 and can vary by version.)*

### Python ints never overflow

Python ints have **arbitrary precision**: they grow to use as many bytes as they need.

```python
2 ** 100   # 1267650600228229401496703205376, no overflow
```

- **Interview gotcha:** if a problem says "assume 32-bit integers", you have to check the bounds yourself (`-2**31 <= x <= 2**31 - 1`). Python won't overflow for you.
- **Big O note:** math on huge ints isn't truly `O(1)`, because the cost grows with the number of digits. For normal interview-sized numbers we treat it as `O(1)`.

### Variables are references

```python
a = [1, 2, 3]
b = a          # b points to the SAME list
b.append(4)
print(a)       # [1, 2, 3, 4]
```

- `==` checks whether two values are **equal**.
- `is` checks whether two names point to the **same object**. Use `is` only for `None`: `if x is None`.

**Gotcha:** CPython caches small ints (−5 to 256), so `a is b` might be `True` for `256` but `False` for `1000`. Never rely on `is` for numbers.

### Mutable vs. immutable

| Immutable (can't change in place) | Mutable (can change in place) |
|---|---|
| `int`, `float`, `bool`, `str`, `tuple`, `None`, `frozenset` | `list`, `dict`, `set` |

"Changing" an immutable value actually creates a **new object**:

```python
x = 5
x += 1   # makes a new int object 6; x now points to it
```

**Gotcha: the shared-list trap.**

```python
grid = [[0] * 3] * 3   # 3 references to the SAME inner list!
grid[0][0] = 1
# [[1, 0, 0], [1, 0, 0], [1, 0, 0]]

grid = [[0] * 3 for _ in range(3)]  # correct: 3 separate lists
```

## Strings

### Characters are numbers

A computer only stores numbers, so every character is mapped to a number called a **code point**.

- **ASCII:** the original 128 characters (English letters, digits, punctuation), 1 byte each. `'A'` = 65, `'a'` = 97, `'0'` = 48.
- **Unicode:** one code point for every character in every language, plus emoji (over 1 million possible).
- **UTF-8:** the most common way to turn Unicode into bytes. It uses 1 byte for ASCII characters and up to 4 bytes for others.

```python
# ord() takes a single character and returns its number (code point).
# Think "ord" = ordinal: the character's position in the Unicode table.
ord("A")   # 65

# chr() is the reverse: it takes a number and returns the character for it.
# chr(ord("A")) == "A"
chr(97)    # 'a'
"hi".encode("utf-8")    # b'hi'              2 bytes
"é".encode("utf-8")     # b'\xc3\xa9'        2 bytes
"😀".encode("utf-8")    # b'\xf0\x9f\x98\x80' 4 bytes
```

**Interview trick:** `ord(c) - ord("a")` turns `'a'..'z'` into `0..25`. That's handy for using a fixed-size array of 26 counts instead of a dict.

```python
counts = [0] * 26
for c in "hello":
    counts[ord(c) - ord("a")] += 1
```

### Strings in Python

A Python `str` is an **immutable** sequence of characters, stored as an array internally. CPython picks 1, 2 or 4 bytes per character based on the "widest" character in the string, so every character in a given string takes the same space. That's what keeps indexing fast.

| Operation | Cost | Why |
|---|---|---|
| `s[i]` | `O(1)` | Characters are the same width, so it's just array math |
| `len(s)` | `O(1)` | The length is stored on the object |
| `s[a:b]` | `O(b - a)` | Slicing copies the characters into a new string |
| `s1 + s2` | `O(len(s1) + len(s2))` | Makes a brand-new string |
| `x in s`, `s.find(x)` | `O(n · m)` worst case | Substring search |
| `s == t` | `O(n)` | Compares character by character |
| `"".join(parts)` | `O(total length)` | Builds the result once |

### The string concatenation gotcha

Strings are immutable, so `+=` in a loop can copy the whole string every time:

```python
# Can be O(n²): each += may copy everything built so far
result = ""
for word in words:
    result += word

# O(n): collect the pieces, join them once at the end
parts = []
for word in words:
    parts.append(word)
result = "".join(parts)
```

*(CPython sometimes optimizes `+=` in place, but you can't count on it. Use `join` in interviews and say why.)*

The same applies when you need to modify characters: convert to a list first, edit it, then join.

```python
chars = list(s)      # O(n)
chars[0] = "X"       # O(1)
s = "".join(chars)   # O(n)
```

## Space complexity reminders

- Counting space in Big O usually means *how many* things you store, not their exact byte size. A list of n ints is `O(n)`, even though each int is about 28 bytes plus an 8-byte reference.
- A fixed-size structure is `O(1)` space, e.g. `[0] * 26` for letter counts. It doesn't grow with the input.
- Slicing and `+` on strings or lists create **new copies**, which use time *and* space.

## Cheat sheet

- RAM = numbered byte boxes; jumping to any address is `O(1)`.
- Arrays are contiguous and equal-sized → `O(1)` indexing.
- Fixed-size ints overflow; Python ints don't (check 32-bit bounds yourself when asked).
- Floats are approximate → use `math.isclose`, not `==`.
- Python variables are references to objects; `is` checks identity, `==` checks equality.
- `str`, `int` and `tuple` are immutable; `list`, `dict` and `set` are mutable.
- `[[0] * n] * m` shares the inner list; use a list comprehension instead.
- Build strings with `"".join(...)`, not `+=` in a loop.
- `ord(c) - ord("a")` maps letters to `0..25`.
