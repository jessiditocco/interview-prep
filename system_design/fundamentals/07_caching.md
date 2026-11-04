# Caching

Notes from [Hello Interview — System Design: Caching](https://www.hellointerview.com/learn/courses/system-design/lesson/foundations/caching).

> **Why it matters:** Caching comes up in almost every interview with **high read traffic**. The DB becomes the bottleneck, latency creeps up, and the interviewer is waiting for you to say "cache."

## Why cache?

| Read from | Typical latency |
|---|---|
| Postgres (disk) | ~50 ms |
| Redis (memory) | ~1 ms |

Memory is much closer to the CPU than disk, so that's roughly a **50x** improvement.

- **Pros:** much lower latency, much less load on the DB.
- **Cons:** new problems around **invalidation** (stale data) and **failure handling**.

## Where to cache

| Layer | What it is | Use it for | Watch out for |
|---|---|---|---|
| **External cache** | Standalone service over the network (Redis, Memcached) | **The default.** Any high-traffic system. | Network hop, another thing to run |
| **CDN** | Edge servers around the world (Cloudflare, Fastly, Akamai) | **Static media at scale** (images, video) | Mostly public content |
| **Client-side** | Browser HTTP cache, localStorage, mobile on-device storage, client libraries | Avoiding network calls, offline use | Little backend control, hard to invalidate |
| **In-process** | Memory inside the app server process | Small, hot, rarely changing values | Not shared across servers |

> **Interview default: external cache with Redis.** Add CDN, client-side, or in-process caching only when the problem calls for it.

### External cache

```
Client ──> App servers ── 1. check ──> Cache (Redis)
                │
                └──────── 2. on miss ─> Database
```

- **Shared** by every app server, so it scales well.
- Supports **eviction** (e.g. LRU) and **expiration** (TTL) to keep memory under control.

### CDN

How it works:

1. User requests an image.
2. Request goes to the **nearest edge server**.
3. Cached there? Return it immediately.
4. Not cached? CDN fetches from the **origin**, stores it, returns it.
5. Later users in that region get it straight from the edge.

| | Latency (origin in Virginia, user in India) |
|---|---|
| No CDN | 250–300 ms per request |
| With CDN | 20–40 ms |

- Modern CDNs can also cache public API responses and HTML, and run edge logic.
- **In interviews, introduce a CDN for static media first.** Expand only if needed.

### Client-side

- **On the user's device:** browser HTTP cache, localStorage, app memory or storage.
  - e.g. Strava keeps run data on the device offline and syncs later.
- **In a client library:** e.g. Redis clients cache cluster metadata (which node owns which slots) so they route requests directly.
- **Downside:** limited backend control. Data can go stale and is hard to invalidate.

### In-process

Servers have plenty of RAM. Cache inside the app process and **skip the network entirely**, which is even faster than Redis.

Good for small, frequently read data:

- Config values, feature flags
- Small reference datasets
- Hot keys
- Rate limiting counters
- Precomputed values

**Limitation:** each server has its **own copy**. If one invalidates a value, the others don't know.

> Mention in-process caching only as an **optimization layer after** you've added an external cache.

## Cache architectures

How you read and write through the cache changes performance, consistency, and complexity.

| Pattern | Reads | Writes | Pros | Cons | When |
|---|---|---|---|---|---|
| **Cache-aside** | App checks cache; on miss, app reads DB and fills cache | App writes DB | Lean (only caches what's read). Simple. | Extra latency on a miss | **The default** |
| **Write-through** | From cache | App writes cache → cache **synchronously** writes DB | Reads always fresh | Slower writes; caches data that may never be read; dual-write problem | Fresh reads required, slower writes OK |
| **Write-behind** | From cache | App writes cache → cache **asynchronously** batches to DB | Very fast writes | **Data loss** if cache crashes before flushing | High write throughput, eventual consistency OK (analytics, metrics) |
| **Read-through** | Cache fetches from DB on miss (app never talks to DB) | — | Centralizes caching logic | Needs a special library/service | Mostly CDNs |

> **If you remember one pattern, make it cache-aside.**

### Cache-aside (lazy loading)

1. App checks the cache.
2. Hit → return it.
3. Miss → read the DB, **store in cache**, return it.

### Write-through

- App writes **only to the cache**. The cache writes the DB **before** acknowledging.
- **Redis doesn't support this natively.** You need app code or a caching library with a data-store plugin.
- **Dual-write problem:** if the cache update succeeds but the DB write fails (or vice versa), they disagree. You need retries/error handling, or accept that perfect consistency needs distributed transactions.
- Less common in interviews: needs special infrastructure and still has edge cases.

### Write-behind (write-back)

- App writes **only to the cache**. The cache flushes to the DB **in the background**, in batches.
- Use when occasional data loss is acceptable.

### Read-through

- The cache acts as a **smart proxy** in front of the DB.
- The read equivalent of write-through. Systems often combine the two.
- **CDNs are read-through caches.** For Redis app caching, cache-aside is far more common.

## Eviction policies

A cache has limited memory. When it's full, an eviction policy decides what to remove.

| Policy | Evicts | How | Good for |
|---|---|---|---|
| **LRU** (Least Recently Used) | Item not accessed for the longest time | Linked list / ring buffer, O(1) removal | **Default.** Recently used data is likely reused. |
| **LFU** (Least Frequently Used) | Item accessed the fewest times | Counter per key (often approximate) | Keys that stay popular (trending videos, top playlists) |
| **FIFO** (First In, First Out) | Oldest inserted item | Simple queue, ignores usage | Rarely used; may evict hot items |
| **TTL** (Time To Live) | Entries past their expiry time | Expiration per key | **Not a policy alone.** Combine with LRU/LFU. Required when data must refresh (API responses, sessions). |

## Common caching problems

Interviewers use these to check you understand the trade-offs, not just the benefits. If you bring up caching, be ready to handle them.

| Problem | What happens | Fixes |
|---|---|---|
| **Cache stampede** (thundering herd) | A popular key expires; many requests miss at once and all hit the DB | Request coalescing, cache warming |
| **Cache consistency** | Cache and DB return different values (stale cache) | Invalidate on write, short TTLs, accept eventual consistency |
| **Hot keys** | One key gets huge traffic and overloads one cache node/shard | Replicate the key, local in-process cache, rate limiting |

### Cache stampede (thundering herd)

```
Client ┐
Client ┤                       miss
Client ┼──> App server ──> Cache ✗
Client ┤          │
Client ┘          └──> Database   ← every request lands here, overwhelmed
```

e.g. homepage feed cached with a 60 s TTL. At exactly 12:01:00 it expires, and every request in that moment queries the DB. The spike can cause cascading failures.

- **Request coalescing (single flight):** only **one** request rebuilds the entry; the others wait for its result. **Most effective fix.**
- **Cache warming:** refresh popular keys **before** they expire. Only helps with TTL expiry, not invalidate-on-write.
- **Probabilistic early expiration:** refresh a little early, at random, so not every request expires at once.

### Cache consistency

Most systems **read from the cache** but **write to the DB first**, so there's a window where the cache is stale.

e.g. a user updates their profile picture. The DB has the new one, but others see the old one until the cache refreshes.

There's **no perfect fix**. Choose based on how fresh the data must be:

- **Invalidate on write:** delete the cache entry after updating the DB so the next read repopulates it.
- **Short TTLs:** let slightly stale data live briefly.
- **Accept eventual consistency:** fine for feeds, metrics, analytics.

### Hot keys

A high hit rate doesn't save you if **one key** gets millions of requests per second.

e.g. everyone on Twitter viewing Taylor Swift's profile → `user:taylorswift` overloads one Redis node, even though everything is "working."

- **Replicate hot keys** across nodes and load balance reads.
- **Local fallback cache:** keep very hot values in-process.
- **Rate limiting:** slow down abusive patterns on specific keys.

## Caching in interviews

### When to bring it up

**Don't jump straight to caching.** First name the problem, put rough numbers on it, then explain how a cache fixes it.

| Problem | Example |
|---|---|
| **Read-heavy workload** | 10M DAU × 20 requests = 200M reads/day. DB queries 20–50 ms; cache < 2 ms. |
| **Expensive queries** | Personalized feed joins posts, followers, likes: 200 ms. Cache it for 60 s, serve in 1 ms. |
| **High DB CPU** | DB at 80% CPU at peak, same queries repeating. Caching cuts load 70–80%. |
| **Latency requirements** | Need < 10 ms API responses; DB takes 30–50 ms. Must cache. |

### How to introduce it (5 steps)

1. **Identify the bottleneck.** Be specific.
   *"Profile queries hit the DB 500 times/sec at peak, 30 ms each. That's our bottleneck."*
2. **Decide what to cache.** Data that's **read often, changes rarely, expensive to fetch**. Define the **cache keys**.
   *"Cache user profiles (`user:123:profile`) and the trending feed (`trending:posts:global`), refreshed every minute."*
3. **Choose the architecture.** Default cache-aside. Mention CDN for static media, in-process for very hot keys.
   *"Cache-aside: check Redis; on a miss, query the DB, store in Redis, return."*
4. **Set eviction.** LRU is the safe default; add TTL to prevent stale data.
   *"LRU with a 10-minute TTL on profiles. On a profile update, invalidate immediately."*
5. **Address the downsides.** Pick **one or two** that fit the system:
   - **Invalidation:** *"On profile update, delete the cache entry."*
   - **Cache failure:** *"If Redis is down, fall back to the DB with circuit breakers so we don't crush it. Maybe a small in-process cache as a last resort."*
   - **Thundering herd:** *"For very popular keys, use request coalescing or probabilistic early expiration."*

> **Staff level:** skip what the interviewer already assumes. Focus on the important, non-obvious scenarios.

## Cheat sheet

| Remember | |
|---|---|
| Why | Memory ~1 ms vs. DB ~50 ms. Faster reads, less DB load. |
| Cost | Stale data, invalidation, failure handling |
| Default | Redis external cache + **cache-aside** |
| CDN | Static media at scale. Read-through. |
| In-process | Small hot values, after Redis. Not shared across servers. |
| Write-through | Sync write to cache + DB. Fresh reads, slower writes, dual-write risk. |
| Write-behind | Async flush to DB. Fast writes, possible data loss. |
| Eviction | **LRU** default. LFU for steady popularity. TTL for freshness. |
| Stampede | Request coalescing (best), cache warming |
| Consistency | Invalidate on write, short TTL, or accept eventual |
| Hot keys | Replicate, local cache, rate limit |
| When to cache | After naming a bottleneck with numbers |
| #1 rule | **Don't cache everything.** Sometimes a well-indexed DB is enough. |
