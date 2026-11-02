"""
Problem: Longest Consecutive Sequence
Link: https://neetcode.io/problems/longest-consecutive-sequence

REVISIT

Given an integer array nums, return the length of the longest run of
consecutive numbers (each exactly 1 greater than the last). The numbers
can be anywhere in the array. Must run in O(n) time.

    Input: nums = [2, 20, 4, 10, 3, 4, 5]     ->  4    ([2, 3, 4, 5])
    Input: nums = [0, 3, 2, 5, 4, 6, 1, 1]    ->  7    ([0, 1, ..., 6])

Constraints:
    0 <= nums.length <= 100,000
    -10^9 <= nums[i] <= 10^9

Approach (hash set + only count from sequence starts):
    Put the numbers on a number line. Every sequence has a start: a number
    with no left neighbor (num - 1 isn't in the array).

        2  3  4  5  .  .  .  .  10  .  .  ...  20
        ^ start                 ^ start        ^ start

    Put everything in a set for O(1) lookups. For each start, count up
    (num, num + 1, num + 2, ...) while the next number is in the set. Keep
    only the longest length; no need to store the sequences themselves.

Time:  O(n) — building the set is O(n). Each number is counted by the
       while loop at most once, because counting only begins at a start.
       So the total work is about 2n.
Space: O(n) — the set of unique numbers.

Gotchas:
    - Loop over the set, not nums. With duplicates in nums, a start like
      1 in [1, 1, 1, 2, 3, ...] would be counted from again for every
      copy, which can make it O(n^2).
    - Empty input returns 0.
    - Duplicates don't extend a sequence ([1, 2, 2, 3] -> 3); the set
      removes them.
    - Negatives work the same way.

Alternatives:
    - Sort, then walk the array, tracking the current run length. Reset
      it when there's a gap and skip duplicates (don't reset on them).
      O(n log n) time, O(1) or O(n) space depending on the sort.
"""
from typing import List


def longest_consecutive_sequence(nums: List[int]) -> int:
    """
    Return the length of the longest run of consecutive numbers in nums.

        Input: [2, 20, 4, 10, 3, 4, 5]  ->  4    ([2, 3, 4, 5])
    """
    unique = set(nums)
    longest = 0

    for num in unique:
        if (num - 1) not in unique:  # num starts a sequence
            length = 0
            while num + length in unique:
                length += 1
            longest = max(longest, length)

    return longest


if __name__ == "__main__":
    assert longest_consecutive_sequence([2, 20, 4, 10, 3, 4, 5]) == 4
    assert longest_consecutive_sequence([0, 3, 2, 5, 4, 6, 1, 1]) == 7
    assert longest_consecutive_sequence([1]) == 1
    assert longest_consecutive_sequence([-1, 0, 1, 8, 9]) == 3
    assert longest_consecutive_sequence([]) == 0
    # Duplicates don't extend the sequence.
    assert longest_consecutive_sequence([1, 2, 2, 3]) == 3
    print("All tests passed")
