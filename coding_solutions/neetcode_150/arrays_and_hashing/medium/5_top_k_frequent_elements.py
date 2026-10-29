"""
Problem: Top K Frequent Elements
Link: https://neetcode.io/problems/top-k-elements-in-list

REVISIT

Given an integer array nums and an integer k, return the k most frequent
elements in the array. The answer is always unique and can be returned in
any order.

    Input: nums = [1, 2, 2, 3, 3, 3], k = 2  ->  [2, 3]
    Input: nums = [7, 7], k = 1              ->  [7]

Constraints:
    1 <= nums.length <= 10^4  (nums is never empty)
    -1000 <= nums[i] <= 1000
    1 <= k <= number of distinct elements in nums

Approach (bucket sort):
    A number's frequency can never be more than len(nums). So instead of
    sorting by frequency, make a list of buckets where the index IS the
    frequency:
        1. Count every number with Counter.
        2. Put each number into buckets[count].
        3. Walk the buckets from highest frequency down, collecting numbers
           until we have k of them.

    nums = [7, 2, 2, 3, 3, 4, 4, 4, 5, 5, 5, 5]
    buckets = [[], [7], [2, 3], [4], [5], [], [], ...]
                0    1     2     3    4
    k = 2 -> walk back from the end -> [5, 4]

Time:  O(n) — counting is O(n), filling buckets is O(distinct), and the
       backwards walk visits at most n + 1 buckets.
Space: O(n) — the Counter plus n + 1 buckets (output not counted).

Gotchas:
    - Need len(nums) + 1 buckets: if every item is the same, its count is
      len(nums), which must be a valid index.
    - Bucket 0 is always empty, so the loop can stop at index 1.
    - Several numbers can share a frequency, so check len(res) == k inside
      the inner loop, not just after each bucket.

Alternatives:
    - Count, then sort by frequency and take the last k.
      O(n log n) time, O(n) space.
    - Count, then a heap. Python's heapq is a min-heap, so push
      (-freq, num) to make the most frequent number the smallest value:

          count = Counter(nums)
          heap = [(-freq, num) for num, freq in count.items()]
          heapq.heapify(heap)            # O(n), builds bottom-up
          return [heapq.heappop(heap)[1] for _ in range(k)]

      Counter O(n) + heapify O(n) + k pops at O(log n) each.
      O(n + k log n) time, O(n) space.
    - Min-heap of size k (pop whenever it grows past k).
      O(n log k) time, O(n + k) space. Good when k is much smaller than n.
"""
from collections import Counter
from typing import List


def top_k_frequent_elements(nums: List[int], k: int) -> List[int]:
    """
    Return the k most frequent numbers in nums, in any order.

        Input: nums = [1, 2, 2, 3, 3, 3], k = 2  ->  [3, 2]
    """
    counts = Counter(nums)
    buckets: List[List[int]] = [[] for _ in range(len(nums) + 1)]

    for num, count in counts.items():
        buckets[count].append(num)

    res = []
    for freq in range(len(buckets) - 1, 0, -1):
        for num in buckets[freq]:
            res.append(num)
            if len(res) == k:
                return res

    return res


if __name__ == "__main__":
    # Output can be in any order, so compare sorted.
    assert sorted(top_k_frequent_elements([1, 2, 2, 3, 3, 3], 2)) == [2, 3]
    assert top_k_frequent_elements([7, 7], 1) == [7]
    # One item in the array.
    assert top_k_frequent_elements([5], 1) == [5]
    # k == 1.
    assert top_k_frequent_elements([4, 1, 1, 2], 1) == [1]
    # k == number of distinct elements.
    assert sorted(top_k_frequent_elements([1, 2, 2, 3], 3)) == [1, 2, 3]
    print("All tests passed")
