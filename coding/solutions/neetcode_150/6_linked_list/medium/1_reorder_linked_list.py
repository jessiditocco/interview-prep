"""
Problem: Reorder Linked List
Link: https://neetcode.io/problems/reorder-linked-list/question

Given the head of a singly linked list with nodes at positions
0, 1, ..., n - 1, reorder the nodes (not the values) in place to:

    [0, n-1, 1, n-2, 2, n-3, ...]

    head = [2, 4, 6, 8]      ->  [2, 8, 4, 6]
    head = [2, 4, 6, 8, 10]  ->  [2, 10, 4, 8, 6]

Approach (find middle + reverse + merge):
    1. Find the middle with slow/fast pointers. Cut the list after slow
       so the first half ends there.
    2. Reverse the second half.
    3. Merge: alternate one node from the first half, one from the
       reversed second half, until the second half runs out.

        2 -> 4 -> 6 -> 8 -> 10
        first:  2 -> 4 -> 6        second (reversed):  10 -> 8
        merged: 2 -> 10 -> 4 -> 8 -> 6

Time:  O(n) — find middle, reverse, and merge are each one pass.
Space: O(1) — nodes are relinked in place; only a few pointers are used.

Gotchas:
    - Cut the list (slow.next = None) or the first half still points
      into the reversed second half and you get a cycle.
    - The first half is the same length or longer, so l2 runs out first.
    - Save both .next pointers before relinking in the merge.
    - Empty list: slow is None, so slow.next would crash — guard it.

Alternatives:
    - Copy nodes into an array, then use two pointers (i, j) from both
      ends to relink — O(n) time, O(n) space.
"""

from typing import Optional


class ListNode:
    """A node in a singly linked list."""

    def __init__(self, val: int = 0, next_node: "ListNode | None" = None):
        self.val = val
        self.next = next_node


def reorder_list(head: Optional[ListNode]) -> None:
    """
    Reorder the list in place to [0, n-1, 1, n-2, ...].

        Input: 2 -> 4 -> 6 -> 8  ->  2 -> 8 -> 4 -> 6
    """
    if not head:
        return

    # Find the middle; slow ends at the tail of the first half.
    # slow.next is always set when fast.next is; checking it just tells
    # Pylance that slow can never become None.
    slow, fast = head, head
    while fast and fast.next and slow.next:
        slow = slow.next
        fast = fast.next.next

    # Cut off and reverse the second half.
    second = slow.next
    slow.next = None
    prev = None
    while second:
        next_node = second.next
        second.next = prev
        prev = second
        second = next_node

    # Merge the two halves, alternating nodes.
    # l1 can't run out before l2 (first half is never shorter); checking
    # it just tells Pylance that l1 isn't None.
    l1, l2 = head, prev
    while l1 and l2:
        next1, next2 = l1.next, l2.next
        l1.next = l2
        l2.next = next1
        l1 = next1
        l2 = next2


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


def reordered(values: list[int]) -> list[int]:
    """
    Test helper: build a list, reorder it, and return its values.

        Input: [2, 4, 6, 8]  ->  [2, 8, 4, 6]
    """
    head = from_list(values)
    reorder_list(head)
    return to_list(head)


if __name__ == "__main__":
    assert reordered([2, 4, 6, 8]) == [2, 8, 4, 6]
    assert reordered([2, 4, 6, 8, 10]) == [2, 10, 4, 8, 6]
    assert reordered([0, 1, 2, 3, 4, 5, 6]) == [0, 6, 1, 5, 2, 4, 3]
    assert reordered([1, 2]) == [1, 2]
    assert reordered([1]) == [1]
    assert not reordered([])
    print("All tests passed")
