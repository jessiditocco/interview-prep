"""
Problem: Valid Anagram
Link: https://neetcode.io/problems/is-anagram/question

Given two strings s and t, return True if the two strings are anagrams of
each other, otherwise return False.

Two strings are anagrams if they contain the same characters, with each
character appearing the same number of times, regardless of order.

    Input: s = "racecar", t = "carrace"  ->  True
    Input: s = "jar", t = "jam"          ->  False

Approach:
    If the lengths differ, they can't be anagrams, so return False early.
    Otherwise, build a hash map for each string: letter -> number of times
    it appears. The strings are anagrams if the two maps are equal.

Time:  O(n) — one pass over s and one over t (n = len(s) = len(t) after
       the length check). Comparing the two dicts is O(k) for k distinct
       letters, and k <= n.
Space: O(1) — each dict holds one entry per distinct letter. NeetCode says
       the input is lowercase letters only, so k <= 26, which is O(1).

Gotchas:
    - Different lengths -> return False right away.
    - Two empty strings are anagrams of each other -> True. Don't add a
      special "empty means False" check.
    - Use .get(char, 0) so the first time you see a letter doesn't raise
      a KeyError.

Alternatives:
    - Counter: return Counter(s) == Counter(t). Same O(n) time, O(k) space,
      but it may not be accepted in an interview because it hides the work.
    - Sort and compare: return sorted(s) == sorted(t).
      O(n log n) time, O(n) space (sorted() builds new lists).
    - One dict: add 1 for each letter in s, subtract 1 for each letter in t,
      then check that every count is 0. O(n) time, O(k) space.
    - Array of 26 counts: counts[ord(c) - ord("a")]. O(n) time, O(1) space.
      Only works for lowercase letters.
"""


def is_anagram(s: str, t: str) -> bool:
    """
    Return True if s and t contain the same letters with the same counts.

        Input: s = "racecar", t = "carrace"  ->  True
    """
    if len(s) != len(t):
        return False

    count_s, count_t = {}, {}

    for char in s:
        count_s[char] = count_s.get(char, 0) + 1

    for char in t:
        count_t[char] = count_t.get(char, 0) + 1

    # This costs O(k) not O(n) where k is 26 for the 26 letters in the alphabet.
    return count_s == count_t


if __name__ == "__main__":
    assert is_anagram(s="racecar", t="carrace") is True
    assert is_anagram(s="jar", t="jam") is False
    assert is_anagram(s="jams", t="j") is False
    assert is_anagram(s="", t="jam") is False
    assert is_anagram(s="", t="") is True
    print("All tests passed")
