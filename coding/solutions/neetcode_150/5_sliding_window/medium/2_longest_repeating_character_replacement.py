"""
Problem: Longest Repeating Character Replacement
Link:
    https://neetcode.io/problems/longest-repeating-substring-with-replacement

Given a string s of uppercase English letters and an integer k, you may
replace up to k characters with any other uppercase letter. Return the
length of the longest substring containing only one distinct character.

    s = "XYYX",    k = 2  ->  4   (replace both X's, or both Y's)
    s = "AAABABB", k = 1  ->  5   ("AAAAA" or "BBBBB")

Constraints:
    1 <= len(s) <= 100,000
    0 <= k <= len(s)
    s consists of only uppercase English characters.

Approach (variable-size sliding window + counts):
    A window is valid if we can make it all one character with at most k
    replacements. The cheapest plan is to keep the most frequent char and
    replace everything else, so:

        replacements needed = window size - max_freq   (must be <= k)

    For each `right`, add s[right] to `counts` and update max_freq. While
    the window needs more than k replacements, drop s[left] and move
    `left` forward. Then update longest with the window size.

        s = "AAABABB", k = 1

        right  char  window    max_freq  size - max_freq  longest
        0      A     A         1         0                1
        1      A     AA        2         0                2
        2      A     AAA       3         0                3
        3      B     AAAB      3         1                4
        4      A     AAABA     4         1                5
        5      B     AAABAB    4         2 -> drop A      5
        6      B     ABABB     4         2 -> drop A      5

Time:  O(n) — each character enters and leaves the window at most once;
       updating counts and max_freq is O(1).
Space: O(1) — `counts` holds at most 26 uppercase letters.

Gotchas:
    - max_freq is never decreased when shrinking, so it can be stale
      (too high). That's fine: a stale max_freq only stops the window
      from shrinking below its best size so far, and longest only grows
      when a char truly reaches a new higher frequency.
    - Window size is right - left + 1 (inclusive on both ends).
    - k = 0 -> answer is the longest run of one character.

Alternatives:
    - Recompute max(counts.values()) each step instead of tracking a
      running max_freq — O(26n) = O(n) time, O(1) space; easier to
      reason about.
    - Try each letter as the target: for each of 26 letters, slide a
      window allowing at most k non-target chars — O(26n) time, O(1)
      space.
    - Brute force: check every substring — O(n^2) time, O(1) space.
"""


def longest_repeating_char_replacement(s: str, k: int) -> int:
    """
    Return the longest one-char substring length after <= k replacements.

        Input: s = "AAABABB", k = 1  ->  5
    """
    counts: dict[str, int] = {}
    longest = 0
    max_freq = 0
    left = 0

    for right in range(len(s)):
        counts[s[right]] = counts.get(s[right], 0) + 1
        max_freq = max(max_freq, counts[s[right]])

        # Shrink until the non-majority chars fit in k replacements
        while (right - left + 1) - max_freq > k:
            counts[s[left]] -= 1
            left += 1

        longest = max(longest, right - left + 1)

    return longest


if __name__ == "__main__":
    assert longest_repeating_char_replacement("XYYX", 2) == 4
    assert longest_repeating_char_replacement("AAABABB", 1) == 5
    assert longest_repeating_char_replacement("ABAB", 2) == 4
    assert longest_repeating_char_replacement("AABABBA", 1) == 4
    assert longest_repeating_char_replacement("ABCD", 0) == 1
    assert longest_repeating_char_replacement("A", 0) == 1
    assert longest_repeating_char_replacement("AAAA", 2) == 4
    print("All tests passed")
