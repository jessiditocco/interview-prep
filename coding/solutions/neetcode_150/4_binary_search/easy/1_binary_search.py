"""
Problem: Binary Search
Link: https://neetcode.io/problems/binary-search/question

Given a sorted (ascending) array of distinct integers nums and a target,
return the index of target in nums, or -1 if it isn't there. Must run in
O(log n) time.

    nums = [-1, 0, 2, 4, 6, 8], target = 4  ->  3
    nums = [-1, 0, 2, 4, 6, 8], target = 3  ->  -1

Constraints:
    1 <= len(nums) <= 10^4
    -10^4 < nums[i], target < 10^4
    All integers in nums are unique.

Approach (classic binary search):
    Keep low/high pointers around the search space, starting with the
    whole array. Each step, check the middle element:
        - nums[mid] > target  ->  target is on the left:  high = mid - 1
        - nums[mid] < target  ->  target is on the right: low = mid + 1
        - nums[mid] == target ->  return mid
    If low passes high, the search space is empty: return -1.

        nums = [-1, 0, 2, 4, 6, 8], target = 4

        low  high  mid  nums[mid]  move
        0    5     2    2          2 < 4  ->  low = 3
        3    5     4    6          6 > 4  ->  high = 3
        3    3     3    4          found  ->  return 3

Time:  O(log n) — the search space halves every iteration.
Space: O(1) — only a few pointers.

Gotchas:
    - Loop while low <= high, not <. When low == high there's still
      one element left to check.
    - Move to mid - 1 / mid + 1, not mid. mid was already checked, and
      keeping it can cause an infinite loop.
    - Use // for mid. An index must be an integer.
    - In languages with fixed-size ints, low + high can overflow; use
      low + (high - low) // 2. Python ints don't overflow.

Alternatives:
    - Linear scan — O(n) time, O(1) space (fails the O(log n) rule).
    - bisect.bisect_left(nums, target), then check the index —
      O(log n) time, O(1) space.
"""
from typing import List


def binary_search(nums: List[int], target: int) -> int:
    """
    Return the index of target in sorted nums, or -1 if it's missing.

        Input: nums=[-1, 0, 2, 4, 6, 8], target=4  ->  3
    """
    low, high = 0, len(nums) - 1

    while low <= high:
        mid = (low + high) // 2

        if nums[mid] > target:
            high = mid - 1
        elif nums[mid] < target:
            low = mid + 1
        else:
            return mid

    return -1


if __name__ == "__main__":
    assert binary_search([-1, 0, 2, 4, 6, 8], 4) == 3
    assert binary_search([-1, 0, 2, 4, 6, 8], 3) == -1
    assert binary_search([-1, 0, 2, 4, 6, 8], -1) == 0
    assert binary_search([-1, 0, 2, 4, 6, 8], 8) == 5
    assert binary_search([-1, 0, 2, 4, 6, 8], 9) == -1
    assert binary_search([5], 5) == 0
    assert binary_search([5], 2) == -1
    print("All tests passed")
