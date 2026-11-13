"""
Problem: Search in Rotated Sorted Array
Link: https://neetcode.io/problems/find-target-in-rotated-sorted-array/question

nums was sorted in ascending order (all values unique), then rotated
between 1 and n times. Return the index of target in nums, or -1 if it
is not present, in O(log n) time.

    [1, 2, 3, 4, 5, 6] rotated 4 times  ->  [3, 4, 5, 6, 1, 2]
    [1, 2, 3, 4, 5, 6] rotated 6 times  ->  [1, 2, 3, 4, 5, 6]

    nums = [3, 4, 5, 6, 1, 2], target = 1  ->  4
    nums = [3, 5, 6, 0, 1, 2], target = 4  ->  -1

Approach (binary search on the sorted half):
    A rotated array is two sorted halves split at a pivot. At any mid,
    at least one side of mid is fully sorted. Find which one, then check
    whether target falls inside that sorted side's range:
        - nums[mid] >= nums[left]  ->  mid is in the left half, so
                                       nums[left..mid] is sorted.
            target in [nums[left], nums[mid])  ->  right = mid - 1
            otherwise                          ->  left = mid + 1
        - nums[mid] <  nums[left]  ->  mid is in the right half, so
                                       nums[mid..right] is sorted.
            target in (nums[mid], nums[right]] ->  left = mid + 1
            otherwise                          ->  right = mid - 1

        nums = [3, 4, 5, 6, 1, 2], target = 1

        left  right  mid  nums[mid]  move
        0     5      2    5          left half, 1 < 3   ->  left = 3
        3     5      4    1          found              ->  return 4

Time:  O(log n) — the window halves each step.
Space: O(1) — only a few pointers.

Gotchas:
    - Use >=, not >, in nums[mid] >= nums[left]. When the window is two
      elements, mid == left, and > would treat the left half as unsorted.
    - Check nums[mid] == target first, so the range checks can use
      strict comparisons against nums[mid].
    - Compare against nums[left] / nums[right] (window ends), not
      nums[0] / nums[-1], since the window shrinks.
    - Not rotated (or rotated n times) works as a plain binary search.

Alternatives:
    - Linear scan — O(n) time, O(1) space.
    - Find the pivot first (see Find Minimum in Rotated Sorted Array),
      then binary search the correct half — O(log n) time, O(1) space.
"""

from typing import List


def search(nums: List[int], target: int) -> int:
    """
    Return the index of target in a rotated sorted array, or -1.

        Input: [3, 4, 5, 6, 1, 2], target = 1  ->  4
    """
    left, right = 0, len(nums) - 1

    while left <= right:
        mid = (left + right) // 2
        if nums[mid] == target:
            return mid

        # Mid is in the left sorted half.
        if nums[mid] >= nums[left]:
            if target > nums[mid] or target < nums[left]:
                left = mid + 1
            else:
                right = mid - 1
        # Mid is in the right sorted half.
        else:
            if target < nums[mid] or target > nums[right]:
                right = mid - 1
            else:
                left = mid + 1

    return -1


if __name__ == "__main__":
    assert search([3, 4, 5, 6, 1, 2], 1) == 4
    assert search([3, 5, 6, 0, 1, 2], 4) == -1
    assert search([4, 5, 6, 7, 0, 1, 2], 0) == 4
    assert search([4, 5, 6, 7, 0, 1, 2], 5) == 1
    assert search([1, 2, 3, 4, 5, 6], 6) == 5
    assert search([3, 1], 1) == 1
    assert search([1], 1) == 0
    assert search([1], 0) == -1
    print("All tests passed")
