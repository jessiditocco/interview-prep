# Sharding

Notes from Hello Interview — System Design: Sharding.

> **Why it matters:** When one database can't keep up (storage, writes, or reads), the only real option is to **split data across multiple machines**. Comes up almost any time you discuss scaling, but **only after you prove a single DB won't work.**

## Why shard?

- First fix: **scale vertically** (bigger instance: more CPU, memory, storage).
- Eventually you hit the ceiling of one machine: slow queries, write bottleneck, storage limit.
  - Even Amazon Aurora maxes out around **256 TiB**.
- Then you **shard**: split data across many independent databases.

## Partitioning vs sharding

People use the terms loosely. Just be clear whether data lives on **one machine or many**.

| | Partitioning | Sharding |
|---|---|---|
| Where | **One** database instance | **Many** machines |
| Adds machines? | No | Yes |
| Goal | Let the DB manage a huge table more efficiently | Scale storage and throughput |

### Partitioning (single machine)

Example: `orders` table, 500M rows, 2 TB.

- Without partitioning: "last month's orders" scans the whole table, indexes are huge, maintenance (vacuum, analyze, reindex) can lock everything.
- With partitioning: the query scans **only the relevant partition**.

| Type | Splits | Example | Result |
|---|---|---|---|
| **Horizontal** | Rows | One partition per year of orders | Same columns, fewer rows |
| **Vertical** | Columns | Hot columns in one, large/rarely used in another | Same rows, fewer columns |

### Sharding (many machines)

**Sharding = horizontal partitioning across multiple machines.** Each shard holds a subset; together they make up the full dataset.

```
            Original DB (at capacity)
                      │
         ┌────────────┼────────────┐
         ▼            ▼            ▼
     Shard 1      Shard 2      Shard 3
    id: 0–10M   id: 10M–20M  id: 20M–30M
```

- Each shard is a standalone DB with its **own CPU, memory, storage, connection pool**.
- Storage **and** read/write throughput scale as you add shards.
- **New problems:** choosing a shard key, routing queries, hot spots, rebalancing.

## How to shard: two decisions

1. **What to shard by** → the **shard key** (how data is grouped).
2. **How to distribute it** → the **sharding strategy** (how groups map to machines).

## Choosing a shard key

In interviews: *"I'm going to shard by [field]"* — and know **why**.

| Property | Meaning | Example |
|---|---|---|
| **High cardinality** | Many unique values | Boolean = max 2 shards ❌; `user_id` with millions of users ✅ |
| **Even distribution** | Values spread evenly | `country` with 90% US users ❌ |
| **Aligns with queries** | Common queries hit **one** shard | Shard by `user_id` → "get user profile/orders" hits one shard ✅ |

A bad key causes **uneven data**, **hot spots**, and **queries that hit every shard**.

| Key | Verdict | Why |
|---|---|---|
| `user_id` (user-centric app) | 🟢 Good | High cardinality, even, most queries scoped to one user |
| `order_id` (orders table) | 🟢 Good | High cardinality, queries scoped to one order, even over time |
| `is_premium` | 🔴 Bad | Only 2 values → 2 shards; the free-user shard is overloaded |
| `created_at` (growing table) | 🔴 Bad | All new writes hit the newest shard (write hot spot) |

## Sharding strategies

| Strategy | How | Pros | Cons | Best for |
|---|---|---|---|---|
| **Range** | Continuous value ranges per shard | Simple, efficient **range scans** | Uneven load (e.g. recent data is hot) | Multi-tenant systems |
| **Hash** (default) | `hash(key) % N` | **Even distribution** | Changing N moves almost everything (use **consistent hashing**) | Most systems |
| **Directory** | Lookup table maps key → shard | Max **flexibility**, move hot keys easily | Extra lookup on every request, **single point of failure** | Special dynamic cases |

### Range-based

```
Shard 1 → User IDs 1–1M
Shard 2 → User IDs 1M–2M
Shard 3 → User IDs 2M–3M
```

- "All orders for user IDs 500K–600K" → hits one shard.
- **Problem:** real traffic rarely spreads evenly across ranges. Shard by `created_at` and almost all reads and writes hit the newest shard.
- **Works well for multi-tenant SaaS:** each company gets its own ID range, so Company A's traffic stays on A's shard and B's on B's.

### Hash-based (default)

```python
shard = hash(user_id) % 4

# User 42  -> hash(42)  % 4 = Shard 2
# User 99  -> hash(99)  % 4 = Shard 3
# User 123 -> hash(123) % 4 = Shard 1
```

- Hash scrambles input → new users spread evenly.
- **Problem:** going from 4 → 5 shards changes `% 4` to `% 5`, so almost every record moves.
- **Fix: consistent hashing** — adding/removing a shard only moves a fraction of the data.

> **Interview default:** hash-based sharding with consistent hashing. Interviewers assume this unless you say otherwise.

### Directory-based

```
user_to_shard
---------------
User 15   → Shard 1
User 87   → Shard 4
User 204  → Shard 2
```

- Move a heavy user to a dedicated shard, or rebalance by updating the table.
- Every request needs a lookup first → **added latency**.
- Directory down = **whole system down**, even if every shard is healthy.

> **Rarely the answer in interviews.** It adds a single point of failure and latency, which invites follow-up questions that can derail you.

## Challenges

### 1. Hot spots and load imbalance

One shard gets far more traffic than others and becomes the bottleneck.

**Celebrity problem:** shard by `user_id`, and Taylor Swift's shard gets 1000x the traffic. Hashing doesn't help — some keys are just more active.

```
              Server
     ┌──────────┼──────────┐
     ▼          ▼          ▼
  Shard 1    Shard 2    Shard 3
  1M rps     1k rps     1k rps
  ▲
  └─ Taylor Swift lives here
```

**Time-based hot spots:** shard by creation date → all new writes go to the newest shard.

**Detect:** monitor per-shard **query latency, CPU, request volume**.

| Fix | How |
|---|---|
| **Isolate hot keys** | Move celebrity accounts to a dedicated shard (a good use of directory-style mapping) |
| **Compound shard key** | e.g. `hash(user_id + date)` spreads one user's data across shards over time |
| **Dynamic shard splitting** | DB splits/migrates hot or large shards (MongoDB balancer: automatic; Vitess: operator-driven) |

### 2. Cross-shard operations

Queries that don't align with the shard key must hit **every** shard, wait for all of them, then merge.

- Shard by `user_id`: "get user 12345's profile" → 1 shard. ✅
- "Top 10 most popular posts globally" → query all 64 shards, merge, rank → **64x the network calls**. ❌

```
                 Server
     (aggregate all 30, rank, return top 10)
     ┌─────────────┼─────────────┐
     ▼             ▼             ▼
  Shard 1       Shard 2       Shard 3
  top 10        top 10        top 10
```

| Fix | When |
|---|---|
| **Cache the result** (e.g. 5 min TTL) | Eventual consistency is OK: leaderboards, trending, aggregate stats |
| **Denormalize** related data onto one shard | Frequently queried together; accept duplication and harder updates |
| **Accept the hit** | Rare queries, e.g. an admin dashboard loaded a few times a day |

> **Interview signal:** if you say "query all shards and aggregate" for a **common** use case, pause. Can you denormalize, cache, or precompute with a background job?

### 3. Maintaining consistency

Single DB: wrap "deduct inventory + create order" in one transaction. Sharding breaks this when the data lives on different shards.

| Approach | How | Trade-off |
|---|---|---|
| **Two-phase commit (2PC)** | Coordinator asks all shards to *prepare*, then *commit* | Consistent but **slow and fragile**; a failure mid-way can get stuck. Most prod systems avoid it. |
| **Avoid cross-shard txns** ✅ best | Keep all of a user's data (balance, history, profile) on their shard | All transactions are single-shard: fast and reliable |
| **Saga pattern** | Sequence of steps, each with a **compensating action** | Eventual consistency, no 2PC fragility |
| **Accept eventual consistency** | e.g. denormalized follower counts converge after a few seconds | Simplest; fine for most apps |

**Saga example** — transfer money between users on different shards:

1. Deduct from User A (shard 1).
2. Add to User B (shard 2).
3. If step 2 fails → **refund User A** (compensating action).

> **TL;DR:** constantly needing distributed transactions usually means the **wrong shard key or boundaries**.

## Sharding in modern databases

You probably won't build sharding yourself.

| Database | How it distributes data |
|---|---|
| **Cassandra** | Partitioner (e.g. Murmur3) + virtual nodes → a form of **consistent hashing** onto token ranges |
| **DynamoDB** | Hashes partition key to internal partitions; splits/merges as they grow (not user-facing ring hashing) |
| **MongoDB** | **Range-based chunks** on the shard key (over hash space if hashed key); balancer splits and migrates chunks |
| **Vitess / Citus** | Sharding layers in front of MySQL / PostgreSQL: routing, cross-shard ops, resharding |
| **Aurora / Spanner** | Distributed SQL with built-in sharding |

In interviews it's enough to say:

- *"We'll use DynamoDB with `user_id` as the partition key."*
- *"We'll shard using Vitess on `user_id` and plan for operator-driven online resharding."*

## Sharding in interviews

### When to mention it

> **#1 mistake: sharding too early.** Do the math first and prove a single DB won't work.

| Bottleneck | Example |
|---|---|
| **Storage** | 500M users × 5 KB = 2.5 TB. One Postgres handles that, but 10x growth needs sharding. |
| **Write throughput** | 50K writes/sec at peak → a single DB will struggle. |
| **Read throughput** | 100M DAU making multiple queries, even with read replicas → spread reads across shards. |

**Formula:**

1. Identify the bottleneck.
2. Explain why a single DB won't scale.
3. Propose sharding.

### What to say (social media example)

1. **Shard key from access patterns:** "Most queries are user-centric — feed, posts, followers, likes. I'd shard by `user_id`."
2. **Distribution strategy:** "Hash-based sharding with consistent hashing to spread users evenly."
3. **Trade-offs:** "Global queries like trending posts hit every shard. I'd cache trending content and precompute it with a background job."
4. **Growth:** "Start with 64 shards. Consistent hashing means adding shards later only moves a fraction of the data."

## Cheat sheet

| Topic | Remember |
|---|---|
| When | Only after proving one DB can't handle storage / writes / reads |
| Partitioning | One machine, split a table (horizontal = rows, vertical = columns) |
| Sharding | Horizontal partitioning across machines |
| Good shard key | High cardinality, even distribution, matches common queries |
| Default key | `user_id` (or the main entity ID) |
| Default strategy | **Hash + consistent hashing** |
| Range | Range scans, multi-tenant; watch for hot recent data |
| Directory | Flexible but SPOF + extra latency; rarely the interview answer |
| Hot spots | Isolate hot keys, compound keys, dynamic splitting |
| Cross-shard queries | Cache, denormalize, precompute, or accept if rare |
| Consistency | Keep related data on one shard; sagas over 2PC; eventual consistency is often fine |
| Real systems | DynamoDB, Cassandra, MongoDB, Vitess, Citus, Spanner |
