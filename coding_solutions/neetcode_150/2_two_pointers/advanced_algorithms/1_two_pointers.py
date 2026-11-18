"""
Two Pointers
Walk through an array or string with two indexes at once instead of one.
Each step, look at the two values, decide which pointer to move, and move
it. Many "check every pair" problems (O(n^2)) become a single pass (O(n)),
because every move rules something out for good and no pointer ever goes
backward.

The three shapes:
    - Opposite ends: left = 0, right = n - 1, move toward each other.
      (Valid Palindrome, Two Sum II, Container With Most Water, 3Sum)
    - Same direction (slow / fast): both start at 0. Fast scans ahead,
      slow marks where to write or what to keep.
      (Remove Duplicates, Move Zeroes)
    - Two inputs: one pointer per array, move whichever is "behind".
      (Merge Sorted Arrays, Is Subsequence)

        Opposite ends       Same direction      Two inputs
        [a, b, c, d, e]     [a, b, c, d, e]     [1, 4, 7]  [2, 3, 9]
         ^           ^       ^  ^                ^          ^
         L ->     <- R       S  F ->             i          j

Template (opposite ends):
    left, right = 0, len(nums) - 1
    while left < right:
        if <left side can't be part of the answer>:
            left += 1
        elif <right side can't be part of the answer>:
            right -= 1
        else:
            left += 1
            right -= 1

    The whole problem is the rule for WHICH pointer to move:
        - Valid Palindrome:   skip junk chars; if both match, move both.
        - Two Sum II:         sum too big -> right -= 1, too small ->
                              left += 1.
        - Container W/ Water: move the shorter bar inward.
        - 3Sum:               fix one number, Two Sum II on the rest.

When to reach for it:
    - "Palindrome", "reverse", "mirror"                 -> opposite ends
    - Sorted array + find a pair / triplet with a sum   -> opposite ends
    - "Maximize area / distance between two items"      -> opposite ends
    - "In place", "O(1) extra space", "remove dupes"    -> same direction
    - Two sorted lists to combine or compare            -> two inputs
    - Brute force is "check every pair"                 -> try it first
    Unsorted and order doesn't matter? Sorting first (O(n log n)) often
    unlocks two pointers (the trick in 3Sum).

Gotchas:
    - left < right, not <=. When they meet on the same index there's
      nothing left to compare.
    - Skip one pointer at a time, then `continue`, so you never compare
      something you meant to skip.
    - Every step must move at least one pointer, or the loop never ends.
    - The "sum too big -> move right" rule only works on SORTED input.
    - Duplicates (3Sum): after a match, skip repeated values.

Example: Valid Palindrome
Link: https://neetcode.io/problems/is-palindrome

Given a string s, return True if it reads the same forward and backward,
ignoring case and any non-alphanumeric characters.

    Input: s = "Was it a car or a cat I saw?"  ->  True
    Input: s = "tab a cat"                     ->  False

A palindrome mirrors around its middle, so compare the first char with the
last, the second with the second-to-last, and so on.

        "tab a cat"
         ^       ^   t == t, move both in
          ^     ^    a == a
           ^   ^     b != c  ->  False

Time:  O(n) — each pointer only moves inward.
Space: O(1) — just two pointers.

    vs. cleaned == cleaned[::-1]: also O(n) time, but O(n) space for the
    cleaned copy and its reverse.

Example: Two Sum on a sorted array
Given a sorted array nums and a target, return the indices of the two
elements that sum to target. Assume exactly one answer exists.

    Input: nums = [-1, 2, 3, 4, 7, 9], target = 7  ->  [2, 3]   (3 + 4)

Start at both ends and compare the sum to target:
    - Sum too big   -> move right in (the only way to get smaller).
    - Sum too small -> move left in (the only way to get bigger).
    - Sum == target -> done.
Each move is safe because the array is sorted. If nums[left] + nums[right]
is too big, nums[right] is too big with every remaining left (they're all
>= nums[left]), so right can be dropped for good. Same idea for left.

        [-1, 2, 3, 4, 7, 9], target = 7
          ^              ^   -1 + 9 = 8 > 7   ->  right -= 1
          ^           ^      -1 + 7 = 6 < 7   ->  left += 1
             ^        ^       2 + 7 = 9 > 7   ->  right -= 1
             ^     ^          2 + 4 = 6 < 7   ->  left += 1
                ^  ^          3 + 4 = 7       ->  [2, 3]

Time:  O(n) — each step drops one element, so at most n - 1 steps.
Space: O(1) — just two pointers.

    vs. hash map (Two Sum on unsorted input): O(n) time, O(n) space.
    vs. brute force (every pair): O(n^2) time, O(1) space.
"""
from typing import List


def is_valid_palindrome(s: str) -> bool:
    """
    Return True if s is a palindrome, ignoring case and non-alphanumerics.

        Input: "Was it a car or a cat I saw?"  ->  True
    """
    left = 0
    right = len(s) - 1

    while left < right:
        if not s[left].isalnum():
            left += 1
            continue
        if not s[right].isalnum():
            right -= 1
            continue

        if s[left].lower() != s[right].lower():
            return False
        left += 1
        right -= 1

    return True


def two_sum_sorted(nums: List[int], target: int) -> List[int]:
    """
    Return the indices of the two numbers in sorted nums that sum to target.

        Input: [-1, 2, 3, 4, 7, 9], target = 7  ->  [2, 3]
    """
    left, right = 0, len(nums) - 1

    while left < right:
        curr_sum = nums[left] + nums[right]
        if curr_sum > target:
            right -= 1
        elif curr_sum < target:
            left += 1
        else:
            return [left, right]

    return []


if __name__ == "__main__":
    assert two_sum_sorted([-1, 2, 3, 4, 7, 9], 7) == [2, 3]
    assert two_sum_sorted([1, 2, 3, 4], 3) == [0, 1]
    assert two_sum_sorted([2, 7, 11, 15], 26) == [2, 3]
    assert two_sum_sorted([1, 2, 3], 100) == []
    assert is_valid_palindrome("Was it a car or a cat I saw?") is True
    assert is_valid_palindrome("tab a cat") is False
    assert is_valid_palindrome("a") is True
    assert is_valid_palindrome("?!") is True
    assert is_valid_palindrome("0P") is False
    print("All tests passed")
