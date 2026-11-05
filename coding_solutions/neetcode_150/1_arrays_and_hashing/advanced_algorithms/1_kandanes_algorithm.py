"""
Kadane's Algorithm
A technique for finding the largest sum of any contiguous subarray in one
pass. The idea: walk left to right keeping a running sum, and drop that
running sum whenever it goes negative, because a negative prefix can only
make whatever comes next smaller.

Problem: Maximum Subarray
Link: https://neetcode.io/problems/maximum-subarray

Given an integer array `nums`, find the non-empty subarray with the largest
sum and return that sum.

    Input: nums = [4, -1, 2, -7, 3, 4]  ->  7   (subarray [3, 4])
    Input: nums = [-3, -1, -2]          ->  -1  (subarray [-1])

Approach (Kadane's, one pass):
    Keep `curr_sum` (best sum of a subarray ending here) and `max_sum`.
    For each num:
        - If `curr_sum` is negative, reset it to 0 (start fresh at num).
        - Add num to `curr_sum`.
        - Update `max_sum` if `curr_sum` is bigger.
    All the earlier elements collapse into a single number, `curr_sum`.
    If that number is negative, carrying it forward only hurts.

        num:       4   -1    2   -7    3    4
        curr_sum:  4    3    5   -2    3    7   (-2 resets before 3)
        max_sum:   4    4    5    5    5    7

Time:  O(n) — one pass through the array.
Space: O(1) — just two running numbers.

Gotchas:
    - The subarray must be non-empty. If every number is negative, the
      answer is the least negative number, not 0.
    - So start `max_sum` at nums[0], not 0.
    - Reset to 0 BEFORE adding num, so a single number is always a
      candidate.

Alternatives:
    - Brute force: for each start index i, extend to every end index j,
      keeping a running sum and tracking the max — O(n^2) time, O(1) space.
"""
from typing import List


def kandanes_brute_force(nums: List[int]) -> int:
    """O(n^2)."""
    max_sum = nums[0]

    for i in range(len(nums)):
        curr_sum = 0
        for j in range(i, len(nums)):
            curr_sum += nums[j]
            max_sum = max(curr_sum, max_sum)
    return max_sum


def kandanes_algorithm_two_pointer(nums: List[int]) -> int:
    """O(n).
    
    This is kind of the 2 pointer approach.
    """
    max_sum = nums[0]
    curr_sum = 0

    for num in nums:
        curr_sum = max(curr_sum, 0)
        curr_sum += num
        max_sum = max(curr_sum, max_sum)

    return max_sum


### TODO - COME BACK TO THIS AFTER WATCH SLIDING WINDOW!!!!!
    

if __name__ == "__main__":
    assert kandanes_brute_force([4, -1, 2, -7, 3, 4]) == 7
    assert kandanes_algorithm_two_pointer([4, -1, 2, -7, 3, 4]) == 7
