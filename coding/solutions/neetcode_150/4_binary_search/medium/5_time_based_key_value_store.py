"""
Problem: Time Based Key-Value Store
Link: https://neetcode.io/problems/time-based-key-value-store/question

Design a key-value store that keeps multiple values per key at different
timestamps:
    - set(key, value, timestamp): store value for key at timestamp.
    - get(key, timestamp): return the value with the largest
      timestamp_prev <= timestamp, or "" if there is none.
Timestamps passed to set are strictly increasing.

    set("alice", "happy", 1)
    get("alice", 1)  ->  "happy"
    get("alice", 2)  ->  "happy"   (latest value at or before 2)
    set("alice", "sad", 3)
    get("alice", 3)  ->  "sad"

Approach (hash map + binary search for the last value <= timestamp):
    Map each key to a list of (value, timestamp) pairs. Because set's
    timestamps are strictly increasing, appending keeps each list
    sorted by timestamp, so get can binary search it.
    get looks for the rightmost timestamp <= target:
        - items[mid] timestamp <= target  ->  valid answer; record it and
                                             look right for a later one:
                                             left = mid + 1
        - items[mid] timestamp >  target  ->  too late: right = mid - 1

        items = [("happy", 1), ("sad", 3), ("mad", 5)], timestamp = 4

        left  right  mid  ts  res      move
        0     2      1    3   "sad"    3 <= 4  ->  left = 2
        2     2      2    5   "sad"    5 > 4   ->  right = 1
        loop ends                      ->  return "sad"

Time:  set O(1) — append to a list.
       get O(log n) — binary search over that key's n values.
Space: O(m) — one entry per set call (m total calls).

Gotchas:
    - Exact match isn't required. Record res on every <= hit and keep
      going right, so you end on the closest earlier timestamp.
    - Timestamp before the first set for that key -> return "".
    - Unknown key -> return "".
    - Relies on set timestamps being increasing; otherwise you'd need
      to insert in sorted order (bisect.insort).

Alternatives:
    - Linear scan of the key's list — set O(1), get O(n).
    - bisect.bisect_right on a parallel list of timestamps — same
      complexity, less code.
"""

from collections import defaultdict


class TimeMap:
    """Key-value store that returns a key's value as of a timestamp."""

    def __init__(self):
        self.items = defaultdict(list)

    def set(self, key: str, value: str, timestamp: int) -> None:
        """
        Store value for key at timestamp.

            Input: "alice", "happy", 1  ->  None
        """
        self.items[key].append((value, timestamp))

    def get(self, key: str, timestamp: int) -> str:
        """
        Return key's value with the largest timestamp <= timestamp,
        or "" if there is none.

            Input: "alice", 2  ->  "happy"  (after set at 1)
        """
        res = ""
        items = self.items.get(key, [])
        if not items:
            return res

        left, right = 0, len(items) - 1
        while left <= right:
            mid = (left + right) // 2
            if items[mid][1] <= timestamp:
                res = items[mid][0]
                left = mid + 1
            else:
                right = mid - 1

        return res


if __name__ == "__main__":
    time_map = TimeMap()
    time_map.set("alice", "happy", 1)
    assert time_map.get("alice", 1) == "happy"
    assert time_map.get("alice", 2) == "happy"
    time_map.set("alice", "sad", 3)
    assert time_map.get("alice", 3) == "sad"
    time_map.set("alice", "mad", 5)
    assert time_map.get("alice", 4) == "sad"
    assert time_map.get("alice", 10) == "mad"
    assert time_map.get("alice", 0) == ""
    assert time_map.get("bob", 1) == ""
    print("All tests passed")
