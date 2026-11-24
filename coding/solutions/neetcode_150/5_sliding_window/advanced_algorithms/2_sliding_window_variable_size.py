"""
Sliding Window (Variable Size)

Keep two pointers, `left` and `right`. Grow the window by moving `right`
forward; when the window satisfies (or breaks) a condition, shrink it by
moving `left` forward. Unlike the fixed-size version, the window size
changes based on its contents.

Problem: Minimum Size Subarray Sum
Link: https://neetcode.io/problems/minimum-size-subarray-sum

Given an array of positive integers `nums` and a `target`, return the
length of the shortest contiguous subarray whose sum is >= target, or 0
if there is none.

    Input: nums = [2, 3, 1, 2, 4, 3], target = 6  ->  2   ([4, 3])
    Input: nums = [1, 1, 1],          target = 5  ->  0

Approach (sliding window + running total):
    Keep a running `total` of the window and the best `length` so far
    (starting at infinity). For each `right`:
        - Add nums[right] to the total.
        - While total >= target, the window is valid: record its length,
          then drop nums[left] and move `left` forward to try a smaller
          window.
    Return the best length, or 0 if no window was ever valid.

        nums = [2, 3, 1, 2, 4, 3], target = 6

        right  add  total  valid windows (shrinking)       length
        0      2    2      -                               inf
        1      3    5      -                               inf
        2      1    6      [2,3,1] len 3 -> total 4        3
        3      2    6      [3,1,2] len 3 -> total 3        3
        4      4    7      [1,2,4] len 3 -> total 6
                           [2,4]   len 2 -> total 4        2
        5      3    7      [4,3]   len 2 -> total 3        2

Time:  O(n) — each element is added once by `right` and removed at most
       once by `left`, so the inner while loop is O(n) in total.
Space: O(1) — only a few variables.

Gotchas:
    - Use `while`, not `if`, to shrink. One new element can make several
      smaller windows valid.
    - Update the length BEFORE removing nums[left]; the current window is
      the valid one.
    - Return 0 (not infinity) when no subarray reaches the target.
    - Only works because all values are positive: adding always grows
      the total and removing always shrinks it. With negatives, use
      prefix sums instead.

Alternatives:
    - Brute force: try every start and extend until the sum hits the
      target — O(n^2) time, O(1) space.
    - Prefix sums + binary search — O(n log n) time, O(n) space.
"""

from typing import List


def shortest_subarray(nums: List[int], target: int) -> int:
    """
    Return the length of the shortest subarray with sum >= target.

        Input: nums = [2, 3, 1, 2, 4, 3], target = 6  ->  2
    """
    total = 0
    length = float("inf")
    left = 0
    right = 0

    while right < len(nums):
        total += nums[right]

        while total >= target:
            length = min(length, right - left + 1)
            total = total - nums[left]
            left += 1

        right += 1

    return int(length) if length < float("inf") else 0


if __name__ == "__main__":
    assert shortest_subarray([2, 3, 1, 2, 4, 3], 6) == 2
    assert shortest_subarray([1, 4, 4], 4) == 1
    assert shortest_subarray([1, 1, 1, 1, 1], 5) == 5
    assert shortest_subarray([1, 1, 1], 5) == 0
    assert shortest_subarray([], 3) == 0
    print("All tests passed")
