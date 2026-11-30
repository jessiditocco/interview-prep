"""
Problem: Remove Nth Node From End of Linked List
Link: https://neetcode.io/problems/remove-node-from-end-of-linked-list/question

Given the head of a linked list, remove the nth node from the end of the
list and return its head.

    head = [1, 2, 3, 4], n = 2  ->  [1, 2, 4]
    head = [5], n = 1           ->  []

Approach (dummy node + fast pointer n ahead):
    1. Put a dummy node before head. Start slow at dummy, fast at head.
    2. Move fast n steps ahead.
    3. Move both together until fast falls off the end (None). The gap
       means slow is now on the node *before* the nth from the end.
    4. Skip it: slow.next = slow.next.next. Return dummy.next.

        n = 2
        dummy -> 1 -> 2 -> 3 -> 4 -> None

        after step 2:   slow = dummy, fast = 3
        after step 3:   slow = 2,     fast = None
        skip:           dummy -> 1 -> 2 -> 4

Time:  O(n) — one pass; fast walks the list once.
Space: O(1) — only the dummy node and two pointers.

Gotchas:
    - Starting slow at dummy (not head) is what lands it one before the
      target, which is the node you need to relink.
    - Removing the head (n == length) works because of the dummy; return
      dummy.next, not head.
    - Single-node list with n = 1 returns None.

Alternatives:
    - Two passes: count the length L, then walk L - n steps from dummy
      and skip the next node — O(n) time, O(1) space.
"""

from typing import Optional


class ListNode:
    """A node in a singly linked list."""

    def __init__(self, val: int = 0, next_node: "ListNode | None" = None):
        self.val = val
        self.next = next_node


def remove_nth_from_end(
    head: Optional[ListNode], n: int
) -> Optional[ListNode]:
    """
    Remove the nth node from the end of the list and return the head.

        Input: 1 -> 2 -> 3 -> 4, n = 2  ->  1 -> 2 -> 4
    """
    dummy = ListNode(0, head)
    slow = dummy
    fast = head

    # Move fast n steps ahead.
    while n > 0 and fast:
        fast = fast.next
        n -= 1

    # slow.next is always set while fast is; checking it just tells
    # Pylance that slow can never become None.
    while fast and slow.next:
        slow = slow.next
        fast = fast.next

    # slow is now one before the node to remove; skip over it.
    if slow.next:
        slow.next = slow.next.next

    return dummy.next


def from_list(values: list[int]) -> Optional[ListNode]:
    """
    Build a linked list from a Python list and return its head.

        Input: [1, 2]  ->  1 -> 2
    """
    dummy = ListNode()
    tail = dummy
    for value in values:
        tail.next = ListNode(value)
        tail = tail.next
    return dummy.next


def to_list(head: Optional[ListNode]) -> list[int]:
    """
    Convert a linked list to a Python list of values.

        Input: 1 -> 2  ->  [1, 2]
    """
    values = []
    while head:
        values.append(head.val)
        head = head.next
    return values


def removed(values: list[int], n: int) -> list[int]:
    """
    Test helper: build a list, remove the nth from the end, return values.

        Input: [1, 2, 3, 4], 2  ->  [1, 2, 4]
    """
    return to_list(remove_nth_from_end(from_list(values), n))


if __name__ == "__main__":
    assert removed([1, 2, 3, 4], 2) == [1, 2, 4]
    assert removed([1, 2, 3, 4], 1) == [1, 2, 3]
    assert removed([1, 2, 3, 4], 4) == [2, 3, 4]
    assert removed([1, 2], 2) == [2]
    assert not removed([5], 1)
    print("All tests passed")
