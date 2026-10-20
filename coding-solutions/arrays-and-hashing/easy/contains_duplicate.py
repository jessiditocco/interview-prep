"""
Problem: Contains Duplicate
Link: https://neetcode.io/problems/duplicate-integer

Given an integer array nums, return True if any value appears more than once
in the array, otherwise return False.

    Input: nums = [1, 2, 3, 3]  ->  True
    Input: nums = [1, 2, 3, 4]  ->  False

Approach:
    Use a set to remember every number we've already seen. For each number,
    if it's already in the set, it's a duplicate, so return True right away.
    Otherwise add it and keep going. If we finish the loop, there are no
    duplicates.

Time:  O(n) — one pass over nums, and each set lookup/add is O(1) average.
Space: O(n) — in the worst case (no duplicates) every number goes in the set.

Gotchas:
    - Empty list or a single item -> False (the loop never finds a match).
    - Worst case is when there are NO duplicates: we look at every item.
    - Set lookups are O(1) on average, not guaranteed (O(n) if everything
      collides).

Alternatives:
    - Brute force: compare every item against every other item.
      O(n^2) time, O(1) space.
    - Sort, then check whether any item equals the one before it.
      O(n log n) time, O(1) extra space if sorted in place (Python's sort can
      use up to O(n) internally). Slower than the set, but uses less memory.
    - One-liner: len(set(nums)) != len(nums).
      O(n) time, O(n) space, but always builds the whole set. It can't stop
      early when it finds a duplicate the way the loop does.
"""


def has_duplicate(nums: list[int]) -> bool:
    """
    Given an integer array nums, return True if any value appears
    more than once in the array, otherwise return False.

        Input: nums = [1, 2, 3, 3]  ->  True
        Input: nums = [1, 2, 3, 4]  ->  False
    """
    seen = set()
    for n in nums:
        if n in seen:
            return True
        seen.add(n)
    return False


if __name__ == "__main__":
    assert has_duplicate(nums=[1, 2, 3, 3]) is True
    assert has_duplicate(nums=[1, 2, 3, 4]) is False
    assert has_duplicate(nums=[]) is False
    assert has_duplicate(nums=[7]) is False
    print("All tests passed")
