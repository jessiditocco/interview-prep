"""
Problem: Koko Eating Bananas
Link: https://neetcode.io/problems/eating-bananas/question

piles[i] is the number of bananas in pile i, and h is the number of hours
available. At rate k, each hour Koko picks one pile and eats k bananas
from it (or the whole pile if it has fewer than k; she can't move on to
another pile in the same hour). Return the minimum integer k that lets
her finish every pile within h hours.

    piles = [1, 4, 3, 2],     h = 9  ->  2
    piles = [25, 10, 23, 4],  h = 4  ->  25

Constraints:
    1 <= len(piles) <= 10^4
    len(piles) <= h <= 10^9
    1 <= piles[i] <= 10^9

Approach (binary search on the answer):
    Hours needed at rate k = sum(ceil(pile / k)) over all piles.
    k = max(piles) always works (one hour per pile, and h >= len(piles)),
    and k = 1 is the slowest possible rate, so the answer is in
    [1, max(piles)]. More speed never takes more hours, so binary search
    that range:
        - hours <= h  ->  k works; save it, then try slower: right = k - 1
        - hours > h   ->  too slow:                       left = k + 1

        piles = [1, 4, 3, 2], h = 9

        k = 1: 1 + 4 + 3 + 2 = 10 hours  ->  10 > 9, too slow
        k = 2: 1 + 2 + 2 + 1 =  6 hours  ->  6 <= 9, answer is 2

        left  right  k  hours  move
        1     4      2  6      6 <= 9   ->  res = 2, right = 1
        1     1      1  10     10 > 9   ->  left = 2
        loop ends                       ->  return 2

Time:  O(p * log m) — log m binary search steps (m = max(piles)), and
       each step sums over all p piles.
Space: O(1) — only a few counters.

Gotchas:
    - Search over the rate k, not over the piles. The piles don't need
      to be sorted.
    - Save k when it works before moving right; the last valid k seen
      is the minimum.
    - ceil(pile / k) uses float division. That's fine at these sizes,
      but -(-pile // k) or (pile + k - 1) // k stays in integers.
    - Upper bound is max(piles), not sum(piles). A faster rate than the
      biggest pile can't save any more hours.

Alternatives:
    - Brute force: try k = 1, 2, ... until one works —
      O(p * m) time, O(1) space.
"""
from math import ceil
from typing import List


def get_total_time(k: int, piles: List[int]) -> int:
    """
    Return the hours needed to eat every pile at rate k.

        Input: k=2, piles=[1, 4, 3, 2]  ->  6
    """
    hours = 0
    for pile in piles:
        hours += ceil(pile / k)
    return hours


def koko_eating_bananas(piles: List[int], h: int) -> int:
    """
    Brute force: try each rate from 1 up and return the first that works.
    O(p * m) time, where p = len(piles) and m = max(piles).

        Input: piles=[1, 4, 3, 2], h=9  ->  2
    """
    max_bananas = max(piles)

    for k in range(1, max_bananas):
        if get_total_time(k, piles) <= h:
            return k

    # max(piles) always works: one hour per pile, and h >= len(piles).
    return max_bananas


def koko_eating_bananas_optimized(piles: List[int], h: int) -> int:
    """
    Binary search the smallest rate k in [1, max(piles)] that works.
    O(p * log m) time, where p = len(piles) and m = max(piles).

        Input: piles=[1, 4, 3, 2], h=9  ->  2
    """
    left, right = 1, max(piles)
    res = right

    while left <= right:
        k = (left + right) // 2

        if get_total_time(k, piles) <= h:
            res = k
            right = k - 1
        else:
            left = k + 1

    return res


if __name__ == "__main__":
    for solve in (koko_eating_bananas, koko_eating_bananas_optimized):
        assert solve([1, 4, 3, 2], 9) == 2
        assert solve([25, 10, 23, 4], 4) == 25
        assert solve([3, 6, 7, 11], 8) == 4
        assert solve([30, 11, 23, 4, 20], 5) == 30
        assert solve([30, 11, 23, 4, 20], 6) == 23
        assert solve([5], 10) == 1
        assert solve([1], 1) == 1
    print("All tests passed")
