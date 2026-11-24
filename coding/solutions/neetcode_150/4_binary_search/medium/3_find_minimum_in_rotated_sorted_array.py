"""
Problem: Find Minimum in Rotated Sorted Array
Link: https://neetcode.io/problems/find-minimum-in-rotated-sorted-array/question

nums was sorted in ascending order (all values unique), then rotated
between 1 and n times. Return the minimum element in O(log n) time.

    [1, 2, 3, 4, 5, 6] rotated 4 times  ->  [3, 4, 5, 6, 1, 2]
    [1, 2, 3, 4, 5, 6] rotated 6 times  ->  [1, 2, 3, 4, 5, 6]

    nums = [3, 4, 5, 6, 1, 2]  ->  1
    nums = [4, 5, 0, 1, 2, 3]  ->  0
    nums = [4, 5, 6, 7]        ->  4

Approach (binary search for the pivot):
    A rotated array is two sorted halves; the minimum is the first value
    of the right half (the pivot). Compare mid to the left end of the
    current window to tell which half mid is in:
        - nums[left] < nums[right]  ->  window is already sorted, so
                                        nums[left] is its min; stop.
        - nums[mid] >= nums[left]   ->  mid is in the left half, the
                                        pivot is to the right:
                                        left = mid + 1
        - nums[mid] <  nums[left]   ->  mid is in the right half, the
                                        pivot is mid or to its left:
                                        right = mid - 1
    Track the smallest nums[mid] seen, since the search can step past
    the pivot.

        nums = [3, 4, 5, 6, 1, 2]

        left  right  mid  nums[mid]  res  move
        0     5      2    5          3    5 >= 3  ->  left = 3
        3     5      4    1          1    1 < 6   ->  right = 3
        3     3      3    6          1    6 >= 6  ->  left = 4
        loop ends                         ->  return 1

Time:  O(log n) — the window halves each step.
Space: O(1) — only a few pointers.

Gotchas:
    - Use >=, not >, in nums[mid] >= nums[left]. When the window is two
      elements, mid == left, and > would wrongly move right.
    - Update res on every mid, not just when moving right; the right
      = mid - 1 step skips past mid.
    - Not rotated at all (or rotated n times) is handled by the sorted
      window check on the first pass.
    - Single element: the loop runs once and returns it.

Alternatives:
    - Linear scan / min(nums) — O(n) time, O(1) space.
"""
from typing import List


def find_min(nums: List[int]) -> int:
    """
    Return the minimum of a rotated sorted array of unique values.

        Input: [3, 4, 5, 6, 1, 2]  ->  1
    """
    left, right = 0, len(nums) - 1
    res = nums[0]

    while left <= right:
        if nums[left] < nums[right]:
            res = min(res, nums[left])
            break

        mid = (left + right) // 2
        res = min(res, nums[mid])

        if nums[mid] >= nums[left]:
            left = mid + 1
        else:
            right = mid - 1

    return res


if __name__ == "__main__":
    assert find_min([3, 4, 5, 6, 1, 2]) == 1
    assert find_min([4, 5, 0, 1, 2, 3]) == 0
    assert find_min([4, 5, 6, 7]) == 4
    assert find_min([2, 1]) == 1
    assert find_min([1]) == 1
    assert find_min([5, 1, 2, 3, 4]) == 1
    print("All tests passed")
