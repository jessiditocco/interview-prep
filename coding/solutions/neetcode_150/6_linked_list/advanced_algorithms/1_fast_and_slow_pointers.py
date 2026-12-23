"""
Fast and Slow Pointers (Floyd's Tortoise and Hare)
The linked list version of two pointers. Instead of moving two pointers
toward each other, start them at the same node (or close by) and move them
at different SPEEDS. Usually slow moves 1 step and fast moves 2.

Two big uses:
    - Find the middle: when fast hits the end, slow is halfway.
    - Detect a cycle: if there's a loop, fast never hits the end and
      eventually laps slow, so they land on the same node.

        slow moves 1, fast moves 2

        1 -> 2 -> 3 -> 4 -> 5 -> None
        S,F                            start
             S    F                    step 1
                  S         F          step 2  (fast.next is None, stop)
                  ^ middle

Template:
    slow, fast = head, head
    while fast and fast.next:
        assert slow  # slow trails fast, so it's never None here
        slow = slow.next
        fast = fast.next.next
        # (cycle detection) if slow is fast: ...

When to reach for it:
    - "Middle of the linked list"                     -> fast / slow
    - "Does the list have a cycle / loop?"            -> fast / slow
    - "Where does the cycle start?"                   -> fast / slow, then
                                                         a second slow
    - "O(1) extra space" on a linked list problem     -> try it first
    - Need the middle as a step in something bigger   -> fast / slow
      (Palindrome Linked List, Reorder List, merge sort on a list)
    - Array of values that act like "next" pointers   -> treat as a list
      (Find the Duplicate Number)

Gotchas:
    - Check `fast and fast.next`, not just `fast`. On the last node,
      fast.next is None, so fast.next.next would be None.next and crash.
    - Compare nodes, not values: `slow is fast`, not
      `slow.val == fast.val`. Different nodes can share a value.
    - In cycle detection, move first, THEN compare. Both start at head,
      so comparing before moving returns True immediately.
    - Even-length lists have two middles. Where fast starts decides
      which one slow lands on (see below).
    - Empty list: the loop never runs. Make sure that's handled (middle
      returns None, has_cycle returns False).

Example: Middle of the Linked List
Link: https://neetcode.io/problems/middle-of-the-linked-list

Given the head of a singly linked list, return its middle node.

    Input: 1 -> 2 -> 3 -> 4 -> 5  ->  3
    Input: 1 -> 2 -> 3 -> 4       ->  3  (second middle)

Fast moves twice as fast as slow, so when fast has covered the whole list,
slow has covered half of it.

Odd length: one true middle, both start at head.

Even length: two middles (like the median of [1, 2, 3, 4]). Pick one:
    - Second middle (3): fast = head. Same code as above.
    - First middle (2):  fast = head.next. Fast starts a step ahead, so
      it runs out one step sooner and slow stops one node earlier.

        fast = head                  fast = head.next
        1 -> 2 -> 3 -> 4 -> None     1 -> 2 -> 3 -> 4 -> None
        S,F                          S    F
             S    F                       S         F
                  S         F (None)      ^ stop (fast.next is None)
                  ^ stop

Time:  O(n) — fast walks the list once (n / 2 iterations).
Space: O(1) — just two pointers.

    vs. count the length, then walk length // 2 steps: also O(n) time,
    O(1) space, but two passes instead of one.

Example: Linked List Cycle
Link: https://neetcode.io/problems/linked-list-cycle-detection

Given the head of a linked list, return True if it contains a cycle (some
node's next points back to an earlier node).

    Input: 1 -> 2 -> 3 -> 4 -> back to 2  ->  True
    Input: 1 -> 2 -> 3 -> None            ->  False

No cycle: fast reaches None and the loop ends -> False.
Cycle: fast never reaches None. Once both are in the loop, fast gains one
node on slow every step (fast +2, slow +1), so the gap shrinks by exactly
1 each time. It can't jump over slow; it must land on it -> True.

Think of a tortoise and a hare on a circular track. The hare runs twice as
fast, so it eventually laps the tortoise.

Time:  O(n) — slow enters the loop within n steps, and fast catches it
       within one more lap.
Space: O(1) — just two pointers.

    vs. hash set of visited nodes: O(n) time, O(n) space. Store the node
    objects, not their values (values can repeat).

        visited = set()
        while head:
            if head in visited:
                return True
            visited.add(head)
            head = head.next
        return False

Example: Linked List Cycle II (find where the cycle starts)
Link: https://neetcode.io/problems/linked-list-cycle-ii

Return the node where the cycle begins, or None if there's no cycle.

    Input: 1 -> 2 -> 3 -> 4 -> 5 -> 6 -> back to 3  ->  3

Where slow and fast meet is somewhere in the loop, NOT necessarily the
start. Two phases:
    1. Run fast / slow until they meet (or fast hits None -> no cycle).
    2. Put slow2 at head. Move slow and slow2 one step at a time. Where
       they meet is the start of the cycle.

        1 -> 2 -> 3 -> 4 -> 5 -> 6
                  ^              |
                  +--------------+

        Phase 1          slow  fast
            start         1     1
            step 1        2     3
            step 2        3     5
            step 3        4     3
            step 4        5     5   meet at 5

        Phase 2          slow  slow2
            start         5     1
            step 1        6     2
            step 2        3     3   meet at 3  ->  cycle start

Why it works (nice to know, rarely expected in an interview):
    L = steps from head to the cycle start
    x = steps from the cycle start to the meeting point
    k = length of the cycle

    When they meet, slow has gone L + x. Fast has gone twice that, and
    the extra distance is just whole laps of the cycle:
        2(L + x) = L + x + m*k   ->   L = m*k - x

    So walking L steps from the meeting point (x into the loop) lands
    exactly on the cycle start, and so does walking L steps from head.

    Example above: L = 2, x = 2, k = 4  ->  2 = 1*4 - 2.

Time:  O(n) — phase 1 is O(n) as above; phase 2 walks at most L + k.
Space: O(1) — three pointers.
"""


class ListNode:
    """A node in a singly linked list."""

    def __init__(self, val: int = 0, next_node: "ListNode | None" = None):
        self.val = val
        self.next = next_node


def middle_node(head: ListNode | None) -> ListNode | None:
    """
    Return the middle node (the second middle for even-length lists).

        Input: 1 -> 2 -> 3 -> 4 -> 5  ->  node 3
        Input: 1 -> 2 -> 3 -> 4       ->  node 3
    """
    slow, fast = head, head

    while fast and fast.next:
        assert slow  # slow trails fast, so it's never None here
        slow = slow.next
        fast = fast.next.next

    return slow


def first_middle_node(head: ListNode | None) -> ListNode | None:
    """
    Return the middle node (the first middle for even-length lists).

        Input: 1 -> 2 -> 3 -> 4 -> 5  ->  node 3
        Input: 1 -> 2 -> 3 -> 4       ->  node 2
    """
    if not head:
        return None

    slow, fast = head, head.next  # fast starts one ahead

    while fast and fast.next:
        assert slow  # slow trails fast, so it's never None here
        slow = slow.next
        fast = fast.next.next

    return slow


def has_cycle(head: ListNode | None) -> bool:
    """
    Return True if the linked list contains a cycle.

        Input: 1 -> 2 -> 3 -> back to 2  ->  True
    """
    slow, fast = head, head

    while fast and fast.next:
        assert slow  # slow trails fast, so it's never None here
        slow = slow.next
        fast = fast.next.next
        if slow is fast:  # compare nodes, not values
            return True

    return False


def cycle_start(head: ListNode | None) -> ListNode | None:
    """
    Return the node where the cycle begins, or None if there's no cycle.

        Input: 1 -> 2 -> 3 -> 4 -> 5 -> 6 -> back to 3  ->  node 3
    """
    # Phase 1: find a meeting point inside the cycle.
    slow, fast = head, head
    while fast and fast.next:
        assert slow  # slow trails fast, so it's never None here
        slow = slow.next
        fast = fast.next.next
        if slow is fast:
            break
    else:
        return None  # fast hit the end: no cycle

    # Phase 2: head and the meeting point are the same distance from
    # the cycle start.
    slow2 = head
    while slow is not slow2:
        assert slow and slow2  # both are inside the cycle
        slow = slow.next
        slow2 = slow2.next

    return slow


def from_list(values: list[int], cycle_pos: int = -1) -> ListNode | None:
    """
    Build a linked list and return its head. If cycle_pos >= 0, the tail
    links back to the node at that index.

        Input: [1, 2, 3], cycle_pos=1  ->  1 -> 2 -> 3 -> back to 2
    """
    dummy = ListNode()
    tail = dummy
    nodes = []
    for value in values:
        tail.next = ListNode(value)
        tail = tail.next
        nodes.append(tail)
    if cycle_pos >= 0:
        tail.next = nodes[cycle_pos]
    return dummy.next


def value_of(node: ListNode | None) -> int | None:
    """
    Return the node's value, or None if there's no node.

        Input: node 3  ->  3
        Input: None    ->  None
    """
    return node.val if node else None


if __name__ == "__main__":
    assert value_of(middle_node(from_list([1, 2, 3, 4, 5]))) == 3
    assert value_of(middle_node(from_list([1, 2, 3, 4]))) == 3
    assert value_of(middle_node(from_list([1]))) == 1
    assert middle_node(from_list([])) is None

    assert value_of(first_middle_node(from_list([1, 2, 3, 4, 5]))) == 3
    assert value_of(first_middle_node(from_list([1, 2, 3, 4]))) == 2
    assert value_of(first_middle_node(from_list([1]))) == 1
    assert first_middle_node(from_list([])) is None

    assert has_cycle(from_list([1, 2, 3, 4], cycle_pos=1)) is True
    assert has_cycle(from_list([1], cycle_pos=0)) is True
    assert has_cycle(from_list([1, 2, 3])) is False
    assert has_cycle(from_list([])) is False

    looped = from_list([1, 2, 3, 4, 5, 6], cycle_pos=2)
    assert value_of(cycle_start(looped)) == 3
    assert value_of(cycle_start(from_list([1, 2], cycle_pos=0))) == 1
    assert value_of(cycle_start(from_list([1], cycle_pos=0))) == 1
    assert cycle_start(from_list([1, 2, 3])) is None
    assert cycle_start(from_list([])) is None
    print("All tests passed")
