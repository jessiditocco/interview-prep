"""
Problem: Container With Most Water
Link: https://neetcode.io/problems/max-water-container

Given an integer array `heights` where heights[i] is the height of the i-th
bar, choose any two bars to form a container. Return the maximum amount of
water a container can store.

    Input: heights = [1, 7, 2, 5, 4, 7, 3, 6]  ->  36
        Bars at indices 1 and 7 (heights 7 and 6): width 7 - 1 = 6,
        height min(7, 6) = 6, so area = 6 * 6 = 36.
    Input: heights = [2, 2, 2]                 ->  4

Approach (two pointers, outside in):
    Start `left` at index 0 and `right` at the last index.
        - Water height = the shorter of the two bars (min).
        - Width = right - left.
        - Area = min height * width. Keep the running max.
    Then move the pointer at the shorter bar inward. With that bar as the
    limit, moving inward only shrinks the width, so it can never give a
    bigger area. Its best pairing has already been checked.

        [1, 7, 2, 5, 4, 7, 3, 6]
         ^                    ^   min(1, 6) * 7 = 7,  move left (1 < 6)
            ^                 ^   min(7, 6) * 6 = 36, move right (6 < 7)

Time:  O(n) — each step moves one pointer inward, so n - 1 steps total.
Space: O(1) — just two pointers and a running max.

Gotchas:
    - Water height is the SHORTER bar, not the taller one.
    - Width is right - left (index distance), not the number of bars.
    - Equal heights: moving either pointer is fine.

Alternatives:
    - Brute force: try every pair (i, j) with j > i and track the max
      area — O(n^2) time, O(1) space.
"""
from typing import List


def container_with_most_water(heights: List[int]) -> int:
    """
    Return the most water any two bars can hold.

        Input: [1, 7, 2, 5, 4, 7, 3, 6]  ->  36
    """
    left, right = 0, len(heights) - 1
    max_area = 0

    while left < right:
        min_height = min(heights[left], heights[right])
        width = right - left
        max_area = max(max_area, min_height * width)

        # Move the shorter bar inward. If equal, either one works.
        if heights[left] == min_height:
            left += 1
        else:
            right -= 1

    return max_area


if __name__ == "__main__":
    assert container_with_most_water([1, 7, 2, 5, 4, 7, 3, 6]) == 36
    assert container_with_most_water([2, 2, 2]) == 4
    assert container_with_most_water([1, 1]) == 1
    assert container_with_most_water([1, 8, 6, 2, 5, 4, 8, 3, 7]) == 49
    print("All tests passed")
