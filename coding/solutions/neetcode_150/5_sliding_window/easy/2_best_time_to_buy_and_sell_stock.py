"""
Problem: Best Time to Buy and Sell Stock
Link: https://neetcode.io/problems/buy-and-sell-crypto/question

Given an array prices where prices[i] is the price on day i, pick one
day to buy and a later day to sell. Return the maximum profit, or 0 if
no profitable trade exists.

    prices = [10, 1, 5, 6, 7, 1]  ->  6   (buy at 1, sell at 7)
    prices = [10, 8, 7, 5, 2]     ->  0   (prices only fall)

Constraints:
    1 <= len(prices) <= 100
    0 <= prices[i] <= 100

Approach (variable-size sliding window / two pointers):
    `left` is the buy day (lowest price seen so far) and `right` is the
    sell day. For each `right`:
        - If prices[right] is lower than prices[left], it's a better buy
          day: jump `left` to `right`.
        - Otherwise, selling today is a candidate: update max_profit
          with prices[right] - prices[left].

        prices = [10, 1, 5, 6, 7, 1]

        right  left  buy  sell  action             max_profit
        1      0     10   1     cheaper -> left=1  0
        2      1     1    5     profit 4           4
        3      1     1    6     profit 5           5
        4      1     1    7     profit 6           6
        5      1     1    1     profit 0           6

Time:  O(n) — one pass over prices.
Space: O(1) — only two pointers and a running max.

Gotchas:
    - Must sell AFTER buying, so `right` starts at 1 and `left` only
      moves forward.
    - Jump `left` all the way to `right` (not left += 1): the new low
      is the best buy day for every later sell day.
    - Profit can't be negative; start max_profit at 0 for the
      "no trade" case (including a single-day array).

Alternatives:
    - Brute force: try every buy/sell pair — O(n^2) time, O(1) space.
    - Track min_price in one variable instead of a `left` pointer —
      same idea, O(n) time, O(1) space.
"""

from typing import List


def best_time_to_buy_and_sell_stock(prices: List[int]) -> int:
    """
    Return the max profit from one buy followed by one later sell.

        Input: prices = [10, 1, 5, 6, 7, 1]  ->  6
    """
    max_profit = 0
    left, right = 0, 0

    while right < len(prices):
        if prices[left] < prices[right]:
            # profitable
            max_profit = max(max_profit, prices[right] - prices[left])
        else:
            left = right

        right += 1

    return max_profit


if __name__ == "__main__":
    assert best_time_to_buy_and_sell_stock([10, 1, 5, 6, 7, 1]) == 6
    assert best_time_to_buy_and_sell_stock([10, 8, 7, 5, 2]) == 0
    assert best_time_to_buy_and_sell_stock([7, 1, 5, 3, 6, 4]) == 5
    assert best_time_to_buy_and_sell_stock([2, 4, 1]) == 2
    assert best_time_to_buy_and_sell_stock([5]) == 0
    assert best_time_to_buy_and_sell_stock([3, 3, 3]) == 0
    print("All tests passed")
