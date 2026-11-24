"""
Problem: Permutation in String
Link:
    https://neetcode.io/problems/permutation-string/question

Given two strings s1 and s2, return True if s2 contains a permutation of
s1 as a substring, otherwise False. Both strings are lowercase letters.

    s1 = "abc", s2 = "lecabee"   ->  True   ("cab")
    s1 = "abc", s2 = "lecaabee"  ->  False

Constraints:
    1 <= len(s1), len(s2) <= 10,000

Approach (fixed-size sliding window + char counts):
    A permutation of s1 is any substring of length len(s1) with the same
    character counts. Slide a window of that size across s2, keeping a
    count map of the window:
        - Add s2[right] to the window counts.
        - If the window grows past len(s1), drop s2[left] (deleting the
          key when its count hits 0) and move `left` forward.
        - Once the window is exactly len(s1), compare its counts to
          s1's counts. A match means a permutation was found.

        s1 = "abc", s2 = "lecabee"

        right  window  counts            match?
        2      lec     {l:1, e:1, c:1}   no
        3      eca     {e:1, c:1, a:1}   no
        4      cab     {c:1, a:1, b:1}   yes -> True

Time:  O(n) — one pass over s2 (n = len(s2)). Each comparison of the
       count maps is O(26), which is constant.
Space: O(1) — both count maps hold at most 26 lowercase letters.

Gotchas:
    - If len(s1) > len(s2), no window fits, so return False early.
    - Delete keys whose count drops to 0. Otherwise {a: 0, b: 1} != {b: 1}
      and a dict comparison would miss a valid match.
    - Window size is right - left + 1 (inclusive on both ends).

Alternatives:
    - Sort every length-len(s1) substring and compare it to sorted(s1):
      O(n * m log m) time, O(m) space.
    - Two 26-length arrays plus a running `matches` counter. Each step
      updates `matches` in O(1) instead of comparing full maps: O(n)
      time, O(1) space, with a smaller constant.
"""

from collections import Counter


def check_inclusion(s1: str, s2: str) -> bool:
    """
    Return True if some permutation of s1 is a substring of s2.

        Input: s1 = "abc", s2 = "lecabee"  ->  True
    """
    if len(s1) > len(s2):
        return False

    s1_counts = Counter(s1)
    window_counts = {}
    left = 0

    for right in range(len(s2)):
        window_counts[s2[right]] = window_counts.get(s2[right], 0) + 1

        # Window too big: shrink it from the left
        if right - left + 1 > len(s1):
            window_counts[s2[left]] -= 1
            if window_counts[s2[left]] == 0:
                del window_counts[s2[left]]
            left += 1

        # Window is the right size: compare counts
        if right - left + 1 == len(s1) and s1_counts == window_counts:
            return True

    return False


if __name__ == "__main__":
    assert check_inclusion("abc", "lecabee") is True
    assert check_inclusion("abc", "lecaabee") is False
    assert check_inclusion("ab", "eidbaooo") is True
    assert check_inclusion("ab", "eidboaoo") is False
    assert check_inclusion("a", "a") is True
    assert check_inclusion("abc", "ab") is False
    print("All tests passed")
