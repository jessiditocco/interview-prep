"""
Sliding Window (Fixed Size)

Keep two pointers, `left` and `right`, that stay at most k apart. As
`right` moves forward one step, `left` follows so the window never grows
past size k. Each step only adds one element and drops one, instead of
re-scanning the whole window.

Video: https://neetcode.io/courses/advanced-algorithms/1

Problem: Close Duplicates
Given an array `nums` and an integer `k`, return True if there are two
equal elements within a window of size k (i.e. their indices are less
than k apart).

    Input: nums = [1, 2, 3, 2, 3, 3], k = 3  ->  True   (2 at idx 1 and 3)
    Input: nums = [1, 2, 3, 1],       k = 3  ->  False  (1s are 3 apart)

Approach (sliding window + hash set):
    Keep a set `window` holding the elements currently in the window.
    For each `right`:
        - If the window is now bigger than k (right - left + 1 > k),
          remove nums[left] from the set and move `left` forward.
        - If nums[right] is already in the set, we found a duplicate.
        - Otherwise add nums[right] to the set.
    The set never holds more than k elements.

        nums = [1, 2, 3, 2, 3, 3], k = 3
        right=0: window {1}
        right=1: window {1, 2}
        right=2: window {1, 2, 3}
        right=3: too big -> drop 1 -> {2, 3}; 2 is in set -> True

    A set is enough because we only care about two occurrences. If we
    needed counts (e.g. "an element appears 3 times in the window"), use
    a hash map of element -> count instead.

Time:  O(n) — one pass; set add / remove / lookup are O(1).
Space: O(k) — the set holds at most k elements.

Gotchas:
    - Shrink BEFORE checking nums[right], so the check only looks at the
      previous k - 1 elements.
    - Remember to move `left` after removing nums[left], otherwise you
      keep trying to remove the same element (KeyError).
    - Safe to `remove` (not `discard`): if nums[left] had a duplicate
      inside the window we would already have returned True, so every
      element in the set is unique.

Alternatives:
    - Brute force: for each `left`, check the next k - 1 elements —
      O(n * k) time (O(n^2) worst case when k ~ n), O(1) space.
"""

from typing import List


def close_duplicates_brute_force(nums: List[int], k: int) -> bool:
    """
    For each left, check every right within k - 1 steps for a match.

        Input: nums = [1, 2, 3, 2, 3, 3], k = 3  ->  True
    """
    for left in range(len(nums)):
        for right in range(left + 1, min(len(nums), left + k)):
            if nums[left] == nums[right]:
                return True
    return False


def close_duplicates(nums: List[int], k: int) -> bool:
    """
    Slide a window of size k, tracking its elements in a set.

        Input: nums = [1, 2, 3, 2, 3, 3], k = 3  ->  True
    """
    window = set()  # elements in the current window, size <= k
    left = 0

    for right in range(len(nums)):
        if right - left + 1 > k:
            window.remove(nums[left])
            left += 1

        if nums[right] in window:
            return True
        window.add(nums[right])
    return False


if __name__ == "__main__":
    for solve in (close_duplicates_brute_force, close_duplicates):
        assert solve([1, 2, 3, 2, 3, 3], k=3) is True
        assert solve([1, 2, 3, 1], k=3) is False
        assert solve([1, 2, 3, 4, 5], k=3) is False
        assert solve([1, 1], k=2) is True
        assert solve([], k=3) is False
    print("All tests passed")
