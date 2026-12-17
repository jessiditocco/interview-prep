"""
Problem: Copy Linked List with Random Pointer
Link:
    https://neetcode.io/problems/copy-linked-list-with-random-pointer/question

Each node has a next pointer and a random pointer that may point to any
node in the list, or None. Return a deep copy of the list: n new nodes
whose next and random pointers point only at other new nodes.

Lists are shown as [val, random_index] pairs:

    head = [[3, None], [7, 3], [4, 0], [5, 1]]  ->  same shape, new nodes
    head = [[1, None], [2, 2], [3, 2]]          ->  same shape, new nodes

Approach (hash map, two passes):
    1. Walk the list and create a copy of every node (value only),
       storing old node -> new node in a map.
    2. Walk again and wire up each copy's next and random by looking up
       the copies of the original's next and random in the map.

    The map is seeded with {None: None} so a None next/random maps to
    None without a special case.

Time:  O(n) — two passes over the list, O(1) map lookups.
Space: O(n) — the map holds one entry per node (plus the n new nodes,
       which are the output).

Gotchas:
    - You can't set random in the first pass: it may point to a node
      further down that hasn't been copied yet. That's why it's two
      passes.
    - Seed the map with None -> None, or old_to_new[curr.next] raises a
      KeyError at the tail (and for any random that's None).
    - Empty list: the loops don't run and old_to_new[None] returns None.
    - Copies must never point at original nodes — always go through the
      map.

Alternatives:
    - One pass with the map, creating copies lazily on first lookup
      (e.g. collections.defaultdict) — O(n) time, O(n) space.
    - Interleave copies into the original (A -> A' -> B -> B'), set
      random as curr.next.random = curr.random.next, then split the
      lists apart — O(n) time, O(1) extra space.
"""


class Node:
    """A linked list node with an extra random pointer."""

    def __init__(
        self,
        x: int,
        next_node: "Node | None" = None,
        random: "Node | None" = None,
    ):
        self.val = int(x)
        self.next = next_node
        self.random = random


def copy_random_list(head: Node | None) -> Node | None:
    """
    Return a deep copy of a linked list with random pointers.

        Input: [[1, None], [2, 2], [3, 2]]  ->  [[1, None], [2, 2], [3, 2]]
    """
    # Seed None -> None so a missing next/random maps to None.
    old_to_new = {}
    old_to_new[None] = None

    # Pass 1: copy every node's value.
    curr = head
    while curr:
        old_to_new[curr] = Node(curr.val)
        curr = curr.next

    # Pass 2: wire up next and random on the copies.
    curr = head
    while curr:
        new_node = old_to_new[curr]
        new_node.next = old_to_new[curr.next]
        new_node.random = old_to_new[curr.random]
        curr = curr.next

    return old_to_new[head]


def from_pairs(pairs: list[tuple[int, int | None]]) -> Node | None:
    """
    Build a list from [val, random_index] pairs and return its head.

        Input: [(1, None), (2, 0)]  ->  1 -> 2 (2.random = 1)
    """
    nodes = [Node(val) for val, _ in pairs]
    for i, (_, random_index) in enumerate(pairs):
        if i + 1 < len(nodes):
            nodes[i].next = nodes[i + 1]
        if random_index is not None:
            nodes[i].random = nodes[random_index]
    return nodes[0] if nodes else None


def to_pairs(head: Node | None) -> list[tuple[int, int | None]]:
    """
    Convert a list to [val, random_index] pairs.

        Input: 1 -> 2 (2.random = 1)  ->  [(1, None), (2, 0)]
    """
    nodes = []
    while head:
        nodes.append(head)
        head = head.next
    index = {id(node): i for i, node in enumerate(nodes)}
    return [
        (node.val, index[id(node.random)] if node.random else None)
        for node in nodes
    ]


def all_nodes(head: Node | None) -> set[int]:
    """
    Test helper: return the ids of every node in the list.

        Input: 1 -> 2  ->  {id(node1), id(node2)}
    """
    ids = set()
    while head:
        ids.add(id(head))
        head = head.next
    return ids


def check(pairs: list[tuple[int, int | None]]) -> bool:
    """
    Test helper: copy the list, check the shape matches and no node of
    the copy is shared with the original.

        Input: [(1, None), (2, 0)]  ->  True
    """
    original = from_pairs(pairs)
    copy = copy_random_list(original)
    shares_nodes = bool(all_nodes(original) & all_nodes(copy))
    return to_pairs(copy) == pairs and not shares_nodes


if __name__ == "__main__":
    assert check([(3, None), (7, 3), (4, 0), (5, 1)])
    assert check([(1, None), (2, 2), (3, 2)])
    assert check([(1, 0)])
    assert check([(1, None)])
    assert check([])
    assert copy_random_list(None) is None
    print("All tests passed")
