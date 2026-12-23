"""
Problem: LRU Cache
Link: https://neetcode.io/problems/lru-cache/question

Implement a Least Recently Used (LRU) cache with a fixed capacity:
    - get(key): return the value if the key exists, else -1.
    - put(key, value): insert or update the key. If this pushes the
      cache over capacity, evict the least recently used key.
Both get and put count as "using" a key. Both must run in O(1).

    cache = LRUCache(2)
    put(1, 1); put(2, 2)
    get(1)       ->  1    (1 is now most recent)
    put(3, 3)            (over capacity: evict 2, the LRU)
    get(2)       ->  -1
    put(4, 4)            (evict 1)
    get(1)       ->  -1
    get(3)       ->  3
    get(4)       ->  4

Approach (hashmap + doubly linked list):
    - Hashmap {key: node} gives O(1) lookup.
    - Doubly linked list keeps usage order: left end = LRU, right
      end = MRU. Dummy `left` and `right` nodes mean there's always a
      prev and next, so no edge cases for empty lists or the ends.
    - On get or put: remove the node from wherever it is and re-insert
      it just before `right` (most recently used).
    - On overflow: the LRU node is left.next; unlink it and delete its
      key from the hashmap.

        left <-> [1] <-> [2] <-> [3] <-> right
                 LRU                MRU

Time:  O(1) per get / put — hashmap lookup plus a constant number of
       pointer updates.
Space: O(capacity) — one hashmap entry and one node per key.

Gotchas:
    - Store the key in the node too: on eviction you only have the node
      (left.next), and need its key to delete it from the hashmap.
    - Doubly linked, not singly: removing a node in O(1) needs its prev.
    - put on an existing key must remove the old node first, or the list
      keeps a stale duplicate.
    - Insert before checking capacity, then evict if over. (Evicting
      first would wrongly evict when updating an existing key.)

Alternatives:
    - collections.OrderedDict with move_to_end() and popitem(last=False)
      — O(1) per op, O(capacity) space. Fine in practice, but
      interviewers usually want the linked list built by hand.
    - Plain list of keys in usage order — O(n) per op to find and move
      a key.
"""


class Node:
    """A node in a doubly linked list, storing a key-value pair."""

    def __init__(self, key: int = 0, val: int = 0):
        self.key = key
        self.val = val
        self.next: Node | None = None
        self.prev: Node | None = None


class LRUCache:
    """A fixed-capacity cache that evicts the least recently used key."""

    def __init__(self, capacity: int):
        self.capacity = capacity
        self.cache: dict[int, Node] = {}  # {key: node}

        # Dummy nodes: left.next = LRU, right.prev = MRU
        self.left, self.right = Node(), Node()
        self.left.next, self.right.prev = self.right, self.left

    def remove(self, node: Node) -> None:
        """
        Unlink node from anywhere in the linked list.

            Input: left <-> 1 <-> 2 <-> right, node 1  ->  left <-> 2 <-> right
        """
        prev, nxt = node.prev, node.next
        prev.next, nxt.prev = nxt, prev

    def insert(self, node: Node) -> None:
        """
        Insert node at the MRU end (just before right).

            Input: left <-> 1 <-> right, node 2  ->  left <-> 1 <-> 2 <-> right
        """
        prev, nxt = self.right.prev, self.right
        prev.next, nxt.prev = node, node
        node.next, node.prev = nxt, prev

    def get(self, key: int) -> int:
        """
        Return the key's value and mark it most recent, or -1 if missing.

            Input: get(1) after put(1, 1)  ->  1
        """
        if key in self.cache:
            self.remove(self.cache[key])
            self.insert(self.cache[key])
            return self.cache[key].val

        return -1

    def put(self, key: int, value: int) -> None:
        """
        Insert or update key as most recent; evict the LRU if over capacity.

            Input: capacity 1, put(1, 1), put(2, 2)  ->  key 1 evicted
        """
        if key in self.cache:
            self.remove(self.cache[key])

        self.cache[key] = Node(key, value)
        self.insert(self.cache[key])

        if len(self.cache) > self.capacity:
            # left.next is the LRU node; pop it from the map by its key
            lru = self.cache.pop(self.left.next.key)
            self.remove(lru)


if __name__ == "__main__":
    cache = LRUCache(2)
    cache.put(1, 1)
    cache.put(2, 2)
    assert cache.get(1) == 1
    cache.put(3, 3)  # evicts 2
    assert cache.get(2) == -1
    cache.put(4, 4)  # evicts 1
    assert cache.get(1) == -1
    assert cache.get(3) == 3
    assert cache.get(4) == 4

    # Updating an existing key changes its value and makes it most recent
    cache = LRUCache(2)
    cache.put(1, 1)
    cache.put(2, 2)
    cache.put(1, 10)
    cache.put(3, 3)  # evicts 2, not 1
    assert cache.get(1) == 10
    assert cache.get(2) == -1

    # Capacity 1
    cache = LRUCache(1)
    cache.put(1, 1)
    cache.put(2, 2)
    assert cache.get(1) == -1
    assert cache.get(2) == 2
    print("All tests passed")
