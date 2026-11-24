"""
Problem: Longest Substring Without Repeating Characters
Link:
    https://neetcode.io/problems/longest-substring-without-duplicates/question

Given a string s, return the length of the longest substring (contiguous
run of characters) with no duplicate characters.

    s = "zxyzxyz"  ->  3   ("xyz")
    s = "xxxx"     ->  1   ("x")

Constraints:
    0 <= len(s) <= 50,000
    s may consist of printable ASCII characters.

Approach (variable-size sliding window + set):
    The window s[left:right + 1] always holds unique characters, and
    `seen` holds exactly the characters in the window. For each `right`:
        - While s[right] is already in the window, shrink from the left:
          remove s[left] from `seen` and move `left` forward.
        - Add s[right] and update longest with the window size.

        s = "zxyzxyz"

        right  char  action                 window  longest
        0      z     add                    z       1
        1      x     add                    zx      2
        2      y     add                    zxy     3
        3      z     drop z, left=1, add    xyz     3
        4      x     drop x, left=2, add    yzx     3
        5      y     drop y, left=3, add    zxy     3
        6      z     drop z, left=4, add    xyz     3

Time:  O(n) — each character is added to and removed from `seen` at
       most once, so the inner while loop is O(n) in total.
Space: O(m) — `seen` holds at most m distinct characters, where
       m = min(n, charset size) (<= 95 printable ASCII chars).

Gotchas:
    - Use `while`, not `if`: the duplicate may be several characters in,
      so keep shrinking until it's gone (e.g. "abcb" drops a, then b).
    - Window size is right - left + 1 (inclusive on both ends).
    - Empty string -> 0; the loop never runs and longest stays 0.

Alternatives:
    - Brute force: check every substring for uniqueness — O(n^3) time
      (O(n^2) with an early break), O(m) space.
    - Hashmap of char -> last index: jump left straight to
      max(left, last[char] + 1) instead of shrinking one step at a
      time — O(n) time, O(m) space.
"""


def longest_substring_without_repeating_chars(s: str) -> int:
    """
    Return the length of the longest substring with no repeated chars.

        Input: s = "zxyzxyz"  ->  3
    """
    longest = 0
    left = 0
    seen = set()

    for right in range(len(s)):
        # Shrink until s[right] is no longer a duplicate in the window
        while s[right] in seen:
            seen.remove(s[left])
            left += 1

        seen.add(s[right])
        longest = max(longest, right - left + 1)

    return longest


if __name__ == "__main__":
    assert longest_substring_without_repeating_chars("zxyzxyz") == 3
    assert longest_substring_without_repeating_chars("xxxx") == 1
    assert longest_substring_without_repeating_chars("abcabcbb") == 3
    assert longest_substring_without_repeating_chars("pwwkew") == 3
    assert longest_substring_without_repeating_chars("abcb") == 3
    assert longest_substring_without_repeating_chars("") == 0
    assert longest_substring_without_repeating_chars(" ") == 1
    print("All tests passed")
