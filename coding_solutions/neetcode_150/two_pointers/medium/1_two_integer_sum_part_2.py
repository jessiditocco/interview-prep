"""
Problem: Two Integer Sum II
Link: https://neetcode.io/problems/two-integer-sum-ii

REVISIT

Given an array of integers `numbers` sorted in non-decreasing order, return
the 1-indexed positions [index1, index2] of the two numbers that add up to
`target`, with index1 < index2. You can't use the same element twice.
There is always exactly one valid answer. Must use O(1) extra space.

    Input: numbers = [1, 2, 3, 4], target = 3  ->  [1, 2]

Constraints:
    2 <= numbers.length <= 30000
    -1000 <= numbers[i] <= 1000
    -1000 <= target <= 1000

Approach (two pointers, outside in):
    Start `left` at the smallest number and `right` at the largest.
        - Sum too big   -> move `right` left to make it smaller.
        - Sum too small -> move `left` right to make it bigger.
        - Sum == target -> found it.
    The array is sorted, so each move safely rules out one number.

        [1, 3, 4, 6, 7, 11], target = 8
         ^               ^   1 + 11 = 12 > 8, move right in
         ^            ^      1 + 7  = 8      ->  [1, 5]

Why it works (each move rules out one number for good):
    - Sum too big: numbers[right] is too big even with the smallest
      number left. Every other partner is the same or bigger, so it
      can't be in the answer. Drop it.
    - Sum too small: numbers[left] is too small even with the largest
      number left. Every other partner is the same or smaller, so it
      can't be in the answer. Drop it.
    - We never skip the answer pair (i, j). If left reaches i first,
      right is at j or further right, so sums are >= target and only
      right moves. The same goes in reverse if right reaches j first.
    - Needs sorted input. Unsorted, "too big" says nothing about the
      other numbers, so you need a hash map or O(n^2) brute force.
    One-liner: sorted means the extremes bound every sum. If the
    largest is too big with the smallest, it's too big with
    everything, so throw it out.

Time:  O(n) — each step moves one pointer inward, so at most n steps.
Space: O(1) — just two pointers.

Gotchas:
    - Answer is 1-indexed: return [left + 1, right + 1].
    - Too small means move `left` up, not `right`. `right` only ever
      moves down (left).
    - Use left < right so the same element is never used twice.
    - Works with negatives and duplicates, e.g. [2, 3, 3, 5, 6], 6.

Alternatives:
    - Hash map: store each number's index, then for each number check
      whether target - number has been seen. O(n) time, O(n) space, so
      it breaks the O(1) space rule (and ignores that the input is
      sorted).
    - Brute force: for each number, scan the rest for its complement.
      O(n^2) time, O(1) space.
"""
from typing import List


def two_integer_sum_two_pointer(numbers: List[int], target: int) -> List[int]:
    """
    Return the 1-indexed positions of the two numbers that sum to target.

        Input: numbers = [1, 3, 4, 6, 7, 11], target = 8  ->  [1, 5]
    """
    left = 0
    right = len(numbers) - 1

    while left < right:
        total = numbers[left] + numbers[right]
        if total == target:
            break
        if total < target:
            left += 1
        else:
            right -= 1

    return [left + 1, right + 1]


if __name__ == "__main__":
    assert two_integer_sum_two_pointer([1, 2, 3, 4], 3) == [1, 2]
    assert two_integer_sum_two_pointer([2, 3, 3, 5, 6], 6) == [2, 3]
    assert two_integer_sum_two_pointer([4, 5], target=9) == [1, 2]
    assert two_integer_sum_two_pointer([-3, -4, 0, 6, 7], target=-7) == [1, 2]
    assert two_integer_sum_two_pointer([1, 3, 4, 6, 7, 11], 8) == [1, 5]
    print("All tests passed")
