# Offset vs Cursor Pagination

> **Why it matters:** Any endpoint that returns a list (feed, comments, search results, order history) needs pagination. Picking the right style shows you understand **performance at depth** and **consistency under concurrent writes**.

## The problem

- You can't return 10M rows in one response — too slow, too much memory, too much bandwidth.
- So you return a **page** at a time and give the client a way to ask for the next one.
- Two main ways to say "the next one": **offset** (skip N rows) or **cursor** (start after this row).

## Offset pagination

The client says **how many rows to skip** and **how many to return**.

```
GET /posts?offset=40&limit=20      (or ?page=3&page_size=20)
```

```sql
SELECT * FROM posts
ORDER BY created_at DESC
LIMIT 20 OFFSET 40;
```

```
rows:   [0 ........ 39][40 ...... 59][60 ...
         ^ scanned &    ^ returned
           thrown away
```

### Pros

- Dead simple to implement and reason about.
- **Random access** — jump straight to page 50, show "Page 3 of 87".
- Stateless and easy to cache (`?page=3` is a stable URL).

### Cons

- **Slow at depth.** The DB still reads and discards every skipped row. `OFFSET 1,000,000` scans 1M rows → **O(offset + limit)**.
- **Unstable under writes.** Rows shift while the user pages:

```
Page 1 returned: [A B C D E]
New post Z inserted at the top
Page 2 (offset=5): [E F G H I]   ← E shown twice (duplicate)

Page 1 returned: [A B C D E]
Post B deleted
Page 2 (offset=5): [G H I J K]   ← F skipped (never shown)
```

- Total counts (`SELECT COUNT(*)`) on big tables are expensive too.

## Cursor pagination (keyset / seek)

The client says **"give me rows after this one."** The cursor is a pointer to the last row seen — usually the sort key(s), often base64-encoded so the client treats it as opaque.

```
GET /posts?limit=20
→ { "data": [...], "next_cursor": "eyJ0cyI6IjIwMjYtMTEtMTIi..." }

GET /posts?limit=20&cursor=eyJ0cyI6IjIwMjYtMTEtMTIi...
```

```sql
-- cursor decodes to (created_at, id) of the last row on the previous page
SELECT * FROM posts
WHERE (created_at, id) < ('2026-11-12 10:00:00', 98765)
ORDER BY created_at DESC, id DESC
LIMIT 20;
```

```
index on (created_at, id):
  ... [row][row][row][CURSOR]→[next 20 rows]...
                     ^ B-tree seek here, O(log n)
```

### Pros

- **Fast at any depth.** With an index on the sort key, the DB **seeks** straight to the cursor → **O(log n + limit)**. Page 1 and page 50,000 cost the same.
- **Stable under writes.** New inserts above the cursor don't shift what comes next → no duplicates or skips.
- Natural fit for **infinite scroll** and real-time feeds.

### Cons

- **No random access** — can't jump to page 50 or show "Page 3 of 87". Only next (and prev, if you build it).
- More complex: the sort key must be **unique and stable** (add a tiebreaker like `id`).
- Sorting by multiple/arbitrary columns means a more complex cursor and a matching index.
- Cursors can go stale if the row they point to is deleted (usually fine — `<` comparison still works on values).

## Side-by-side

| | Offset | Cursor |
|---|---|---|
| Request | `?offset=40&limit=20` | `?cursor=abc&limit=20` |
| Query | `LIMIT 20 OFFSET 40` | `WHERE key < :cursor ORDER BY key LIMIT 20` |
| Cost at depth | O(offset + limit) — gets slower | O(log n + limit) — constant |
| Jump to page N | Yes | No |
| Total page count | Yes (with a `COUNT`) | Not naturally |
| Concurrent inserts/deletes | Duplicates / skipped rows | Stable |
| Complexity | Low | Medium |
| Needs index on sort key | Helps | **Required** to be fast |
| Best for | Admin tables, search results, small datasets | Feeds, timelines, chat, large/live datasets, APIs |

## Gotchas

- **Tiebreaker.** `created_at` alone isn't unique — two posts in the same ms get skipped/duplicated. Always sort by `(created_at, id)` and put both in the cursor.
- **Opaque cursors.** Base64-encode the cursor so clients don't parse or construct it; you can change the format later.
- **Index must match the sort.** `ORDER BY created_at DESC, id DESC` needs an index on `(created_at, id)`.
- **"Has more?"** Fetch `limit + 1` rows; if you get the extra one, there's a next page (and drop it from the response).
- **Previous page** with cursors: flip the comparison (`>`) and sort direction, then reverse the results.
- **Filters change the cursor's meaning.** If the user changes filters/sort, start from a fresh cursor.

## Beyond a single DB

- **Sharded data:** offset across shards is painful (each shard must return `offset + limit` rows, then merge). Cursors work better — each shard seeks to the cursor and returns `limit`, then merge-sort.
- **Precomputed feeds (Redis sorted sets):** `ZREVRANGEBYSCORE feed:{user} (last_score -inf LIMIT 0 20` — the score *is* the cursor.
- **Search engines (Elasticsearch):** deep `from/size` is capped (default 10k) — use `search_after`, which is cursor pagination.

## Interview tips

- **Always paginate list endpoints** — saying it at all is most of the credit.
- Default to **cursor** for feeds, timelines, chat, notifications, or anything large/real-time. Say *why*: constant cost at depth + no duplicates when new items arrive.
- Offset is fine for small, mostly static data or when the UI needs page numbers (admin dashboards, search result pages).
- Mention the cursor is `(sort_key, id)` and backed by an index — that's the detail that signals depth.

## Cheat sheet

```
Offset:  ?offset=N&limit=K   → LIMIT K OFFSET N
         + simple, page numbers   - slow deep, dupes/skips on writes

Cursor:  ?cursor=C&limit=K   → WHERE (ts,id) < C ORDER BY ts,id LIMIT K
         + O(log n) any depth,    - no jump-to-page,
           stable under writes      needs unique sort key + index

Feed / infinite scroll / big table  → cursor
Admin table / page numbers / small  → offset
```

See also: [API Design — Pagination](../fundamentals/04_api_design.md), [Database Indexing](../fundamentals/06_database_indexing.md), [Scaling Reads](2_scaling_reads.md).
