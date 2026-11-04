"""
Kadanes Algorithm: Claude, fill in with details about what it is and add the question....

q: Find non-empty subarray with largest sum.

[4, -1, 2, -7, 3, 4]
Few things to note:
- Must return at least 1 value. If we have all negatives, return will just
include 1 value from the array, the least negative number.

Solutions:
1. Brute force. To find the max subaray with the largest sum, we can keep track 
of max, and iterate through each item, and then each item again n(^2) to find
the sums and replace the current max.
2. Next solution, we can start at the begginign of the array and just loop through
once keeping track of the current sum by adding the previous current sum to the n that
we are currently on. Then we compare that to our current max and only update the max if the current
sum is bigger than what we're on. Because we can condense all of the previoius elements in the array's
sum into one value, if our "previous" sum is negative, we can just choose to not add that to our new value
since that will no matter what make our next number EVREN smaller. So, in this case, we'd just reset the
current sum to n.
"""
from typing import List


def kandanes_brute_force(nums: List[int]) -> int:
    """O(n^2)."""
    max_sum = nums[0]

    for i in range(len(nums)):
        curr_sum = 0
        for j in range(i, len(nums)):
            curr_sum += nums[j]
            max_sum = max(curr_sum, max_sum)
    return max_sum


def kandanes_algorithm_two_pointer(nums: List[int]) -> int:
    """O(n).
    
    This is kind of the 2 pointer approach.
    """
    max_sum = nums[0]
    curr_sum = 0

    for num in nums:
        curr_sum = max(curr_sum, 0)
        curr_sum += num
        max_sum = max(curr_sum, max_sum)

    return max_sum


### TODO - COME BACK TO THIS AFTER WATCH SLIDING WINDOW!!!!!
    

if __name__ == "__main__":
    assert kandanes_brute_force([4, -1, 2, -7, 3, 4]) == 7
    assert kandanes_algorithm_two_pointer([4, -1, 2, -7, 3, 4]) == 7
