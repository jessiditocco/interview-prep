# Scaling Reads

Notes from Hello Interview — Part 2: The Patterns — Scaling Reads.

> **Why it matters:** Writes create data, reads consume it — and read traffic grows much faster. Going from hundreds to millions of users means serving huge read volume **without crushing the primary database**.

## The problem

- Opening Instagram triggers **100+ reads** (photo metadata, users, like counts, comments). You might post **one** photo a day.
- One tweet → thousands of reads. One Amazon product → hundreds of browses. YouTube: billions of views, millions of uploads.
- Read:write ratio starts around **10:1** and often hits **100:1+** for content-heavy apps.

**It's physics, not a bug.** CPU, memory, and disk I/O have hard limits. You can't code your way past them.

## The solution: a natural progression

```
1. Optimize within the DB   → indexes, hardware, denormalization, materialized views
2. Scale horizontally       → read replicas, sharding
3. Add external caching     → Redis/Memcached, CDN
```

> Most candidates jump straight to distributed caching. **Exhaust the simple options first** — a well-indexed database handles far more than most people think.

## 1. Optimize within your database

### Indexing

An index is a **sorted lookup table** pointing to rows — like the index at the back of a book.

| | Without index | With index |
|---|---|---|
| How | Full table scan (read every row) | Jump straight to matching rows |
| Cost | O(n) — 1M rows | O(log n) — ~20 entries |

```
Memory                      Disk
┌───────┐  1. load index    ┌────┬────┬────┬────┐
│ Index │ ───────────────>  │ P1 │ P2 │ P3 │ P4 │ ...
└───────┘  2. find page     └────┴────┴────┴────┘
           3. fetch only that page
```

| Index type | Good for |
|---|---|
| **B-tree** | General purpose (most common) — ranges, sorting |
| **Hash** | Exact-match lookups |
| **Full-text / geospatial** | Text search, location queries |

- **First move for any read problem:** index columns you **filter, join, or sort by** (e.g. `hashtag`, `price`, `email`).
- "Too many indexes slow writes" is **overblown**. Under-indexing kills more apps than over-indexing. Add indexes confidently in interviews.

See: [Database Indexing](../fundamentals/06_database_indexing.md).

### Hardware upgrades (vertical scaling)

| Upgrade | Benefit |
|---|---|
| HDD → SSD | 10–100x faster random I/O |
| More RAM | More of the dataset lives in memory |
| More / faster CPUs | More concurrent queries |

```
db.m6g.large (8 GB RAM, 100 GB disk)  ──>  db.r6g.4xlarge (128 GB RAM, 16 TB disk)
```

- Fast way to buy breathing room. Worth mentioning, but **rarely what the interviewer wants** — it sidesteps the question.

### Denormalization

- **Normalization** splits data across tables to avoid duplication → reads need **joins**.
- **Denormalization** stores redundant data in one place → reads are a **single-table lookup**.

```sql
-- Normalized: 4-table join on every order page
SELECT u.name, o.order_date, p.product_name, p.price
FROM users u
JOIN orders o       ON u.id = o.user_id
JOIN order_items oi ON o.id = oi.order_id
JOIN products p     ON oi.product_id = p.id
WHERE o.id = 12345;

-- Denormalized: one table with duplicated user/product fields
SELECT user_name, order_date, product_name, price
FROM order_summary
WHERE order_id = 12345;
```

| Pros | Cons |
|---|---|
| Fast, simple reads | More storage |
| No expensive joins | Writes must update multiple places (e.g. user renames) |

> ⚠️ **Classic read-vs-write trade-off.** Check the read:write ratio first. If writes are frequent, the complexity may not be worth it.

### Materialized views

Precompute expensive aggregations (via a background job) instead of calculating them on every request.

```sql
-- Instead of computing this on every page load...
CREATE MATERIALIZED VIEW product_ratings AS
SELECT p.id, AVG(r.rating) AS avg_rating
FROM products p
JOIN reviews r ON p.id = r.product_id
GROUP BY p.id;
```

Great for analytics-style queries across large datasets.

## 2. Scale your database horizontally

**Rule of thumb:** scale out (or add a cache) past **~50k–100k reads/sec** on a well-indexed DB. Rough, but good enough to justify the decision. See: [Numbers Crash Course](../fundamentals/11_numbers_crash_course.md).

### Read replicas

Copy data from the primary to extra servers. **Writes → primary. Reads → any replica.**

```
              writes
Client ───────────────> Leader (all data)
                          │ replicates (sync or async)
          ┌───────────────┼───────────────┐
          ▼               ▼               ▼
     Follower 1      Follower 2      Follower 3     <── reads
```

- **Leader-follower replication** is the standard setup.
- Bonus: **redundancy** — promote a replica if the primary dies.

| Replication | Pros | Cons |
|---|---|---|
| **Synchronous** | Consistent | Slower writes (wait for replicas) |
| **Asynchronous** | Fast writes | Replicas can be stale |

> ⚠️ **Replication lag** is a common interview question. Users may not see their own writes if they read from a lagging replica.

### Database sharding

Replicas spread load but every replica still holds **the full dataset**. Sharding **splits** the data.

Helps reads by: **smaller datasets → faster queries**, and **load spread across DBs**.

| Type | How | Example |
|---|---|---|
| **Functional** | Split by domain/feature | Posts DB, Users DB, Likes DB |
| **Geographic** | Split by region | US DB, LATAM DB, Asia DB — users read from nearby |

```
Functional:                      Geographic:
Server ──> DB1 (Posts)           US DB    LATAM DB
       ──> DB2 (Users)           ASIA DB  AFRICA DB
       ──> DB3 (Likes)
```

- Adds significant operational complexity and is **primarily a write-scaling technique**. For reads, **caching is usually more effective**.

See: [Sharding](../fundamentals/08_sharding.md).

## 3. Add external caching layers

**Why caches work:** access is **highly skewed** — millions read the same viral tweet or popular product. That's the same query over and over for data that rarely changes.

| | Database | Cache |
|---|---|---|
| Reads from | Disk + query execution | RAM, precomputed |
| Latency | Tens of ms | **Sub-millisecond** |

### Application-level caching (Redis / Memcached)

Sits between the app and the DB (**cache-aside**):

```
Client ──> Server ──1. check cache──> Cache
              │
              └──2. on miss: query DB, then populate cache──> Database
```

- Popular data (celebrity profiles) stays cached. Rarely used data gets cached on access, then expires.

**Cache invalidation strategies:**

| Strategy | How | Trade-off |
|---|---|---|
| **TTL** | Entries expire after a fixed time | Simple; stale until expiry |
| **Write-through invalidation** | Update/delete cache on DB write | Consistent; slower writes, error handling |
| **Write-behind invalidation** | Queue invalidations async | Faster writes; brief stale window |
| **Tagged invalidation** | Tag entries (`user:123:posts`), clear by tag | Handles complex deps; must maintain tags |
| **Versioned keys** | Version in key; bump on update | Simple, reliable; need version tracking |

- **Production combo:** short TTL (5–15 min) as a safety net + active invalidation for critical data (profiles, inventory). Less critical data (recommendations) can rely on TTL alone.
- **Let requirements set the TTL.** "Search results ≤ 30s stale" → TTL = 30s.

See: [Caching](../fundamentals/07_caching.md).

### CDN and edge caching

Cache at **global edge locations**, not just your data center. Modern CDNs cache API responses too, not only static assets.

```
Client (Tokyo) ──> CDN (Tokyo edge) ──miss──> Origin Server (Virginia)
```

- Latency: **~200ms → under 10ms**. Cached requests put **zero load** on origin.
- Can cut origin load by **90%+**.
- Good candidates: product pages, public profiles, search results, public posts.
- Trade-off: invalidating across many edge locations.

> ⚠️ **Only cache shared data at the CDN.** Private messages, preferences, and account settings have no hit-rate benefit — only one user ever requests them.

## When to use in interviews

- Nearly every interview ends with scaling talk; read scaling is the usual starting point for read-heavy apps.
- Walk through your API endpoints. For the **high-volume** ones: query optimization → caching → read replicas.
- **Call it out proactively:** *"This profile endpoint gets hit on every profile view — potentially billions of reads/day. I'll address that in the deep dive."*

### Common scenarios

| System | Read-scaling approach |
|---|---|
| **Bitly / URL shortener** | Extreme read:write ratio. Cache short→long URL in Redis with **no expiry** (URLs don't change). CDN for global traffic. DB only for cold links. |
| **Ticketmaster** | Event pages get hammered at on-sale time. Cache event details, venue, seat maps. **Don't cache seat availability** (overselling). Replicas for browsing; primary for purchases. |
| **News feeds** (FB, Twitter, LinkedIn) | Pre-compute feeds for active users, cache recent posts, paginate. Users only read the top few items. |
| **YouTube / video** | Cache metadata (titles, descriptions, thumbnails). View counts **eventually consistent** (update every few minutes). CDN for thumbnails. |

Other problems using this pattern: Instagram, YouTube Top K, Yelp, Distributed Cache, Rate Limiter, FB Post Search, Local Delivery, News Aggregator, Metrics Monitoring.

### When NOT to use

| Situation | Why |
|---|---|
| **Write-heavy** (Uber driver locations) | Ratio ~1:1–2:1. Scale writes first. |
| **Small scale** ("1,000 users") | One indexed DB handles thousands of QPS. Solve the real problem. |
| **Strong consistency** (payments, inventory) | Stale data causes real harm. Use aggressive invalidation / short TTLs if at all. |
| **Real-time collaboration** (Google Docs) | Every keystroke must be visible immediately; caching hurts. |

> Read scaling is about **reducing DB load**, not just latency. If the DB is fine but you need lower latency, that's a different problem (edge computing, etc.).

## Common deep dives

### 1. "Queries are getting slower as the dataset grows"

**Symptom:** 10k users → snappy. 10M users → simple lookups take 30s, DB CPU at 100%.

**Cause:** no indexes → full table scans. Login by email scans 10M rows × 200 bytes = **2 GB per lookup**. Joins without indexes multiply it to billions of comparisons.

**Fix:** add indexes.

```sql
EXPLAIN SELECT * FROM users WHERE email = 'user@example.com';
-- Seq Scan on users (cost=0.00..412,000.00 rows=1)

CREATE INDEX idx_users_email ON users(email);

EXPLAIN SELECT * FROM users WHERE email = 'user@example.com';
-- Index Scan using idx_users_email (cost=0.43..8.45 rows=1)
```

**Compound index column order matters.** Index on `(status, created_at)`:

| Query filters on | Uses index? |
|---|---|
| `status` | ✅ |
| `status` AND `created_at` | ✅ |
| `created_at` only | ❌ |

> Mention which columns you'll index when you sketch your schema.

### 2. "Millions of concurrent reads for the same cached key" (hot key)

**Symptom:** a celebrity posts. One key gets 500k req/s; the cache server handles ~50k. Timeouts → site down from **read traffic alone**.

**Cause:** caching assumes load spreads across many keys. Even in-memory, serializing + sending one value 500k times/sec saturates one server's CPU and network.

**Fix 1 — Request coalescing:** combine concurrent requests for the same key into **one** backend fetch.

```python
class CoalescingCache:
    def __init__(self):
        self.inflight = {}  # key -> Future

    async def get(self, key):
        # Someone is already fetching this key — wait for their result
        if key in self.inflight:
            return await self.inflight[key]

        future = asyncio.Future()
        self.inflight[key] = future
        try:
            value = await fetch_from_backend(key)
            future.set_result(value)
            return value
        finally:
            del self.inflight[key]
```

- Backend load drops from "every user" to **N requests**, where N = number of app servers.

**Fix 2 — Cache key fanout:** store copies of the hot value under multiple keys; clients pick one at random.

```
feed:taylor-swift:1 ┐
feed:taylor-swift:2 ├─ 10 copies → 500k req/s becomes 10 × 50k req/s
...                 │
feed:taylor-swift:10┘
```

- Trade-off: more memory, and invalidation must clear **all** copies. Worth it to stay online.

### 3. "An expired entry is rebuilt by everyone at once" (cache stampede)

**Symptom:** homepage gets 100k req/s from cache, 1-hour TTL. At expiry, all 100k miss **at the same instant** → 100k identical DB queries against a DB sized for ~1k/s. Self-inflicted DDoS.

**Cause:** expiration is binary — there one moment, gone the next. Popular keys and expensive rebuilds make it worse.

| Fix | How | Trade-off |
|---|---|---|
| **Distributed lock** | First request rebuilds; everyone else waits | Fragile: if rebuild fails/slow, thousands time out |
| **Probabilistic early refresh** | Near expiry, each request has a growing chance to refresh in the background (min 50: 1%, min 55: 5%, min 59: 20%) | Spreads rebuilds over the last 10–15 min; most users still get cached data |
| **Background refresh** | A job refreshes critical keys **before** expiry (e.g. every 50 min for a 60-min TTL) | Never stale, no user-triggered rebuilds; extra infra and wasted work |

> Use background refresh as insurance for your **most critical, most popular** data.

### 4. "Updates must be visible immediately" (cache invalidation)

Example: an organizer changes the venue address. Attendees can't see the old one for an hour. But data may live in **Redis, CDN edges, and browser caches**.

**Naive approach — delete the cache entry after a write.** Problems:
- Which caches? App, CDN, browser?
- What if the invalidation request fails?
- **Race condition:** a read lands between the delete and the new write → recomputes and re-caches **stale** data.

**Better — cache key versioning** (for single entities):

Store a `version` column in the DB. Make old entries **unreachable** instead of deleting them.

```
On write:                                On read:
1. BEGIN transaction                     1. Get version (cached "version key" or DB)
2. UPDATE the row                        2. Build key: event:123:v42
3. version = version + 1                 3. Read data with that key
4. COMMIT, cache data at event:123:v43   4. On miss: fetch from DB, cache under same key
```

```
event:123:v42   // before update — now unreachable, expires via TTL
event:123:v43   // after update — readers switch automatically
```

**Why it works:**
- **No race conditions** — the DB atomically assigns the new version, so a late writer can't overwrite newer data.
- **No partial invalidation** — you route around old caches instead of deleting them.
- CDN/browser caches naturally miss when the version is part of the URL/key.

| Trade-off | Detail |
|---|---|
| Extra lookup | Two cache reads per request (version + data) |
| Old versions pile up | Set TTLs to clean them up |
| Limited scope | Great for entities (profiles, products); not for search results or feeds |

**For computed data (feeds, search) — deleted items cache:**
- Keep a small cache of recently **deleted / hidden / changed** IDs.
- When serving a feed, filter out matches first.
- Serve mostly-correct cached data now; fix the big cached structures in the background.
- Great for **content moderation and privacy** changes.

**CDN invalidation:** hundreds of edge locations, and purges take time to propagate.
- Critical data → cache headers that **skip the CDN** (consistency over speed).
- Less critical → **short edge TTLs**, longer app-cache TTLs.

> Match consistency to the data: profiles can be 5 min stale; venue changes must be immediate. Don't use one strategy everywhere.

## Conclusion

- Read scaling is the **most common** scaling challenge — almost every content-heavy system.
- Progression: **indexes + denormalization → read replicas → caching (Redis, CDN)**.
- Don't skip to distributed caching. Show you know both the **performance wins** and the **operational cost** of each step.
- Aggressive caching for data that rarely changes; read replicas for data that must stay fresh.

## Cheat sheet

```
Problem        → reads grow 10–100x faster than writes; hardware limits are physics
Step 1: DB     → index filter/join/sort columns; denormalize; materialized views; bigger box
Step 2: Scale  → read replicas past ~50–100k reads/s; watch replication lag (sync vs async)
                 sharding (functional/geo) is mostly for writes
Step 3: Cache  → Redis cache-aside (sub-ms); CDN for shared public data (200ms → <10ms)
TTL            → set from staleness requirement; short TTL + active invalidation for critical data
Slow queries   → missing indexes; compound index order matters (leftmost prefix)
Hot key        → request coalescing (backend load = N servers); key fanout (key:1..key:10)
Stampede       → locks (fragile) < probabilistic early refresh < background refresh
Fresh updates  → versioned keys (event:123:v43) for entities; deleted-items cache for feeds
Don't use      → write-heavy, tiny scale, strict consistency, real-time collaboration
```
