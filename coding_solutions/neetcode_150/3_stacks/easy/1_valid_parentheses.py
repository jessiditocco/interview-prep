"""
https://neetcode.io/problems/validate-parentheses/question?list=neetcode150


Valid Parentheses

You are given a string s consisting of the following characters: '(', ')', '{', '}', '[' and ']'.

The input string s is valid if and only if:

Every open bracket is closed by the same type of close bracket.
Open brackets are closed in the correct order.
Every close bracket has a corresponding open bracket of the same type.
Return true if s is a valid string, and false otherwise.

Example 1:

Input: s = "[]"

Output: true
Example 2:

Input: s = "([{}])"

Output: true
Example 3:

Input: s = "[(])"

Output: false
Explanation: The brackets are not closed in the correct order.

Constraints:

Solution:
Parenehteiss are valid if they have an opening and closing tag, and in an order in which the opening tag is closed
immeditatley by the closing tag. Example:
- [] True, because close tag follows open tag imediatley
- [{}] True because the iner {} is closed before the outer tags
- [{] False, because the inner { doesn't have a closing tag

Str:
[]

Stack: [ [, ]]

1. Loop through the array. If we see an opening tag, push it onto the stack. If we see a closing tag,
pop the recent tag off the stack. The most recent opening tag should close that tag first.
2. If we pop the tag and it's not the complement of the closing tag we're on, return false.
3. If we get all the way to the end, if stack is empty - valid, if not, invalid.
"""


def is_valid_parenthesis(s: str) -> bool:
    pairs = {
        ")": "(",
        "]": "[",
        "}": "{"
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
    assert is_valid_parenthesis("[]") is True
    assert is_valid_parenthesis("([{}])") is True
    assert is_valid_parenthesis("[(])") is False
    assert is_valid_parenthesis("(){}[]") is True
