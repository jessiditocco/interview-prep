"""
Problem: Reverse Linked List
Link: https://neetcode.io/problems/reverse-a-linked-list/question

Given the head of a singly linked list, reverse the list and return the
new head.

    head = [0, 1, 2, 3]  ->  [3, 2, 1, 0]
    head = []            ->  []

Approach (iterative, three pointers):
    Walk the list with curr, keeping prev one step behind. At each node:
        1. Save curr.next (otherwise it's lost once we relink).
        2. Point curr.next back at prev.
        3. Move prev and curr one step forward.
    When curr falls off the end, prev is the old tail = new head.

        0 -> 1 -> 2 -> 3

        prev  curr  next_node  after relink
        None  0     1          None <- 0
        0     1     2          None <- 0 <- 1
        1     2     3          None <- 0 <- 1 <- 2
        2     3     None       None <- 0 <- 1 <- 2 <- 3
        3     None  -          return prev (3)

Time:  O(n) — each node is visited once.
Space: O(1) — nodes are relinked in place; only a few pointers are used.

Gotchas:
    - Save next_node before overwriting curr.next.
    - Return prev, not curr (curr is None at the end).
    - Empty list: the loop never runs and prev (None) is returned.

Alternatives:
    - Recursion: reverse the rest, then set head.next.next = head and
      head.next = None — O(n) time, O(n) space for the call stack.
"""

from typing import Optional


class ListNode:
    """A node in a singly linked list."""

    def __init__(self, val: int = 0, next_node: "ListNode | None" = None):
        self.val = val
        self.next = next_node


def reverse_list(head: Optional[ListNode]) -> Optional[ListNode]:
    """
    Reverse a linked list in place and return the new head.

        Input: 0 -> 1 -> 2 -> 3  ->  3 -> 2 -> 1 -> 0
    """
    prev = None
    curr = head

    while curr:
        next_node = curr.next  # save before relinking
        curr.next = prev
        prev = curr
        curr = next_node

    return prev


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


if __name__ == "__main__":
    assert to_list(reverse_list(from_list([0, 1, 2, 3]))) == [3, 2, 1, 0]
    assert to_list(reverse_list(from_list([1]))) == [1]
    assert to_list(reverse_list(from_list([]))) == []
    print("All tests passed")
