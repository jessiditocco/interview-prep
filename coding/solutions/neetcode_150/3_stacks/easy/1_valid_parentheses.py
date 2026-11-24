"""
Problem: Valid Parentheses
Link: https://neetcode.io/problems/validate-parentheses

Given a string s made of '(', ')', '{', '}', '[' and ']', return True if
it is valid:
    - Every open bracket is closed by the same type of close bracket.
    - Open brackets are closed in the correct order.
    - Every close bracket has a matching open bracket.

    Input: s = "[]"      ->  True
    Input: s = "([{}])"  ->  True
    Input: s = "[(])"    ->  False   (closed in the wrong order)

Approach (stack):
    The most recent unclosed open bracket must be the first one closed,
    which is last-in, first-out, so use a stack.
        - Open bracket: push it onto the stack.
        - Close bracket: pop the top. If the stack is empty, or the top
          isn't the matching open bracket, it's invalid.
    At the end, the string is valid only if the stack is empty (no
    leftover unclosed brackets).

        "[{]"
         [      push        stack: [
          {     push        stack: [ {
           ]    pop {  !=  [   ->  False

    Map each close bracket to its open bracket ({")": "(", ...}), so
    "char in pairs" tells you it's a close bracket and pairs[char] gives
    the open bracket it needs.

Time:  O(n) — one pass; each push and pop is O(1).
Space: O(n) — worst case the stack holds every char (e.g. "((((").

Gotchas:
    - Check the stack is empty before popping: a leading close bracket
      like "]" would otherwise raise IndexError.
    - Return len(stack) == 0, not True: "((" never fails during the loop
      but still has unclosed brackets.
    - An odd-length string can never be valid (optional early exit).
"""


def is_valid_parentheses(s: str) -> bool:
    """
    Return True if every bracket in s is closed in the correct order.

        Input: "([{}])"  ->  True
        Input: "[(])"    ->  False
    """
    pairs = {
        ")": "(",
        "]": "[",
        "}": "{",
    }
    stack = []

    for char in s:
        if char in pairs:
            if not stack or stack.pop() != pairs[char]:
                return False
        else:
            stack.append(char)

    return len(stack) == 0


if __name__ == "__main__":
    assert is_valid_parentheses("[]") is True
    assert is_valid_parentheses("([{}])") is True
    assert is_valid_parentheses("[(])") is False
    assert is_valid_parentheses("(){}[]") is True
    assert is_valid_parentheses("]") is False
    assert is_valid_parentheses("((") is False
    print("All tests passed")
