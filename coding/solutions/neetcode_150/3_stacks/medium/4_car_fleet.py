"""
Problem: Car Fleet
Link: https://neetcode.io/problems/car-fleet/question

n cars drive toward the same target on a one-lane road. position[i] and
speed[i] give each car's start (miles) and speed (mph). A car can't pass
the car ahead; if it catches up, it slows down and joins that car as a
fleet. A car that catches a fleet exactly at the target joins it too.
Return the number of fleets that arrive at the target.

    target = 10, position = [1, 4], speed = [3, 2]              ->  1
    target = 10, position = [4, 1, 0, 7], speed = [2, 2, 1, 1]  ->  3

Constraints:
    1 <= n <= 10^5
    0 < target <= 10^6
    1 <= speed[i] <= 10^6
    0 <= position[i] < target, all positions unique

Approach (sort by position + stack of arrival times):
    Each car's time to reach the target on its own is
    time = (target - position) / speed  (from speed = distance / time).

    Sort cars by position and walk from the car closest to the target
    back to the start. The stack holds the arrival time of each fleet.
        - If a car's time is greater than the fleet ahead (top of the
          stack), it never catches up, so it starts a new fleet: push.
        - If its time is <= the top, it catches up before (or at) the
          target and joins that fleet: don't push.
    The answer is the number of fleets on the stack.

    Number line for example 2 (target = 10):

        [0] [1]  2   3  [4]  5   6  [7]  8   9  [[10]]

        pos  speed  time  stack
        7    1      3.0   [3.0]
        4    2      3.0   [3.0]            joins car at 7
        1    2      4.5   [3.0, 4.5]
        0    1      10.0  [3.0, 4.5, 10.0]  ->  3 fleets

Time:  O(n log n) — sorting dominates; the single pass is O(n).
Space: O(n) — the sorted list of cars plus the stack (up to n fleets
       if no car ever catches up).

Gotchas:
    - Iterate from the car closest to the target. A car can only be
      blocked by cars ahead of it, so you need those fleets first.
    - Use <= (not <) for "joins the fleet". Catching up exactly at the
      target still counts as one fleet.
    - Compare against the fleet's time (top of the stack), not the
      previous car's time. A slow fleet ahead caps everything behind
      it.
    - Use true division (/), not //. Integer division can make two
      different arrival times look equal.

Alternatives:
    - Same idea without a stack: track only the last fleet's time and
      a counter — O(n log n) time, O(n) space for the sort.
"""
from typing import List


def car_fleet(position: List[int], speed: List[int], target: int) -> int:
    """
    Return how many car fleets arrive at the target.

        Input: position=[4, 1, 0, 7], speed=[2, 2, 1, 1], target=10  ->  3
    """
    cars = sorted(zip(position, speed), reverse=True)
    stack: List[float] = []  # arrival time of each fleet

    for pos, spd in cars:
        time = (target - pos) / spd
        if not stack or time > stack[-1]:
            stack.append(time)

    return len(stack)


if __name__ == "__main__":
    assert car_fleet(position=[1, 4], speed=[3, 2], target=10) == 1
    assert car_fleet(
        position=[4, 1, 0, 7], speed=[2, 2, 1, 1], target=10) == 3
    assert car_fleet(position=[3], speed=[3], target=10) == 1
    assert car_fleet(
        position=[10, 8, 0, 5, 3], speed=[2, 4, 1, 1, 3], target=12) == 3
    assert car_fleet(position=[0, 2, 4], speed=[4, 2, 1], target=100) == 1
    print("All tests passed")
