# Scaling Writes

Notes from Hello Interview — Part 2: The Patterns — Scaling Writes.

> **Why it matters:** Going from hundreds to millions of writes/sec, a single DB or server hits hard limits on **disk I/O, CPU, and network**. Read scaling has easy answers (replicas, caches). Writes are harder — bursty, high-throughput, high-contention writes are a favorite interviewer probe: *"OK, but how does it scale?"*

## The four strategies

| # | Strategy | Core idea |
|---|---|---|
| 1 | **Vertical scaling + DB choice** | Max out the box; pick a write-optimized store |
| 2 | **Sharding + partitioning** | Spread writes across servers (rows) or split data by access pattern (columns) |
| 3 | **Queues + load shedding** | Buffer short bursts; drop low-value writes when overloaded |
| 4 | **Batching + hierarchical aggregation** | Change the *shape* of writes so there are fewer of them |

> **The one principle:** write scaling = **reducing throughput per component**. Spread it (shards), smooth it (queues), shrink it (batching), or drop it (load shedding).

Problems using this pattern: YouTube Top K, Strava, Rate Limiter, Job Scheduler, Ad Click Aggregator, FB Post Search, Metrics Monitoring, Notification System, Flash Sale.

## 1. Vertical scaling and write optimization

Stay on **one server, one DB** as long as possible. Show you're not adding complexity prematurely.

### Vertical scaling

- Writes bottleneck on **disk I/O, CPU, or network**. Confirm you're actually hitting a wall first.
- Do quick back-of-the-envelope math: (a) what's the real write throughput? (b) does it fit the hardware?
- Modern hardware goes further than people think: **200 CPU cores** and **10 Gbps NICs** aren't unusual. See: [Numbers Crash Course](../fundamentals/11_numbers_crash_course.md).

> Make the case — interviewers (especially for staff+) appreciate it. But many have a rubric built around horizontal scaling and will **move the goalposts**. Don't argue if they aren't receptive.

### Database choices

Write-heavy systems can trade away read-only features for write speed.

| | Relational (B-tree) | Cassandra (append-only / LSM) |
|---|---|---|
| How it writes | Update in place → random disk seeks | Append sequentially to a commit log |
| Rough throughput (modest HW) | ~1,000 writes/s | **10,000+ writes/s** |
| Reads | Fast with good indexes | Slower — check multiple files and merge |

> ⚠️ **Write vs. read tension:** optimizing for writes usually hurts reads, and vice versa. Identify which one is your bottleneck. Different parts of the system can use different stores.

| Store type | Example | Why it's good for writes |
|---|---|---|
| **Wide-column / append-only** | Cassandra | Sequential commit-log writes |
| **Time-series** | InfluxDB, TimescaleDB | High-volume timestamped writes; delta encoding saves storage |
| **Log-structured** | LevelDB | Append instead of update in place |
| **Column store** | ClickHouse | Efficient batched writes for analytics |

### Tuning any database for writes

- **Disable expensive features** — foreign keys, complex triggers, full-text indexing (at least during heavy write periods).
- **Tune the write-ahead log** — e.g. Postgres can group multiple transactions per disk flush.
- **Fewer indexes** — every index is another write. You'll pay on reads.

> In interviews, don't say *"use a faster database."* Say **why**: Cassandra's append-only writes beat MySQL's B-tree updates; a time-series DB fits metrics.

## 2. Sharding and partitioning

One server = 1,000 writes/s → 10 servers *should* = 10,000 writes/s. The app treats the shards as **one logical database**.

### Horizontal sharding (split rows)

**Example — Redis Cluster:**

```
                    hash(key) via CRC
Redis Client ──> key "X" ───────────> slot 2
     │                                   │
     │  periodic sync of slot map        ▼
     │                          ┌──────┬────────┐
     └─────────────────────────>│ slot │ server │
                                ├──────┼────────┤
                                │  0   │   B    │
                                │  1   │   C    │
                                │  2   │   F    │ ──> write goes to Server F
                                │  3   │   A    │
                                └──────┴────────┘
```

1. Hash the key → **slot number**.
2. Slots are assigned to nodes; clients keep a synced copy of the slot map.
3. Client sends the write straight to the owning server.

Alternative: **consistent hashing**. See: [Sharding](../fundamentals/08_sharding.md), [Consistent Hashing](../fundamentals/09_consistent_hashing.md).

> Interviewers expect you to say "sharding" — what they want is **how**. Be ready to explain consistent hashing, virtual nodes, and slot assignment if they probe.

### Choosing a partition key

**Goal: minimize variance in writes per shard. Flat is good.**

```
Bad key: country                      Good key: hash(userId)

writes                                writes
  █                                    ▆  ▆  ▆  ▆   ← flat, even
  █                                    █  █  █  █
  █  ▂                                 █  █  █  █
China NZ ...                          1xx 3xx 5xx ...
(overloaded) (idle)
```

- Usually: **hash a primary ID** (`userId`, `postId`). There are only a few obvious candidates.
- **Think about reads too.** If even writes mean every read hits *every* shard (scatter-gather), you've made reads slow.
- Ask: **"How many shards does this request hit?"** and **"How often does it happen?"**
- For the "fastest" (hottest) data, expect to discuss physical layout: spread load evenly **and** keep commonly-accessed-together data together.

### Vertical partitioning (split columns)

Split data by **access pattern**, not by row.

**Before** — one table hammered from every direction:

```sql
TABLE posts (
    id BIGINT PRIMARY KEY,
    user_id BIGINT,
    content TEXT,
    media_urls TEXT[],
    created_at TIMESTAMP,
    like_count INTEGER,
    comment_count INTEGER,
    share_count INTEGER,
    view_count INTEGER,
    last_updated TIMESTAMP
);
```

**After** — three tables, each can live on a DB tuned for its workload:

| Table | Columns | Access pattern | Store |
|---|---|---|---|
| `post_content` | id, user_id, content, media_urls, created_at | Write-once, read-many | Relational, B-tree indexes |
| `post_metrics` | post_id, like/comment/share/view counts, last_updated | High-frequency updates | In-memory / specialized counters |
| `post_analytics` | post_id, event_type, timestamp, user_id, metadata | Append-only time-series | Time-series or columnar store |

> Data modeling is as much about how you **logically** group data as where it **physically** lives.

## 3. Handling bursts: queues and load shedding

Sharding gets you ~80% there, but real traffic is **bursty** (*"Black Friday 4x's order volume"*, *"New Year's triples drivers"*).

- Handling 4x peak means running at **25% capacity** normally — most systems aren't built that way.
- **Autoscaling isn't a cure-all:** it's slow, and scaling a DB often means downtime or reduced throughput — exactly when you can't afford it.

So: **(a) buffer** the writes, or **(b) drop** some in a way the business accepts.

### Write queues

```
App Server ──> Write Queue (Kafka / SQS) ──> Worker ──> Database
     ▲                                                     │
     └──────────── client checks completion ───────────────┘
```

| Pros | Cons |
|---|---|
| **Burst absorption** — DB processes at a steady rate | Async: app only knows the write is *queued*, not committed |
| Decouples acceptance from processing | Clients may need a way to check status |
| | If inflow > drain rate → **unbounded queue growth**, ever-longer delays |

> ⚠️ Queues are for **short-lived bursts**, not for patching a DB that can't handle the **steady-state** load. Candidates often use them to mask the real problem.

- Settle **tolerance for delayed writes / stale reads** during requirements. If it's OK, a queue is a great fit. Don't break a key requirement to add one.

### Load shedding

When overloaded, decide **which writes matter** and drop the rest. Better than everything failing.

**Example — location updates (Uber, Strava):** clients resend every few seconds. A dropped update is soon replaced by a fresher one. A queue would just blow up.

```
User ──report location──> Load shed?
                            ├── > 15s since last update ──> Location DB
                            └── < 15s since last update ──> ✗ drop
```

| System | Shed this | Keep this |
|---|---|---|
| Uber / Strava | Location updates seconds after the last one | Updates after a gap |
| Analytics | Impressions | Clicks |

> Release valves keep **too much load** (bad) from becoming **system failure** (disaster).

## 4. Batching and hierarchical aggregation

Instead of accepting writes as given, **change their shape**. Each write has overhead (network round trip, transaction setup, index updates), and DBs handle batches more efficiently.

### Batching — three layers

| Layer | How | Watch out for |
|---|---|---|
| **Application** | Client/service groups writes before sending | Safe if the app **isn't the source of truth** (e.g. consuming Kafka — on crash, re-read the topic). If it *is*, a crash loses confirmed-but-unflushed writes. |
| **Intermediate processor** | A separate service collects and combines writes | Adds latency + a moving piece |
| **Database** | Configure flush frequency (e.g. Redis flushes to disk every ~100ms by default) | The "big hammer" — save for extreme cases |

**Example — Like Batcher:**

```
Kafka "Like" events            Like Batcher          Kafka "Like Count"     Likes DB
  UserA liked Post4    ──>   tally per window  ──>   Post4 +2 likes   ──>
  UserB liked Post5                                  Post5 +1 like
  UserC liked Post4
```

- 100 likes on one post in a 1-minute window → **100 writes become 1**.

> ⚠️ **Staff-level check — is batching actually helping?** If most posts get 1 like/hour, a 1-minute window saves **nothing**. Check the distribution.

### Hierarchical aggregation

For high-volume analytics / streams you often need **aggregated views**, not every event — and views can be built **incrementally in stages**, shrinking volume at each step.

**Example — live comments + likes on a stream with millions of viewers.** Every viewer writes; every viewer must see everyone's activity. Naive = **all-to-all** (N writers × N readers).

```
Viewers (write)                                                    Viewers (read)
 A, B, C, D ...                                                    A, B, C, D ...
     │                                                                  ▲
     │ routed by comment ID                                             │ consistent hash
     ▼                                                                  │ by user
┌──────────────┐                                              ┌──────────────────┐
│ Write Proc 1 │──┐                                       ┌──>│ Broadcast Node 1 │
│ Write Proc 2 │──┼──> Root Processor ──"last 1 sec"──────┤   └──────────────────┘
│ Write Proc 3 │──┘    (merges batches)   of updates      └──>│ Broadcast Node 2 │
└──────────────┘                                              └──────────────────┘
   aggregate over a window                                       fan out to their viewers
   ─── fan-IN reduction ───                                       ─── fan-OUT reduction ───
```

1. **Broadcast nodes (fan-out):** viewers assigned to nodes by consistent hashing. Root writes to **M nodes** instead of **N viewers**.
2. **Write processors (fan-in):** route each event by comment ID (likes by the liked comment's ID). Each aggregates its comments over a window and sends a batch upstream.
3. **Root processor** just merges batches.

- Trade-off: **extra latency** from added hops, in exchange for each component handling far fewer writes.

## When to use in interviews

Don't wait to be asked. **Proactively spot bottlenecks, validate with math, defer to deep dives.**

> *"With millions of users posting, we'll hit write bottlenecks. Let me check the throughput… OK, that's significant — I'll come back to it in the deep dives."*
>
> *"I'll partition posts by user ID to spread load evenly. A single user posting a lot we can handle with a queue and rate limits."*

### Common scenarios

| System | Write-scaling approach |
|---|---|
| **Instagram / social media** | Shard posts by user ID; vertical partitioning (profiles, posts, analytics); tiered storage for older posts |
| **News feeds** | Balance write fan-out for celebrity posts (millions of followers) vs. read volume |
| **Search** | Write-heavy preprocessing to make reads fast; partitioning + batching |
| **Live comments** | Hierarchical aggregation to avoid all-to-all |

### When NOT to use

- **No real scale need.** Do the back-of-the-envelope math before reaching for these.
- Every strategy has a cost — name it before proposing it:

| Strategy | Cost |
|---|---|
| Queues | Eventual consistency, delay |
| Partitioning | Read path may suffer (scatter-gather) |
| Batching | Latency, more moving pieces |

> The worst outcome: **creating a problem where none existed.**

## Common deep dives

### 1. "How do you reshard when you need more shards?"

Started with 8 shards, need 16. Moving data without downtime?

| Approach | How | Problem |
|---|---|---|
| **Naive** | Take system offline, rehash, move everything | Hours of downtime for big datasets |
| **Gradual migration (dual-write)** | Write to **both** old and new shard; read **preferring the new** shard; backfill gradually | More complex, but stays available and loses nothing |

```
Write ──┬──> Old shard   (still source until migration done)
        └──> New shard
Read  ──> New shard first, fall back to old
```

### 2. "A hot key is too popular for even one shard"

Viral tweet at **100,000 likes/s**. Even a dedicated shard can't keep up.

**Option A — split all keys k ways (static):**

```
post1Likes ──split──> post1Likes-0, post1Likes-1, ..., post1Likes-(k-1)
```

- Each sub-key gets 1/k of the writes.
- Downsides: dataset **k× bigger**; reads **k× more** (sum all sub-keys).
- Fine if a small k fixes the problem. Simplest option.

**Option B — split hot keys dynamically:**

- Only split keys that are actually hot. E.g. 100 sub-keys × 1,000 likes/s each; reads sum them.
- **Readers and writers must agree on which keys are split:**

| Coordination | How | Trade-off |
|---|---|---|
| **Readers always check all sub-keys** | Writers track local stats and conditionally write to sub-keys | Same read amplification as Option A, but simple. **What most production systems do.** |
| **Writers announce the split** | All readers must receive the announcement before the split happens | More efficient reads; much more complex |

> ⚠️ Key splitting works for **aggregatable** data (likes, views, counts, balances), **not atomic** data (user profiles). Luckily atomic data rarely sees this write pressure.

> Don't over-engineer in the interview — the simple approach is usually the right answer.

## Conclusion

- **Sharding/partitioning** — start here. Big bang for the buck; most interviews expect it.
- **Batching + hierarchical aggregation** — for high-volume analytics/numeric data; often **5–10x** wins.
- **Queues + load shedding** — when requirements allow async processing or dropped writes. Watch for this during requirements.
- **Vertical + DB choice** — make the case first, but don't fight the interviewer.
- Always validate with **back-of-the-envelope math** before adding complexity.

## Cheat sheet

```
Principle      → reduce throughput per component: spread, smooth, shrink, or drop
Step 1: Box    → confirm the bottleneck (disk/CPU/net) with math; 200 cores + 10Gbps exist
DB choice      → Cassandra/LSM append-only (~10k+ w/s) vs B-tree in place (~1k w/s)
                 time-series (Influx/Timescale), columnar (ClickHouse); reads get worse
DB tuning      → drop FKs/triggers/FTS, batch WAL flushes, fewer indexes
Sharding       → hash(primary ID) → slot/consistent hash; flat distribution = good key
                 bad key = country (China hot, NZ idle); ask "how many shards per request?"
Vertical split → separate content / counters / analytics by access pattern + store
Bursts         → autoscaling is slow (esp. DBs); queue = short bursts only, not steady load
Load shedding  → drop low-value writes (stale location pings, impressions over clicks)
Batching       → app (if not source of truth) / intermediate batcher / DB flush (big hammer)
                 check it helps: 1 like/hour + 1-min window = no gain
Hierarchical   → write processors aggregate (fan-in) → root merges → broadcast nodes (fan-out)
Resharding     → dual-write old + new, read new first, migrate gradually
Hot key        → split k ways (k× storage + reads) or split dynamically;
                 readers check all sub-keys (simple, common) vs writers announce splits
                 only for aggregatable data (counts), not atomic data (profiles)
Don't use      → no real scale need; every strategy costs latency/consistency/read speed
```
