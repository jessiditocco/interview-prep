"""
Problem: Valid Sudoku
Link: https://neetcode.io/problems/valid-sudoku

REVISIT

Given a 9 x 9 Sudoku board, return True if the filled cells are valid:
    - Each row has no duplicate digits 1-9.
    - Each column has no duplicate digits 1-9.
    - Each of the nine 3 x 3 boxes has no duplicate digits 1-9.
Empty cells are ".". The board doesn't need to be solvable.

Approach (one set per row, column, and box):
    Keep a set of seen digits for every row, every column, and every 3 x 3
    box. For each filled cell, if its digit is already in any of its three
    sets, the board is invalid. Otherwise add it to all three.

    Box key: integer-divide the row and column by 3. Every cell in the same
    box maps to the same (row // 3, col // 3) pair:

             col // 3:  0       1       2
        row // 3 = 0  (0, 0)  (0, 1)  (0, 2)
        row // 3 = 1  (1, 0)  (1, 1)  (1, 2)
        row // 3 = 2  (2, 0)  (2, 1)  (2, 2)

        e.g. cell (4, 7) -> box (1, 2), the middle-right box.

Time:  O(n^2) — visit every cell of an n x n board once. The board is
       always 9 x 9, so this is technically O(81) = O(1).
Space: O(n^2) — the sets hold at most one entry per filled cell (O(1)
       for a fixed 9 x 9 board).

Gotchas:
    - Skip "." cells, or every empty cell looks like a duplicate.
    - Boxes are 3 x 3, not 9 x 9. Key them by (i // 3, j // 3), a tuple.
    - Only check the filled cells. Don't try to solve the board.
"""
from collections import defaultdict
from typing import List


def is_valid_sudoku(board: List[List[str]]) -> bool:
    """
    Return True if no row, column, or 3 x 3 box has a repeated digit.

        Input: board with "1" twice in row 0  ->  False
    """
    rows = defaultdict(set)
    cols = defaultdict(set)
    squares = defaultdict(set)

    for i in range(len(board)):
        for j in range(len(board[i])):
            curr = board[i][j]

            if curr == ".":
                continue

            square = (i // 3, j // 3)
            if (
                curr in rows[i]
                or curr in cols[j]
                or curr in squares[square]
            ):
                return False

            rows[i].add(curr)
            cols[j].add(curr)
            squares[square].add(curr)

    return True


if __name__ == "__main__":
    valid_board = [
        ["1", "2", ".", ".", "3", ".", ".", ".", "."],
        ["4", ".", ".", "5", ".", ".", ".", ".", "."],
        [".", "9", "8", ".", ".", ".", ".", ".", "3"],
        ["5", ".", ".", ".", "6", ".", ".", ".", "4"],
        [".", ".", ".", "8", ".", "3", ".", ".", "5"],
        ["7", ".", ".", ".", "2", ".", ".", ".", "6"],
        [".", ".", ".", ".", ".", ".", "2", ".", "."],
        [".", ".", ".", "4", "1", "9", ".", ".", "8"],
        [".", ".", ".", ".", "8", ".", ".", "7", "9"],
    ]
    assert is_valid_sudoku(valid_board)

    # Empty board is valid.
    assert is_valid_sudoku([["."] * 9 for _ in range(9)])

    # Duplicate in a row.
    row_dupe = [row[:] for row in valid_board]
    row_dupe[0][8] = "1"
    assert not is_valid_sudoku(row_dupe)

    # Duplicate in a column.
    col_dupe = [row[:] for row in valid_board]
    col_dupe[8][0] = "1"
    assert not is_valid_sudoku(col_dupe)

    # Duplicate in a 3 x 3 box only (different row and column).
    box_dupe = [row[:] for row in valid_board]
    box_dupe[1][1] = "1"
    assert not is_valid_sudoku(box_dupe)

    print("All tests passed")
