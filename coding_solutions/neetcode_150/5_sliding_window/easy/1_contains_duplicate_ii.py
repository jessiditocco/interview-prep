"""
Problem: Contains Duplicate II
Link: https://neetcode.io/problems/contains-duplicate-ii/question

Given an integer array nums and an integer k, return True if there are
two distinct indices i and j with nums[i] == nums[j] and
abs(i - j) <= k, otherwise return False.

    nums = [1, 2, 3, 1], k = 3  ->  True
    nums = [2, 1, 2], k = 1     ->  False

Constraints:
    1 <= len(nums) <= 10^5
    -10^9 <= nums[i] <= 10^9
    0 <= k <= 10^5

Approach (fixed-size sliding window + set):
    Keep a set of the last k values seen (indices left..right-1). For
    each new index right:
        - If the window has grown past k (right - left > k), drop
          nums[left] from the set and move left forward.
        - If nums[right] is already in the set, a duplicate exists
          within distance k: return True.
        - Otherwise add nums[right] to the set.

        nums = [1, 2, 3, 1], k = 3

        right  left  window before check  nums[right]  result
        0      0     {}                   1            add
        1      0     {1}                  2            add
        2      0     {1, 2}               3            add
        3      0     {1, 2, 3}            1            found -> True

Time:  O(n) — each element is added and removed from the set at most
       once, with O(1) set operations.
Space: O(min(n, k)) — the set never holds more than k values.

Gotchas:
    - Shrink the window *before* checking, so the set only holds
      indices within distance k of right.
    - set.remove is safe: values in the window are always unique,
      because a repeat would already have returned True.
    - k = 0 means no two distinct indices qualify; the window stays
      empty and the answer is always False.

Alternatives:
    - Hash map of value -> last index seen; return True if
      i - last[nums[i]] <= k — O(n) time, O(n) space.
    - Brute force: compare each pair within distance k —
      O(n * k) time, O(1) space.
"""
from typing import List


def contains_nearby_duplicate(nums: List[int], k: int) -> bool:
    """
    Return True if two equal values sit at most k indices apart.

        Input: nums=[1, 2, 3, 1], k=3  ->  True
    """
    window = set()
    left = 0

    for right in range(len(nums)):
        # Shrink the window if it has grown past size k.
        if right - left > k:
            window.remove(nums[left])
            left += 1

        if nums[right] in window:
            return True
        window.add(nums[right])

    return False


if __name__ == "__main__":
    assert contains_nearby_duplicate([1, 2, 3, 1], 3) is True
    assert contains_nearby_duplicate([2, 1, 2], 1) is False
    assert contains_nearby_duplicate([1, 0, 1, 1], 1) is True
    assert contains_nearby_duplicate([1, 2, 3, 1, 2, 3], 2) is False
    assert contains_nearby_duplicate([1, 1], 0) is False
    assert contains_nearby_duplicate([1], 5) is False
    print("All tests passed")
