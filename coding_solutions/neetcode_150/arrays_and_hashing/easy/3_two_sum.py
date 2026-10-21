"""
Problem: Two Sum
Link: https://neetcode.io/problems/two-integer-sum/question?list=neetcode150

Given an array of integers nums and an integer target, return the indices
i and j such that nums[i] + nums[j] == target and i != j. Every input has
exactly one valid pair. Return the smaller index first.

    Input: nums = [3, 4, 5, 6], target = 7   ->  [0, 1]
    Input: nums = [4, 5, 6], target = 10     ->  [0, 2]
    Input: nums = [5, 5], target = 10        ->  [0, 1]

Constraints:
    2 <= nums.length <= 1000
    -10,000,000 <= nums[i], target <= 10,000,000
    Only one valid answer exists.

Approach:
    For each number, its partner (complement) must be target - num. Walk the
    list once, keeping a dict of every number seen so far -> its index. If
    the complement is already in the dict, we've found the pair. Otherwise,
    add the current number and keep going.

Time:  O(n) — one pass, and each dict lookup/insert is O(1) average.
Space: O(n) — in the worst case the pair is at the very end, so the dict
       holds up to n - 1 numbers.

Gotchas:
    - Check for the complement BEFORE adding the current number. Otherwise
      a number could pair with itself (e.g. nums = [3, 4], target = 6 would
      wrongly match 3 + 3).
    - Duplicates still work: for [5, 5], the first 5 is stored, and the
      second 5 finds it.
    - The earlier index is always the one stored in the dict, so the answer
      comes out with the smaller index first automatically.
    - The final return after the loop never runs (an answer is guaranteed),
      but the function still needs it to always return a list[int].

Alternatives:
    - Brute force: for each item, check every item after it for the
      complement. O(n^2) time, O(1) space.
    - Sort + two pointers: O(n log n) time. Sorting loses the original
      indices, so you have to store (value, index) pairs: O(n) space.
"""


def two_sum(nums: list[int], target: int) -> list[int]:
    """
    Return the indices of the two numbers in nums that add up to target.

        Input: nums = [3, 4, 5, 6], target = 7  ->  [0, 1]
    """
    seen = {}  # number -> index where we saw it

    for i, num in enumerate(nums):
        complement = target - num
        if complement in seen:
            return [seen[complement], i]
        seen[num] = i

    # Unreachable when a valid pair is guaranteed.
    return []


if __name__ == "__main__":
    assert two_sum(nums=[3, 4, 5, 6], target=7) == [0, 1]
    assert two_sum(nums=[4, 5, 6], target=10) == [0, 2]
    assert two_sum(nums=[5, 5], target=10) == [0, 1]
    assert two_sum(nums=[-1, -2, -3, -4], target=-6) == [1, 3]
    print("All tests passed")
