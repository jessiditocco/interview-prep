"""
Problem: Encode and Decode Strings
Link: https://neetcode.io/problems/string-encode-and-decode

REVISIT

Design an algorithm to encode a list of strings into a single string (to
send over a network), and decode that string back into the original list.

    Input: ["Hello", "World"]  ->  encode  ->  decode  ->  ["Hello", "World"]
    Input: [""]                ->  encode  ->  decode  ->  [""]

Constraints:
    0 <= strs.length < 100
    0 <= strs[i].length < 200
    strs[i] can contain any of the 256 ASCII characters (including "#").

Approach (length prefix + delimiter):
    A plain delimiter like "hello#world" breaks if a string contains "#".
    Instead, put each string's length and a "#" in front of it:

        ["hello", "world"]  ->  "5#hello5#world"

    To decode, read digits up to the next "#" to get the length, then take
    exactly that many characters. Because we jump straight past the word,
    any "#" or digits inside it are never treated as a delimiter:

        ["#34", "abc"]  ->  "3##343#abc"
        read "3", skip "#", take 3 chars "#34", then read "3", take "abc"

Time:  O(n) for both — n is the total number of characters. Encode visits
       each character once; decode reads each character once.
Space: O(n) — the encoded string / decoded list (output counted).

Gotchas:
    - Build the encoded string with a list and "".join(). Strings are
      immutable, so += in a loop can copy the whole string every time.
    - Lengths can be more than one digit (e.g. 12), so scan until "#"
      instead of reading a single character.
    - Empty strings encode to "0#" and decode back to "".
    - An empty list encodes to "" and decodes back to [].
"""
from typing import List


def encode(strs: List[str]) -> str:
    """
    Encode a list of strings as "<length>#<string>" for each string.

        Input: ["Hello", "World"]  ->  "5#Hello5#World"
    """
    parts = []
    for s in strs:
        parts.append(str(len(s)))
        parts.append("#")
        parts.append(s)
    return "".join(parts)


def decode(s: str) -> List[str]:
    """
    Decode a string made by encode() back into the list of strings.

        Input: "5#Hello5#World"  ->  ["Hello", "World"]
    """
    res = []
    i = 0
    while i < len(s):
        j = i
        while s[j] != "#":
            j += 1
        length = int(s[i:j])
        res.append(s[j + 1:j + 1 + length])
        i = j + 1 + length
    return res


if __name__ == "__main__":
    assert encode(["Hello", "World"]) == "5#Hello5#World"
    assert decode("5#Hello5#World") == ["Hello", "World"]
    # Empty string.
    assert decode(encode([""])) == [""]
    # Empty list.
    assert decode(encode([])) == []
    # Strings that contain "#" and digits.
    assert decode(encode(["#34", "abc"])) == ["#34", "abc"]
    # Multi-digit length.
    assert decode(encode(["a" * 12, "b"])) == ["a" * 12, "b"]
    print("All tests passed")
