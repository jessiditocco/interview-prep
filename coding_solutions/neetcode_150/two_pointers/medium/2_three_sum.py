"""
Problem: 3Sum
Link: https://neetcode.io/problems/three-integer-sum

REVISIT

Given an integer array nums, return all triplets [nums[i], nums[j], nums[k]]
with distinct indices i, j, k where the three numbers sum to 0. The output
must not contain duplicate triplets. Order doesn't matter.

    Input: nums = [-1, 0, 1, 2, -1, -4]  ->  [[-1, -1, 2], [-1, 0, 1]]
    Input: nums = [0, 1, 1]              ->  []
    Input: nums = [0, 0, 0]              ->  [[0, 0, 0]]

Constraints:
    3 <= nums.length <= 3000
    -10^5 <= nums[i] <= 10^5

Approach (sort, fix one number, two pointers on the rest):
    Sort the array. For each number, fix it and run Two Sum II on the
    numbers to its right, looking for a pair that sums to -num.
        - Sum too small -> move `left` right.
        - Sum too big   -> move `right` left.
        - Sum == 0      -> record it, move both pointers in, then skip
                           any repeats of the new left value.
    Skip a fixed number if it's the same as the one before it, so the
    same triplet isn't found twice.

        [-4, -1, -1, 0, 1, 2]
          ^   ^            ^   -4 + -1 + 2 = -3, too small, left++
          ...                  no match for -4
              ^   ^        ^   -1 + -1 + 2 = 0  ->  [-1, -1, 2]
              ^      ^  ^      -1 +  0 + 1 = 0  ->  [-1, 0, 1]
                  ^            same as previous fixed number, skip

Time:  O(n^2) — sorting is O(n log n), then for each of the n fixed
       numbers the two pointers do one O(n) pass.
Space: O(1) extra besides the output (Python's sort uses up to O(n)
       internally).

Gotchas:
    - Skip duplicate fixed numbers by comparing to nums[i - 1], not
      nums[i + 1], or you'd skip the [-1, -1, 2] case.
    - After a match, keep looping. The same fixed number can be part
      of more than one triplet.
    - After a match, move both pointers. With the same left and fixed
      number, only one right value can make 0.
    - Skipping duplicate left values is enough. Once left is a new
      value, the right value that pairs with it must be new too.
    - nums.sort() sorts the caller's list in place.

Alternatives:
    - Brute force: three nested loops plus a set to remove duplicate
      triplets. O(n^3) time.
    - Early exit: once the fixed number is > 0, break. All numbers
      after it are positive too, so nothing can sum to 0. Same Big O,
      just faster in practice.
"""
from typing import List


def three_sum(nums: List[int]) -> List[List[int]]:
    """
    Return all unique triplets in nums that sum to 0.

        Input: [-1, 0, 1, 2, -1, -4]  ->  [[-1, -1, 2], [-1, 0, 1]]
    """
    res = []
    nums.sort()

    for i, num in enumerate(nums):
        # Same fixed number as last time would find the same triplets.
        if i > 0 and num == nums[i - 1]:
            continue

        left, right = i + 1, len(nums) - 1

        while left < right:
            total = num + nums[left] + nums[right]
            if total < 0:
                left += 1
            elif total > 0:
                right -= 1
            else:
                res.append([num, nums[left], nums[right]])

                # Keep looking: this fixed number may be in more triplets.
                # Move both in, since this left and right only pair with
                # each other.
                left += 1
                right -= 1

                # Skipping repeated left values is enough to avoid
                # duplicate triplets.
                while left < right and nums[left] == nums[left - 1]:
                    left += 1

    return res


if __name__ == "__main__":
    assert three_sum([-1, 0, 1, 2, -1, -4]) == [[-1, -1, 2], [-1, 0, 1]]
    assert three_sum([0, 1, 1]) == []
    assert three_sum([0, 0, 0]) == [[0, 0, 0]]
    assert three_sum([0, 0, 0, 0]) == [[0, 0, 0]]
    assert three_sum([-2, 0, 0, 2, 2]) == [[-2, 0, 2]]
    print("All tests passed")
