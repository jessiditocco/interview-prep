"""
Problem: Evaluate Reverse Polish Notation
Link: https://neetcode.io/problems/evaluate-reverse-polish-notation

Given an array of string tokens representing a valid arithmetic
expression in Reverse Polish Notation, return its integer value.
    - Operators are '+', '-', '*' and '/'.
    - Operands are integers or the results of other operations.
    - Division between integers truncates toward zero.

    tokens = ["1", "2", "+", "3", "*", "4", "-"]  ->  5
    ((1 + 2) * 3) - 4 = 5

Constraints:
    1 <= len(tokens) <= 10^4
    tokens[i] is an operator or an integer in the range [-200, 200].

Approach (stack):
    In RPN, each operator applies to the two values that come right
    before it. A stack keeps exactly those values on top.
        - Number: push it onto the stack.
        - Operator: pop the top two values, apply the operator, and
          push the result back.
    When all tokens are processed, the one value left is the answer.

        token  stack
        1      [1]
        2      [1, 2]
        +      [3]
        3      [3, 3]
        *      [9]
        4      [9, 4]
        -      [5]

Time:  O(n) — each token is visited once, and each push/pop is O(1).
Space: O(n) — in the worst case the stack holds about n / 2 numbers.

Gotchas:
    - Order matters for '-' and '/'. The first pop is the RIGHT operand
      and the second pop is the LEFT one (num1 - num2, num1 / num2).
    - Python's // floors toward negative infinity (-7 // 2 == -4), but
      the problem wants truncation toward zero (-3). Use int(a / b).
    - Check for operators before calling int(token). Negative numbers
      like "-11" start with '-' but are numbers, so compare the whole
      token, not just its first character.
"""
from typing import List


def evaluate_reverse_polish_notation(tokens: List[str]) -> int:
    """
    Evaluate an expression in Reverse Polish Notation.

        Input: ["2", "1", "+", "3", "*"]  ->  9
    """
    stack = []
    for token in tokens:
        if token == "+":
            stack.append(stack.pop() + stack.pop())
        elif token == "-":
            num2, num1 = stack.pop(), stack.pop()
            stack.append(num1 - num2)
        elif token == "*":
            stack.append(stack.pop() * stack.pop())
        elif token == "/":
            num2, num1 = stack.pop(), stack.pop()
            # Truncate toward zero; // would floor negative results.
            stack.append(int(num1 / num2))
        else:
            stack.append(int(token))

    return stack[0]


if __name__ == "__main__":
    assert evaluate_reverse_polish_notation(
        ["1", "2", "+", "3", "*", "4", "-"]
    ) == 5
    assert evaluate_reverse_polish_notation(["2", "1", "+", "3", "*"]) == 9
    assert evaluate_reverse_polish_notation(["4", "13", "5", "/", "+"]) == 6
    assert evaluate_reverse_polish_notation(["-7", "2", "/"]) == -3
    assert evaluate_reverse_polish_notation(["42"]) == 42
    print("All tests passed")
