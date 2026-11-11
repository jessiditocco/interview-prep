# Redis

Notes from Hello Interview — Key Technologies — Redis.

> **Why it matters:** Redis is one of the most versatile tools in system design: cache, lock, leaderboard, rate limiter, geo index, queue, and pub/sub, all in one. Learn a few tools deeply instead of dozens shallowly. Redis is also **simple**: its features look like the data structures you already know from coding, so scaling decisions are easy to reason about.

## Basics

- A **"data structure store"** written in C.
- Everything lives **in memory** → very fast.
- Commands run **one at a time on a single thread** → no locks needed, easy to reason about. (Newer versions offload I/O to other threads, but the mental model is still "one command at a time, in order.")
- It's a **key-value store**: keys are strings, values are data structures.
  - e.g. key `leaderboard:game:123` → sorted set of players and scores.

```
 Key 1 ──▶ "B"
 Key 2 ──▶ "A"
 Key 3 ──▶ { foo: bar, x: y }
```

> **Your key design *is* your data design.** Keys may live on different nodes, so how you name and group keys is how you organize data and scale the cluster.

### Data structures

| Structure | Think of it as | Typical use |
|---|---|---|
| **Strings** | A single value | Cache entries, counters |
| **Hashes** | Dict / object | A product's fields (`name`, `price`) |
| **Lists** | Linked list | Simple queues |
| **Sets** | Python `set` | Unique members, membership checks |
| **Sorted Sets** | Priority queue (member + score) | Leaderboards, sliding-window rate limits |
| **Streams** | Append-only log | Work queues, event sourcing |
| **Geospatial indexes** | Lat/long index | Proximity search |

Redis 8 also ships Bloom filters, JSON, and time series in core (older versions needed Redis Stack modules).

### Durability: the big trade-off

Redis is **not durable by default**. That's the main reason *not* to use it.

| Mode | How it works | What a crash loses |
|---|---|---|
| **RDB** (Redis Database) | Periodic point-in-time snapshots of the whole dataset to a `.rdb` file | Everything since the last snapshot |
| **AOF** (Append-Only File), default fsync | Logs every write, fsyncs once per second | Up to ~1s of *acknowledged* writes |
| **AOF** (Append-Only File), fsync every write | Logs + fsyncs every write | Nothing, but slow, so rarely used |

- No "commit is on disk" guarantee like a relational DB.
- Need real durability? **AWS MemoryDB** trades a bit of speed for disk-based durability.

## Commands

Redis speaks a simple protocol (**RESP**). Commands go over the wire close to how you'd type them:

```
SET foo 1
GET foo       # 1
INCR foo      # 2
XADD mystream * name Sara surname OConnor   # add an item to a stream
```

Commands are grouped by data structure and read like their coding equivalents. Sets, for example:

| Command | Does | Python analog |
|---|---|---|
| `SADD` | Add element | `s.add(x)` |
| `SCARD` | Count elements | `len(s)` |
| `SMEMBERS` | List elements | `list(s)` |
| `SISMEMBER` | Check existence | `x in s` |

## Infrastructure configurations

```
 Single-node         Replicated              Cluster
 ┌──────┐           ┌──────┐            ┌──────────┐ ┌──────────┐ ┌──────────┐
 │ Main │           │ Main │            │  Main    │ │  Main    │ │  Main    │
 └──────┘           └──┬───┘            │ (0-100)  │ │(101-200) │ │(201-300) │
                       ▼                └────┬─────┘ └────┬─────┘ └────┬─────┘
                    ┌───────────┐            ▼            ▼            ▼
                    │ Secondary │       Secondary    Secondary    Secondary
                    └───────────┘
                                         Client caches the slot → node map
```

### Cluster mode (sharding)

- Every key hashes to one of **16,384 hash slots**. Each slot belongs to one node.
- **Clients cache the slot → node map** (like a phone book) and go straight to the right node.
- Nodes share cluster state via **gossip**, so every node knows the full map.
- Ask the wrong node → it replies **`MOVED`** (it does *not* forward). Client refreshes its map (e.g. `CLUSTER SHARDS`).
- Add a node → slots (and their keys) **migrate** to it.

### Clusters do less than you'd expect

- **No query router.** Nothing splits a request across nodes and merges results.
- **All keys in one command must live on one node.** Otherwise you get an *error*, not a slow query.
- **Hash tags** force keys together: only the part inside `{braces}` is hashed.
  - `{user:123}:posts` and `{user:123}:likes` → same slot → can share a `MULTI` transaction.

### Replicas

- **Replication is asynchronous.** The primary acks your write *before* the replica has it.
  - Primary dies → replica promoted → the last moments of acked writes can **vanish**.
  - This is the deepest reason Redis isn't a system of record (and why locks get tricky, below).
- **Replicas help reads**, at the cost of replication lag:
  - Cluster mode: client must send `READONLY` (usually a library flag) to read from replicas.
  - Non-cluster: just point read traffic at the replica.

## Performance

- **~100k writes/sec** on a single node.
- Commands execute in **microseconds**; over the network, **sub-millisecond** reads.
- This speed makes some anti-patterns survivable. **N+1 queries** would sink SQL, but in Redis each command costs microseconds, and you can **pipeline** or use **`MGET`** to pay one round trip. Still better to avoid it.
- All of this comes from being **in memory**.

## Capabilities (use cases)

### 1. Cache

The most common use. Cache keys = Redis keys, cached values = Redis values. Scale by adding nodes.

```
 Service ──1. check──▶ Redis
    │
    └──2. on miss──▶ Database
```

- e.g. key `product:123` → JSON blob, or a Hash with `name`, `price`, `inventoryCount`.
- **TTL** handles **staleness**: Redis guarantees you never read a key after its TTL expires.
- **Eviction** handles **memory pressure**. By default Redis **rejects writes** when memory is full. For a cache, set an eviction policy like **`allkeys-lru`**.
  - LRU is approximated by sampling keys. Good enough for a cache.
- Doesn't solve the **hot key** problem (see below). Neither does Memcached or DynamoDB.

### 2. Distributed lock

Use when updates need consistency (e.g. **Ticketmaster** seat holds) or only one actor should act at a time (e.g. **Uber** driver matching). Works because Redis is one shared server and every command is atomic.

**Acquire:**

```
SET lock:concert:343 my-token NX EX 30
```

| Part | Meaning |
|---|---|
| `NX` | Only set if the key doesn't exist. Success = you own the lock. Fail = wait and retry. |
| `EX 30` | Auto-expire after 30s so a crashed process can't hold it forever. |
| `my-token` | Random value unique to you. Needed for safe release. |

**Release** (don't just `DEL`; your lock may have expired and someone else now owns it). Check the token and delete in one **Lua script**, which runs atomically as a single command:

```lua
if redis.call("GET", KEYS[1]) == ARGV[1] then
    return redis.call("DEL", KEYS[1])
end
```

**Pessimistic vs optimistic:**

| Style | In Redis | Idea |
|---|---|---|
| Pessimistic | `SET ... NX` lock | Grab the lock *before* doing work |
| Optimistic | `WATCH` + `MULTI`/`EXEC` | Do the work; transaction **aborts** if the watched key changed |

**Where Redis locks break:**

- **Async replication:** primary grants lock → dies → promoted replica never saw it → grants the same lock to someone else.
- **Redlock** acquires the lock on a majority of independent nodes to survive that. It's **controversial**: a paused/slow client can still act after its lock expired (see Martin Kleppmann's critique).
- The fix is a **fencing token**: each grant gets an increasing number, and storage rejects writes with an old one. **Redis doesn't provide this.**

> **Treat a Redis lock as an efficiency tool that occasionally fails, not a correctness guarantee.** If a stale holder would corrupt data, enforce the rule where the data lives (`SELECT ... FOR UPDATE`, or `UPDATE ... WHERE version = X`) or use ZooKeeper / etcd.

### 3. Leaderboards (sorted sets)

Sorted sets keep data ordered with **O(log n)** queries, plus high write throughput. Where SQL starts to struggle, this shines.

Example: top-liked posts for the keyword "tiger":

```
ZADD tiger_posts 500 "SomeId1"      # Tiger Woods post, 500 likes
ZADD tiger_posts 1 "SomeId2"        # zoo tiger post, 1 like
ZREMRANGEBYRANK tiger_posts 0 -6    # keep only the top 5
```

- `ZADD` on an existing member **updates** its score, so re-adding with a new like count just moves its rank.
- `ZREMRANGEBYRANK 0 -6`: ranks go low → high; negative indexes count from the top. Removing 0 through 6th-from-top leaves exactly the top 5.

### 4. Rate limiting

**Fixed window** (max N requests per window W):

1. `INCR` the counter key for the current window.
2. If count > N → reject (**429** + `Retry-After`).
3. Set `EXPIRE` **only when `INCR` returns 1** (first request of the window).

Gotchas:
- `EXPIRE` on every request keeps pushing the reset forward → steady traffic never gets a fresh window.
- Run `INCR` + `EXPIRE` as **one Lua script**. A crash between them leaves a counter that never resets.

**Sliding window** (sorted set per user, score = timestamp), as one Lua script:

1. `ZREMRANGEBYSCORE` → drop entries older than the window.
2. `ZCARD` → count what's left.
3. If count < N → `ZADD` the new request.

### 5. Proximity search (geo)

```
GEOADD key longitude latitude member
GEOSEARCH key FROMLONLAT longitude latitude BYRADIUS radius unit
```

- Under the hood: **geohashes** (lat/long encoded into one sortable value) stored in a **sorted set**.
- Search is **O(N + log M)**:
  - **log** term → seeking into the sorted set.
  - Geohash boxes are square and grid-aligned (imprecise), so pass 1 grabs the **N** candidates in the boxes, and pass 2 filters to the **M** items actually inside the radius.

### 6. Event sourcing / work queues (streams)

Streams are **append-only logs**, like Kafka topics.

```
 Stream: [Item 1][Item 2][Item 3] ──▶ Consumer Group ──┬─▶ Worker 1
                                                      ├─▶ Worker 2
                                                      └─▶ Worker 3
```

| Command | Role |
|---|---|
| `XADD` | Producer appends an item |
| `XREADGROUP` | Worker reads an item via its consumer group |
| `XACK` | Worker acknowledges it's done |
| `XCLAIM` / `XAUTOCLAIM` | Another worker takes over a stuck item |

**Work queue flow:**
- Happy path: read → process → ack.
- The group tracks **pending** items per worker, each with an **idle time**.
- Worker dies → idle time climbs → another worker claims it and retries.
- Redis can't tell slow from dead → an item may be **processed twice** → **make processing idempotent**.
- Durability caveat: stream entries are only as durable as your persistence settings.

**Redis Streams vs Kafka:**

| Pick Redis Streams when... | Pick Kafka when... |
|---|---|
| Redis is already in your design | You need long retention |
| Modest queue: background jobs, notification fan-out, work distribution | Replay for many independent consumers |
| | Durable, ordered, high-throughput where losing a message is unacceptable |

### 7. Pub/Sub

For delivering to **whoever is listening right now** (chat, live notifications). Streams are for consumers that need to **catch up**.

```
PUBLISH channel message    # send to all current subscribers
SUBSCRIBE channel          # listen on a channel
```

- **A channel is just a name.** Nothing to create; it exists while someone subscribes. Last subscriber leaves → it's gone.
- **At-most-once delivery.** Not persisted. Offline subscriber = missed message.
- **One connection per node, not per channel.** Millions of channels ≠ millions of connections.
- **Sharded Pub/Sub (Redis 7+)**: `SPUBLISH` / `SSUBSCRIBE` hash the channel to a slot like a key, so capacity **scales with the cluster**. (Old cluster Pub/Sub broadcast to every node and didn't scale. People still cite this outdated limit.)

```
 Publisher 1 ─┐                       ┌─▶ Subscriber 1
              ├─▶ Node owning channel ┼─▶ Subscriber 2
 Publisher 2 ─┘                       └─▶ Subscriber 3
         (each subscriber holds one connection per node)
```

Need offline delivery or durable fan-out? Use **Streams**, or pair Pub/Sub with a queue (SNS→SQS, Kafka) or an **outbox** (write messages to a DB).

#### Don't roll your own Pub/Sub

Common bad proposal: "store a key per topic → set of subscriber server addresses; publishers look it up and send directly."

| | Native Pub/Sub | Homegrown |
|---|---|---|
| Network hops | **2**: client → Redis → subscribers | **3**: lookup → response → send to each server |
| Connections | Already open and held | Often need **new TCP connections** per send (expensive) |
| Memory / cleanup | Only tracks channels with live subscribers; auto-removed | Must detect dead servers → heartbeats or TTLs → extra complexity and chatter |

> If it looks like Pub/Sub, use Pub/Sub.

## Shortcomings and remediations

### Hot keys

Load isn't spread evenly. Example: 100-node cache, one product suddenly gets as much traffic as all other products combined → its node melts.

```
 Client ═══════════════▶ Main (0-100)      ← overloaded
        ─────▶ Main (101-200)
        ─────▶ Main (201-300)
```

| Fix | How | Trade-off |
|---|---|---|
| **Client-side cache** | App servers keep a small in-memory cache of the hottest items | Second cache to keep coherent; stale up to its TTL. Use short TTLs on few keys. |
| **Key copies** | Store `product:123:1` … `product:123:10` on different slots; readers pick a random suffix | Readers must know which keys are hot; every write fans out to all copies |
| **Read replicas** | More replicas = more read capacity | Clients must be configured for replica reads; **does nothing for write-hot keys** |

> In an interview: spotting a hot key is **+**, proactively designing a fix is **++**. (See [Scaling Reads](../patterns/2_scaling_reads.md).)

## When NOT to use Redis

| Don't use it for... | Because... |
|---|---|
| **System of record** | Async replication + persistence gaps → acknowledged writes can vanish |
| **Working set that doesn't fit in RAM** | Memory is the most expensive place to store data |
| **Flexible queries** | No joins, no cross-key queries; in a cluster, multi-key ops only within one slot |
| **Durable, replayable, long-retention streams for many consumers** | That's Kafka's job |

## Summary

Redis is powerful, versatile, and simple. Because it's built on plain data structures, you can reason through scaling trade-offs and go deep with your interviewer without knowing Redis internals.

## Cheat sheet

```
What it is      → in-memory key-value "data structure store", single-threaded, atomic commands
Speed           → ~100k writes/s/node; µs execution; sub-ms network reads; pipeline / MGET
Durability      → RDB snapshots or AOF (fsync 1s) → can lose writes; MemoryDB if durable needed
Replication     → async → failover can drop acked writes → not a system of record
Cluster         → 16,384 hash slots; client caches slot map; wrong node → MOVED
Multi-key ops   → same slot only; use hash tags {user:123}:posts
Cache           → TTL for staleness; allkeys-lru eviction for memory (default rejects writes)
Lock            → SET key token NX EX 30; release via Lua check-token-then-DEL
Lock caveat     → efficiency, not correctness; no fencing tokens; Redlock controversial
                  → enforce in DB (FOR UPDATE / version check) or ZooKeeper/etcd
Leaderboard     → sorted set: ZADD (upsert score), ZREMRANGEBYRANK 0 -6 keeps top 5
Rate limit      → fixed: INCR + EXPIRE only when count==1 (Lua)
                  sliding: ZREMRANGEBYSCORE → ZCARD → ZADD (Lua)
Geo             → GEOADD / GEOSEARCH; geohash in sorted set; O(N + log M)
Streams         → XADD / XREADGROUP / XACK / XCLAIM; at-least-once → idempotent workers
Pub/Sub         → at-most-once, not persisted; 1 conn per node; SPUBLISH/SSUBSCRIBE in cluster
Hot keys        → client-side cache · key copies · read replicas (reads only)
Avoid when      → source of truth · data > RAM · complex queries · Kafka-scale durable logs
```
