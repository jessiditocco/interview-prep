"""
Problem: Daily Temperatures
Link: https://neetcode.io/problems/daily-temperatures/question

Given an array of daily temperatures, return an array where result[i]
is the number of days after day i until a warmer temperature. If no
warmer day comes later, result[i] is 0.

    temps = [30, 38, 30, 36, 35, 40, 28]  ->  [1, 4, 1, 2, 1, 0, 0]
    temps = [22, 21, 20]                  ->  [0, 0, 0]

Constraints:
    1 <= len(temps) <= 10^5
    1 <= temps[i] <= 100

Approach (monotonic decreasing stack):
    Keep a stack of (temp, index) pairs for days still waiting for a
    warmer day. Temps on the stack are always decreasing from bottom
    to top.
        - For each day, while today is warmer than the top of the
          stack, pop it: today is that day's answer, so
          res[prev_i] = i - prev_i.
        - Then push today onto the stack.
    Days left on the stack at the end never got warmer, so they keep
    their default 0.

        i  temp  popped (answer)      stack (temps)
        0  30    -                    [30]
        1  38    30 (1)               [38]
        2  30    -                    [38, 30]
        3  36    30 (1)               [38, 36]
        4  35    -                    [38, 36, 35]
        5  40    35 (1) 36 (2) 38 (4) [40]
        6  28    -                    [40, 28]

Time:  O(n) — each day is pushed once and popped at most once.
Space: O(n) — the stack can hold every day (strictly decreasing
       temps). Output array is also O(n).

Gotchas:
    - Use strict > when popping. An equal temperature is not warmer,
      so it should not resolve the waiting day.
    - Store the index on the stack, not just the temp. The answer is
      a distance in days, so you need to know where each day was.
    - Pre-fill res with 0s so days that never warm up need no
      special handling.

Alternatives:
    - Brute force: for each day, scan forward for the first warmer
      day — O(n^2) time, O(1) extra space.
"""


def daily_temperatures(temps: list[int]) -> list[int]:
    """
    Return how many days each day waits for a warmer temperature.

        Input: [30, 38, 30, 36, 35, 40, 28]  ->  [1, 4, 1, 2, 1, 0, 0]
    """
    res = [0] * len(temps)
    stack: list[tuple[int, int]] = []  # (temp, index), decreasing temps

    for i, temp in enumerate(temps):
        while stack and temp > stack[-1][0]:
            _, prev_i = stack.pop()
            res[prev_i] = i - prev_i
        stack.append((temp, i))

    return res


if __name__ == "__main__":
    assert daily_temperatures([30, 38, 30, 36, 35, 40, 28]) == [
        1,
        4,
        1,
        2,
        1,
        0,
        0,
    ]
    assert daily_temperatures([22, 21, 20]) == [0, 0, 0]
    assert daily_temperatures([10, 20, 30]) == [1, 1, 0]
    assert daily_temperatures([30, 30, 31]) == [2, 1, 0]
    assert daily_temperatures([50]) == [0]
    print("All tests passed")
