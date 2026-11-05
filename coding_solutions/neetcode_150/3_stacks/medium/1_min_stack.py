"""
Problem: Min Stack
Link: https://neetcode.io/problems/minimum-stack

Design a stack that supports push, pop, top and getMin, each in O(1)
time.
    - push(val) pushes val onto the stack.
    - pop() removes the top element.
    - top() returns the top element.
    - getMin() returns the smallest element in the stack.

    push(1), push(2), push(0)
    getMin()  ->  0
    pop()
    top()     ->  2
    getMin()  ->  1

Constraints:
    -2^31 <= val <= 2^31 - 1
    pop, top and getMin are always called on a non-empty stack.
    At most 3 * 10^4 calls in total.

Approach (two stacks):
    Push, pop and top are already O(1) on a Python list. The tricky part
    is the min: a single min variable breaks when the min is popped,
    because you no longer know what the next smallest value is.

    So keep a second stack, min_stack, where min_stack[i] is the min of
    everything in stack[0..i]. Both stacks always have the same length.
        - push(val): push val onto stack, and push
          min(val, current min) onto min_stack.
        - pop(): pop from both stacks. The min "rolls back" to what it
          was before that element was pushed.
        - getMin(): the top of min_stack.

        push -2    stack: [-2]          min_stack: [-2]
        push  0    stack: [-2, 0]       min_stack: [-2, -2]
        push -3    stack: [-2, 0, -3]   min_stack: [-2, -2, -3]
        pop        stack: [-2, 0]       min_stack: [-2, -2]
        getMin  ->  -2

Time:  O(1) — every operation is a list append, pop or index at [-1].
Space: O(n) — min_stack stores one extra value per element.

Gotchas:
    - On the first push, min_stack is empty, so the current min is just
      val. Don't read min_stack[-1] before checking it's non-empty.
    - Always pop from both stacks together, or they get out of sync.
    - Duplicate mins work fine, since every push records its own min.

Alternatives:
    - Store (val, current_min) tuples in one stack. Same O(1) time and
      O(n) space, one list instead of two.
    - Only push onto min_stack when val <= current min, and only pop it
      when the popped value equals the min. Same Big O, but uses less
      space when the min rarely changes. Use <=, not <, so duplicate
      mins are kept.
"""


class MinStack:
    """A stack that also returns its minimum element in O(1) time."""

    def __init__(self) -> None:
        self.stack: list[int] = []
        self.min_stack: list[int] = []

    def push(self, val: int) -> None:
        """
        Push val, and record the min of the stack including val.

            push(1), push(2)  ->  stack [1, 2], min_stack [1, 1]
        """
        self.stack.append(val)
        current_min = self.min_stack[-1] if self.min_stack else val
        self.min_stack.append(min(val, current_min))

    def pop(self) -> None:
        """
        Remove the top element from both stacks.

            stack [1, 2], min_stack [1, 1]  ->  stack [1], min_stack [1]
        """
        self.stack.pop()
        self.min_stack.pop()

    def top(self) -> int:
        """
        Return the top element without removing it.

            stack [1, 2]  ->  2
        """
        return self.stack[-1]

    def getMin(self) -> int:  # pylint: disable=invalid-name
        """
        Return the smallest element in the stack.

            stack [1, 2, 0]  ->  0
        """
        return self.min_stack[-1]


if __name__ == "__main__":
    min_stack = MinStack()
    min_stack.push(1)
    min_stack.push(2)
    min_stack.push(0)
    assert min_stack.getMin() == 0
    min_stack.pop()
    assert min_stack.top() == 2
    assert min_stack.getMin() == 1

    # Duplicate mins: popping one copy keeps the other.
    dupes = MinStack()
    dupes.push(0)
    dupes.push(1)
    dupes.push(0)
    dupes.pop()
    assert dupes.getMin() == 0
    print("All tests passed")
