"""
Problem: Merge Two Sorted Linked Lists
Link: https://neetcode.io/problems/merge-two-sorted-linked-lists/question

Given the heads of two sorted linked lists list1 and list2, merge them
into one sorted linked list made up of the original nodes and return
its head.

    list1 = [1, 2, 4], list2 = [1, 3, 5]  ->  [1, 1, 2, 3, 4, 5]
    list1 = [],        list2 = [1, 2]     ->  [1, 2]
    list1 = [],        list2 = []         ->  []

Approach (dummy head + tail pointer):
    Start with a dummy node and a tail pointer at it. While both lists
    have nodes, attach the smaller head to tail.next, advance that
    list, then advance tail. When one list runs out, the other is
    already sorted, so attach the rest of it in one step. Return
    dummy.next.

        list1 = 1 -> 2 -> 4,  list2 = 1 -> 3 -> 5

        compare   take      merged so far
        1 vs 1    list2 1   1
        1 vs 3    list1 1   1 -> 1
        2 vs 3    list1 2   1 -> 1 -> 2
        4 vs 3    list2 3   1 -> 1 -> 2 -> 3
        4 vs 5    list1 4   1 -> 1 -> 2 -> 3 -> 4
        list1 empty: attach 5 -> 1 -> 1 -> 2 -> 3 -> 4 -> 5

Time:  O(n + m) — each node is visited once.
Space: O(1) — nodes are relinked in place; only the dummy node and a
       couple of pointers are extra.

Gotchas:
    - The dummy node avoids special-casing which list provides the
      head (and handles both lists being empty).
    - Don't forget to attach the leftover tail after the loop.
    - Remember to advance tail after each attach.

Alternatives:
    - Recursion: merge(l1, l2) picks the smaller head and sets its
      next to merge(rest, other) — O(n + m) time, O(n + m) space for
      the call stack.
"""

from typing import Optional


class ListNode:
    """A node in a singly linked list."""

    def __init__(self, val: int = 0, next_node: "ListNode | None" = None):
        self.val = val
        self.next = next_node


def merge_two_lists(
    list1: Optional[ListNode], list2: Optional[ListNode]
) -> Optional[ListNode]:
    """
    Merge two sorted linked lists and return the head of the result.

        Input: [1, 2, 4], [1, 3, 5]  ->  [1, 1, 2, 3, 4, 5]
    """
    dummy = ListNode()
    tail = dummy

    while list1 and list2:
        if list1.val < list2.val:
            tail.next = list1
            list1 = list1.next
        else:
            tail.next = list2
            list2 = list2.next

        tail = tail.next

    # One list is exhausted; attach whatever remains of the other.
    tail.next = list1 if list1 else list2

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


if __name__ == "__main__":
    def merge(a: list[int], b: list[int]) -> list[int]:
        """
        Merge two Python lists via their linked-list forms.

            Input: [1], [0]  ->  [0, 1]
        """
        return to_list(merge_two_lists(from_list(a), from_list(b)))

    assert merge([1, 2, 4], [1, 3, 5]) == [1, 1, 2, 3, 4, 5]
    assert merge([], [1, 2]) == [1, 2]
    assert merge([], []) == []
    assert merge([5], [1, 2]) == [1, 2, 5]
    print("All tests passed")
