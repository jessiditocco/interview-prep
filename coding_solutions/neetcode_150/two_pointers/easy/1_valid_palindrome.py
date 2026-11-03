"""
Problem: Valid Palindrome
Link: https://neetcode.io/problems/is-palindrome

REVISIT

Given a string s, return True if it reads the same forward and backward,
ignoring case and any non-alphanumeric characters (letters A-Z, a-z and
digits 0-9 only).

    Input: s = "Was it a car or a cat I saw?"  ->  True
        ("wasitacaroracatisaw")
    Input: s = "tab a cat"                     ->  False   ("tabacat")

Constraints:
    1 <= s.length <= 1000
    s is made up of only printable ASCII characters.

Approach (two pointers, outside in):
    Start one pointer at each end and walk them toward each other.
        - Skip any non-alphanumeric char (move just that pointer).
        - Compare the two chars lowercased. A mismatch means not a
          palindrome.
        - Otherwise move both pointers in.
    If the pointers meet without a mismatch, it's a palindrome.

        "tab a cat"
         ^       ^   t == t, move both in
          ^     ^    a == a
           ^   ^     b != c  ->  False

Time:  O(n) — each pointer only moves inward, so every char is visited
       at most once.
Space: O(1) — just two pointers; no cleaned copy of the string.

Gotchas:
    - Use left < right, not <=. When they land on the same index it's
      the middle char of an odd-length string, which always matches
      itself.
    - Skip one pointer at a time and `continue`, so you never compare a
      char that should have been skipped.
    - Compare lowercased chars: "A" and "a" count as the same.
    - ord() takes a string: ord("0"), not ord(0).
    - A string with no alphanumeric chars (e.g. "?!") is a palindrome.

Alternatives:
    - Clean and reverse: build cleaned = only the alphanumeric chars,
      lowercased, then return cleaned == cleaned[::-1].
      O(n) time, O(n) space for the cleaned string and its reversed
      copy.
      (Note: list(s) == reversed(s) doesn't work. reversed() returns an
      iterator, not a list, so the comparison is always False.)
    - Use the built-in str.isalnum() instead of is_alphanumeric. Same
      complexity, but interviewers sometimes ask you to write the check
      yourself.
"""


def is_valid_palindrome(s: str) -> bool:
    """
    Return True if s is a palindrome, ignoring case and non-alphanumerics.

        Input: "Was it a car or a cat I saw?"  ->  True
    """
    left = 0
    right = len(s) - 1

    # left < right is enough: when the pointers meet on the same index,
    # it's the middle char, which always matches itself.
    while left < right:
        if not is_alphanumeric(s[left]):
            left += 1
            continue
        if not is_alphanumeric(s[right]):
            right -= 1
            continue

        if s[left].lower() != s[right].lower():
            return False
        left += 1
        right -= 1

    return True


def is_alphanumeric(char: str) -> bool:
    """
    Return True if char is a letter (A-Z, a-z) or a digit (0-9).

        Input: "a"  ->  True
        Input: "?"  ->  False
    """
    return (
        ord("A") <= ord(char) <= ord("Z")
        or ord("a") <= ord(char) <= ord("z")
        or ord("0") <= ord(char) <= ord("9")
    )


if __name__ == "__main__":
    assert is_valid_palindrome("Was it a car or a cat I saw?") is True
    assert is_valid_palindrome("tab a cat") is False
    assert is_valid_palindrome("a") is True
    assert is_valid_palindrome("*Was it && a car or a cat I saw?&") is True
    # No alphanumeric chars at all.
    assert is_valid_palindrome("?!") is True
    # Digits count, and must match.
    assert is_valid_palindrome("0P") is False
    assert is_valid_palindrome("1a2 2A1") is True
    print("All tests passed")
