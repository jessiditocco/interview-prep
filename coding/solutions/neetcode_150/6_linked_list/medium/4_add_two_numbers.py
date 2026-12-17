"""
Problem: Add Two Numbers
Link: https://neetcode.io/problems/add-two-numbers/question

Two non-empty linked lists each represent a non-negative integer, with
the digits stored in reverse order (321 is 1 -> 2 -> 3). Return their
sum as a linked list in the same reversed format.

    l1 = [1, 2, 3], l2 = [4, 5, 6]  ->  [5, 7, 9]     (321 + 654 = 975)
    l1 = [9], l2 = [9]              ->  [8, 1]        (9 + 9 = 18)

Approach (grade-school addition with a carry):
    Add the way you would on paper: ones digits first, keep the ones,
    carry the tens into the next column. The lists are already reversed,
    so walking them front to back goes ones -> tens -> hundreds.

        9 -> 2 -> 4     (429)
        4 -> 3 -> 8   + (834)
        -----------
        3 -> 6 -> 2 -> 1  (1263)

    If one list is shorter, use 0 for its missing digits. Build the
    result behind a dummy node.

Time:  O(max(m, n)) — one pass over the longer list (plus one carry).
Space: O(max(m, n)) — the output list; O(1) extra besides that.

Gotchas:
    - A carry can be left over after both lists end (983 + 212 = 1195),
      so keep looping while carry is non-zero, not just while a list
      has nodes left.
    - Lists can be different lengths — treat a finished list as 0.
    - Use total % 10 for the digit and total // 10 for the carry.
"""


class ListNode:
    """A node in a singly linked list."""

    def __init__(self, val: int = 0, next_node: "ListNode | None" = None):
        self.val = val
        self.next = next_node


def add_two_numbers(
    l1: ListNode | None, l2: ListNode | None
) -> ListNode | None:
    """
    Add two numbers stored as reversed digit lists.

        Input: [9, 2, 4], [4, 3, 8]  ->  [3, 6, 2, 1]
    """
    dummy = ListNode()
    curr = dummy

    carry = 0
    while l1 or l2 or carry:
        num1 = l1.val if l1 else 0
        num2 = l2.val if l2 else 0

        total = num1 + num2 + carry
        carry = total // 10
        curr.next = ListNode(total % 10)

        # Advance pointers.
        curr = curr.next
        l1 = l1.next if l1 else None
        l2 = l2.next if l2 else None

    return dummy.next


def from_list(values: list[int]) -> ListNode | None:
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


def to_list(head: ListNode | None) -> list[int]:
    """
    Convert a linked list to a Python list of values.

        Input: 1 -> 2  ->  [1, 2]
    """
    values = []
    while head:
        values.append(head.val)
        head = head.next
    return values


def added(a: list[int], b: list[int]) -> list[int]:
    """
    Test helper: build both lists, add them, and return the digits.

        Input: [9], [9]  ->  [8, 1]
    """
    return to_list(add_two_numbers(from_list(a), from_list(b)))


if __name__ == "__main__":
    assert added([1, 2, 3], [4, 5, 6]) == [5, 7, 9]
    assert added([9], [9]) == [8, 1]
    assert added([9, 2, 4], [4, 3, 8]) == [3, 6, 2, 1]
    assert added([3, 8, 9], [2, 1, 2]) == [5, 9, 1, 1]
    assert added([9, 9, 9], [1]) == [0, 0, 0, 1]
    assert added([0], [0]) == [0]
    print("All tests passed")
