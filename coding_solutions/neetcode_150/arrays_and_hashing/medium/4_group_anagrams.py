"""
Problem: Group Anagrams
Link: https://neetcode.io/problems/anagram-groups/question?list=neetcode150

REVISIT

Given an array of strings strs, group all anagrams together into sublists.
The output can be in any order. An anagram has exactly the same characters
as another string, possibly in a different order.

    Input: strs = ["act", "pots", "tops", "cat", "stop", "hat"]
        ->  [["hat"], ["act", "cat"], ["stop", "pots", "tops"]]
    Input: strs = ["x"]   ->  [["x"]]
    Input: strs = [""]    ->  [[""]]

Constraints:
    1 <= strs.length <= 1000
    0 <= strs[i].length <= 100
    strs[i] is made up of lowercase English letters.

Approach:
    Two words are anagrams if they have the same count of each letter.
    For each word, build a 26-slot count array (index = letter - 'a') and
    turn it into a tuple so it can be a dict key. Map that key to the list
    of words with those counts, then return the dict's values as a list.

        "act" and "cat" -> key (1, 0, 1, 0, ..., 1, ...)
        {(1, 0, 1, ...): ["act", "cat"], ...}

Time:  O(n * k) — n words, and each word takes O(k) to count (k = length
       of the longest word) plus O(26) to build the tuple key.
Space: O(n * k) — the dict stores every word once, plus one 26-int key per
       group. The output holds the same words, so it's O(n * k) either way.

Gotchas:
    - Lists can't be dict keys (they're mutable). Convert to a tuple.
    - `dict.values()` returns a dict_values view, not a list. Wrap it in
      list() so the return type matches and `==` with a list works.
    - The empty string is valid: its key is all zeros, so [""] -> [[""]].
    - Output order isn't fixed, so tests must ignore order both inside
      each group and across groups.

Alternatives:
    - Sort each word and use the sorted string as the dict key.
      O(n * k log k) time, O(n * k) space.
    - Sort each word, then for each word scan all the others for a match.
      O(n^2 * k) time (plus sorting), O(n * k) space.
"""
from collections import defaultdict


def group_anagrams(strs: list[str]) -> list[list[str]]:
    """
    Group the words in strs that are anagrams of each other.

        Input: ["act", "cat", "hat"]  ->  [["act", "cat"], ["hat"]]
    """
    groups = defaultdict(list)  # letter-count tuple -> words with it

    for word in strs:
        counts = [0] * 26

        for char in word:
            # Shift the code point so 'a' -> 0, 'b' -> 1, ... 'z' -> 25.
            idx = ord(char) - ord("a")
            counts[idx] += 1

        groups[tuple(counts)].append(word)

    return list(groups.values())


def normalize(groups: list[list[str]]) -> list[list[str]]:
    """
    Sort inside each group, then sort the groups, so order is ignored.

        Input: [["cat", "act"], ["hat"]]  ->  [["act", "cat"], ["hat"]]
    """
    return sorted(sorted(group) for group in groups)


if __name__ == "__main__":
    assert normalize(
        group_anagrams(["act", "pots", "tops", "cat", "stop", "hat"])
    ) == normalize([["hat"], ["act", "cat"], ["stop", "pots", "tops"]])
    assert normalize(group_anagrams(["x"])) == [["x"]]
    assert normalize(group_anagrams([""])) == [[""]]
    assert normalize(group_anagrams(["ab", "ba", "abc"])) == normalize(
        [["ab", "ba"], ["abc"]])
    print("All tests passed")
