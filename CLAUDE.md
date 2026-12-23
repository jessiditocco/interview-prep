# CLAUDE.md

Personal software engineering interview prep knowledge base. Built up step by step — only add what's asked for.

## Layout

- `coding/`
  - `guides/` — Markdown concept guides (Big O, data structures, patterns).
  - `solutions/` — Python solutions to coding problems.
- `system_design/` — Markdown system design notes.
- `apps/` — Small standalone study apps (e.g. HTML flashcards).

## General conventions

- Use snake_case for all file and folder names (Python modules must be snake_case; Markdown matches for consistency).
- Keep everything lightweight. Guides and system design notes are Markdown only.
- Code examples and solutions are in Python.
- Don't overwrite or restructure existing files unless explicitly asked.

## Tooling

Configured in `pyproject.toml`; dev tools installed into `.venv` with `uv sync`.

- Lint: `uv run ruff check .` (add `--fix` for auto-fixes)
- Format: `uv run ruff format .`
- Type check: `uv run pyright`
- Use modern typing: `X | None`, `list[int]`. No `Optional`/`List` imports.
- New or edited Python files should pass all three cleanly.

## Coding guides (`coding/guides/`)

- One topic per file, snake_case filename prefixed with a two-digit number in the order guides are added (e.g. `01_big_o_notation.md`, `02_arrays_and_hashing.md`). Use the next number after the highest existing one.
- Approachable tone: plain-English explanation first, then short Python examples.
- Prefer tables and short bullet lists over long prose. End with a quick-reference cheat sheet when it helps.

## Coding solutions (`coding/solutions/`)

Workflow:

1. The user attempts the problem themselves first. Don't write or suggest a full solution unless asked — hints only if requested.
2. Once they're done, store *their* solution in a clean format. Preserve their approach and logic; tidy naming, formatting, and structure only. Point out bugs rather than silently rewriting the approach.
3. Add link to the question on NeetCode or whatever platform. Prompt me if I don't provide it.

File format:

- Filename: snake_case problem name prefixed with a number in the order solved, e.g. `1_contains_duplicate.py`, `2_valid_anagram.py`. Use the next number after the highest existing one in that folder.
- Every file starts with a module docstring containing:
  - **Problem** — short problem statement (and source/link if known).
  - **Approach** — a few lines on the idea / pattern used.
  - **Time complexity** — Big O with a one-line justification.
  - **Space complexity** — Big O with a one-line justification (note whether output space is counted).
  - **Gotchas** — edge cases, off-by-ones, pitfalls.
  - Optionally: alternative approaches and their complexity.
- Every function also gets its own docstring (pylint flags missing function docstrings). Keep it short: what the function does plus an example input/output.
- Keep lines at 79 characters or fewer (flake8 E501).
- Use type hints and a small `if __name__ == "__main__":` block with a few example asserts.

Template:

```python
"""
Problem: <name>
<one or two sentence statement>

Approach:
    <pattern / key idea>

Time:  O(?) — <why>
Space: O(?) — <why>

Gotchas:
    - <edge case>

Alternatives:
    - <approach> — O(?) time, O(?) space
"""


def solution(...) -> ...:
    """
    <what the function does>

        Input: ...  ->  ...
    """
    ...


if __name__ == "__main__":
    assert solution(...) == ...
    print("All tests passed")
```

## System design (`system_design/`)

- Markdown only, one topic per file, snake_case filenames.
- Keep notes skimmable: headings, bullets, tables, simple ASCII diagrams.
