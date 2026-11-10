"""
Problem: Search a 2D Matrix
Link: https://neetcode.io/problems/search-2d-matrix/question

Given an m x n integer matrix and a target, return True if target is in
the matrix, else False. Each row is sorted in non-decreasing order, and
the first value of each row is greater than the last value of the row
above it. Must run in O(log(m * n)) time.

    matrix = [[1, 2, 4, 8], [10, 11, 12, 13], [14, 20, 30, 40]]
    target = 10  ->  True
    target = 15  ->  False

Constraints:
    m == len(matrix), n == len(matrix[i])
    1 <= m, n <= 100
    -10^4 <= matrix[i][j], target <= 10^4

Approach (two binary searches):
    1. Binary search over rows to find the one whose range could hold
       the target:
        - target > last value of row   ->  look below: top = row + 1
        - target < first value of row  ->  look above: bottom = row - 1
        - otherwise                    ->  this is the row, stop
       If top passes bottom, no row can hold the target: return False.
    2. Classic binary search inside that row.

        target = 10

        top  bottom  row  range       move
        0    2       1    [10, 13]    10 is in range  ->  use row 1
        then binary search [10, 11, 12, 13] for 10  ->  True

Time:  O(log m + log n) = O(log(m * n)) — one binary search over the m
       rows, then one over the n values in a single row.
Space: O(1) — only a few pointers.

Gotchas:
    - After the row search, check top <= bottom. If the loop ended
      without a break, the target is outside every row's range.
    - Compare against the row's first AND last value; checking only one
      end can pick the wrong row.
    - After the break, top and bottom haven't moved, so recomputing
      (top + bottom) // 2 gives back the same row.

Alternatives:
    - Scan every cell — O(m * n) time, O(1) space.
    - Binary search each row — O(m log n) time, O(1) space.
    - Treat the matrix as one flat sorted array of length m * n and map
      index i to matrix[i // n][i % n] — O(log(m * n)) time, O(1) space.
"""
from typing import List


def search_matrix(matrix: List[List[int]], target: int) -> bool:
    """
    Return True if target is in the row-wise sorted matrix.

        Input: matrix=[[1, 2, 4, 8], [10, 11, 12, 13]], target=10  ->  True
    """
    rows, cols = len(matrix), len(matrix[0])

    # 1. Find the row whose range contains target.
    top, bottom = 0, rows - 1
    while top <= bottom:
        row = (top + bottom) // 2

        if target > matrix[row][-1]:
            top = row + 1
        elif target < matrix[row][0]:
            bottom = row - 1
        else:
            break

    if top > bottom:
        return False

    # 2. Binary search inside that row.
    row = (top + bottom) // 2
    left, right = 0, cols - 1
    while left <= right:
        mid = (left + right) // 2

        if target < matrix[row][mid]:
            right = mid - 1
        elif target > matrix[row][mid]:
            left = mid + 1
        else:
            return True

    return False


if __name__ == "__main__":
    grid = [[1, 2, 4, 8], [10, 11, 12, 13], [14, 20, 30, 40]]
    assert search_matrix(grid, 10) is True
    assert search_matrix(grid, 15) is False
    assert search_matrix(grid, 1) is True
    assert search_matrix(grid, 40) is True
    assert search_matrix(grid, 0) is False
    assert search_matrix(grid, 41) is False
    assert search_matrix(grid, 9) is False
    assert search_matrix([[5]], 5) is True
    assert search_matrix([[5]], 3) is False
    print("All tests passed")
