"""
Problem: Product of Array Except Self
Link: https://neetcode.io/problems/products-of-array-discluding-self

REVISIT

Given an integer array nums, return an array output where output[i] is the
product of all the elements of nums except nums[i]. Solve it in O(n) time
without using division.

    Input: nums = [1, 2, 4, 6]       ->  [48, 24, 12, 8]
    Input: nums = [-1, 0, 1, 2, 3]   ->  [0, -6, 0, 0, 0]

Constraints:
    2 <= nums.length <= 100,000
    -30 <= nums[i] <= 30
    Every prefix/suffix product fits in a 32-bit integer.

Approach (prefix and postfix products):
    output[i] = (product of everything before i) * (product of everything
    after i). Precompute both with two passes, then multiply them together:

        nums      = [1,  2,  4,  6]
        prefixes  = [1,  1,  2,  8]    everything BEFORE i (1 at the start)
        postfixes = [48, 24, 6,  1]    everything AFTER i (1 at the end)
        res       = [48, 24, 12, 8]    prefixes[i] * postfixes[i]

Time:  O(n) — three passes over nums.
Space: O(n) — the prefixes and postfixes arrays (output not counted).

Gotchas:
    - Make the arrays hold everything strictly before/after i, with 1 at
      the edges. If they include nums[i], the first and last index need
      special cases and the middle needs shifted i - 1 / i + 1 indexes.
    - A backwards range needs stop = -1 to reach index 0:
      range(n - 1, -1, -1). With stop = 0 it never visits index 0.
    - Zeros need no special handling here (they do with division).
    - Overflow: Python ints never overflow, but in Java/C++ large products
      can. The constraints keep them within 32 bits.

Alternatives:
    - Brute force: for each i, multiply every other number.
      O(n^2) time, O(1) extra space.
    - Division (not allowed by the problem): the naive version, total
      product // nums[i], also breaks on zeros. With [1, 2, 0, 4] the
      total is 0, so index 2 does 0 // 0 (ZeroDivisionError) when the
      answer should be 8. To make it work, multiply all non-zero numbers
      and count the zeros.
        - 2+ zeros: every answer is 0.
        - 1 zero:   the zero's index gets the product, all others get 0.
        - 0 zeros:  res[i] = product // nums[i].
      O(n) time, O(1) extra space.
    - O(1) extra space (product_except_self_constant_space below): build
      the prefixes straight into res, then loop backwards with a single
      running postfix number that multiplies into res.

          nums                  = [1,  2,  4,  6]
          res after pass 1      = [1,  1,  2,  8]    prefixes
          postfix at each i     = [48, 24, 6,  1]    (right to left)
          res after pass 2      = [48, 24, 12, 8]

      O(n) time, O(1) extra space (output not counted).
"""
from typing import List


def product_except_self(nums: List[int]) -> List[int]:
    """
    Return the product of every number except nums[i], for each i.

        Input: [1, 2, 4, 6]  ->  [48, 24, 12, 8]
    """
    n = len(nums)
    prefixes = [1] * n
    postfixes = [1] * n
    res = [1] * n

    for i in range(1, n):
        prefixes[i] = prefixes[i - 1] * nums[i - 1]

    for i in range(n - 2, -1, -1):
        postfixes[i] = postfixes[i + 1] * nums[i + 1]

    for i in range(n):
        res[i] = prefixes[i] * postfixes[i]

    return res


def product_except_self_constant_space(nums: List[int]) -> List[int]:
    """
    Same as product_except_self, but with O(1) extra space: res holds the
    prefixes, and a running postfix number replaces the postfix array.

        Input: [1, 2, 4, 6]  ->  [48, 24, 12, 8]
    """
    n = len(nums)
    res = [1] * n

    # Pass 1: res[i] = product of everything before i.
    prefix = 1
    for i in range(n):
        res[i] = prefix
        prefix *= nums[i]

    # Pass 2: multiply in the product of everything after i.
    postfix = 1
    for i in range(n - 1, -1, -1):
        res[i] *= postfix
        postfix *= nums[i]

    return res


if __name__ == "__main__":
    for solve in (product_except_self, product_except_self_constant_space):
        assert solve([1, 2, 4, 6]) == [48, 24, 12, 8]
        assert solve([-1, 0, 1, 2, 3]) == [0, -6, 0, 0, 0]
        # Two numbers: each answer is the other number.
        assert solve([5, 7]) == [7, 5]
        # First number isn't 1.
        assert solve([2, 3, 4]) == [12, 8, 6]
        # Two zeros: every product is 0.
        assert solve([0, 2, 0]) == [0, 0, 0]
    print("All tests passed")
