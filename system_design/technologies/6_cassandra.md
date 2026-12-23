# Cassandra

Notes from Hello Interview — Key Technologies — Cassandra.

> **Why it matters:** Cassandra is an open-source, distributed **NoSQL wide-column** database built for **massive write throughput** and **high availability**. Originally built at Facebook for inbox search; now used by Discord, Netflix, Apple, Bloomberg. It combines ideas from **Dynamo** (consistent hashing, replication, tunable consistency) and **Bigtable** (wide-column model, LSM storage). Scales horizontally on commodity hardware, with **eventually consistent** semantics.

## Basics

### Data model

| Concept | What it is | Relational analog |
|---|---|---|
| **Keyspace** | Top-level container. Defines the **replication strategy** and owns user-defined types (UDTs). | Database |
| **Table** | Lives in a keyspace; has a schema of columns + primary key. | Table |
| **Row** | One record, identified by its **primary key**. | Row |
| **Column** | Name + type + value. Each also stores a **write timestamp**. | Column |

**Wide-column** means rows in the same table **don't need the same columns**. No storing `NULL` for every missing column like a relational DB.

```
 Keyspace: chat
 ├── Table: users
 │   ├── user_id=101 → name: Evan,   email: evan@...,   age: 15
 │   └── user_id=102 → name: Stefan, email: stefan@..., age: 25, address: ...
 └── Table: messages
     ├── msg_id=5 → sender: Evan, text: "I love cassandra"
     └── msg_id=6 → sender: Evan, text: "Check out hellointerview.com!"
```

Mental model: **one big nested JSON / dict**.

```python
{
    "keyspace1": {
        "table1": {
            "row1": {"col1": 1, "col2": "2"},
            "row2": {"col1": 10, "col3": 3.0},  # different columns: fine
            "row3": {
                "col4": {"company": "Hello Interview", "city": "Seattle"}
            },
        }
    }
}
```

- Columns support many types, including **UDTs** and JSON → good for flat and nested data.
- Conflicting writes to the same column across replicas → **last write wins** (by timestamp).

### Primary key

`PRIMARY KEY = partition key + clustering key(s)`

| Part | Count | Decides |
|---|---|---|
| **Partition key** | 1+ columns | **Which partition (node)** the row lives on |
| **Clustering key** | 0+ columns | **Sort order** of rows within the partition |

```sql
-- Partition key a, no clustering key
CREATE TABLE t (a text, b text, c text, PRIMARY KEY (a));

-- Partition key a, clustering key b (ascending)
CREATE TABLE t (a text, b text, c text, PRIMARY KEY ((a), b))
WITH CLUSTERING ORDER BY (b ASC);

-- Composite partition key (a, b), clustering key c
CREATE TABLE t (a text, b text, c text, d text, PRIMARY KEY ((a, b), c));

-- Partition key a, clustering keys b, c
CREATE TABLE t (a text, b text, c text, d text, PRIMARY KEY ((a), b, c));

-- Same as above (first column alone = partition key)
CREATE TABLE t (a text, b text, c text, d text, PRIMARY KEY (a, b, c));
```

> **Syntax rule:** inner parentheses group the partition key. Without them, only the **first** column is the partition key; the rest are clustering keys.

Same concept as DynamoDB's partition key + sort key, basically 1:1.

## Key concepts

### Partitioning: consistent hashing

Naive `hash(key) % num_nodes` has two problems:

1. **Add/remove a node → almost every key remaps** → massive data movement.
2. **Uneven load** if you're unlucky with the hash.

**Consistent hashing** fixes #1: hash keys onto a **ring**; walk **clockwise** to the first node.

```
                n1 (0)
        n8 (87)        n2 (12)

     n7 (75)      ring      n3 (25)
                              ▲
        n6 (62)        n4 (37)   key hashes to 20 → walk clockwise → n3
                n5 (50)
```

- Node **joins** → takes some keys from the next node clockwise.
- Node **leaves** → its keys move to the next node clockwise.
- Only **one neighbor** is affected either way.

**Vnodes (virtual nodes)** fix #2: each **physical** node owns **many** points (tokens) on the ring.

- Spreads load more evenly.
- Bigger machines can own **more vnodes** → more data.

See [Consistent Hashing](../fundamentals/09_consistent_hashing.md).

### Replication

- From the key's position, walk **clockwise** to pick the next N−1 replicas.
- **Skip vnodes on a physical node already chosen**, so one machine dying can't take out multiple replicas.

```
 RF = 3:  key hashes to n2 → replicate to n3, n4
```

| Strategy | How | Use |
|---|---|---|
| **`NetworkTopologyStrategy`** | **Data-center and rack aware**: spreads replicas across DCs and racks | **Production** |
| **`SimpleStrategy`** | Just walks the ring clockwise | Dev / testing |

```sql
-- 3 replicas
ALTER KEYSPACE hello_interview WITH REPLICATION =
  {'class': 'SimpleStrategy', 'replication_factor': 3};

-- 3 replicas in dc1, 2 in dc2
ALTER KEYSPACE hello_interview WITH REPLICATION =
  {'class': 'NetworkTopologyStrategy', 'dc1': 3, 'dc2': 2};
```

### Consistency (tunable)

- **No transactions, no ACID.** Only **row-level atomicity and isolation within a partition**.
- You pick a **consistency level** per read/write = how many replicas must respond for success.

| Level | Replicas that must respond | Leans toward |
|---|---|---|
| `ONE` | 1 | Availability + speed |
| `QUORUM` | Majority: `⌊RF/2⌋ + 1` | Balance |
| `ALL` | Every replica | Consistency |

**QUORUM reads + QUORUM writes = reads see the latest write**, because the two majorities must overlap in at least one node.

```
 RF = 3 → quorum = 2

   Write → n1, n2
   Read  → n2, n3
             ▲
        overlap: n2 has the write
```

General rule: **`R + W > RF` → strong reads.**

- Default posture is still **eventual consistency**: given time, all replicas converge.
- See [CAP Theorem](../fundamentals/10_cap_theorem.md).

### Query routing

- **Any node can be the coordinator.** No leader, no special router.
- Client sends a query to any node → that node becomes **coordinator** → it hashes the key, knows the replication strategy and consistency level, and forwards to the right replicas.
- Nodes know the cluster layout via **gossip** (below).

```
 Client ──1. query──▶ n5 (coordinator) ──2. route──▶ replicas n2, n3, n4
```

### Storage model: LSM tree

**The reason Cassandra writes are fast.** Uses a **Log-Structured Merge (LSM) tree** instead of the **B-tree** most databases use.

- Every create / update / delete is a **new appended entry**, not an in-place change.
- A row's current state = **merge** of its entries, newest wins.
- **Deletes write a tombstone** (a "removal" marker).

| Piece | Where | What |
|---|---|---|
| **Commit log** | Disk | Write-ahead log (WAL) for durability |
| **Memtable** | Memory | Sorted (by primary key) buffer of recent writes |
| **SSTable** (Sorted String Table) | Disk | **Immutable** file of a flushed memtable |

**Write path:**

```
 0. write arrives
 1. append to commit log          (disk, durable)
 2. write to memtable             (memory, sorted)
 3. memtable full / time elapsed → flush to new SSTable  (disk, immutable)
 4. drop commit log entries for that memtable  (now safe in SSTable)

  Memory:  [ Memtable ]
              │ flush
  Disk:    [ Commit log ]   [SSTable 1][SSTable 2][SSTable 3][SSTable 4]
```

**Read path:**

1. Check the **memtable** (freshest data).
2. Use a **Bloom filter** per SSTable to skip ones that definitely don't have the key.
3. Read candidate SSTables **newest → oldest**; merge to get the latest state.
4. **SSTable index** maps key → byte offset in the file, so lookups jump straight there (similar to a B-tree pointer).

**Compaction:** background merge of SSTables into fewer, consolidated ones. Drops overwritten values and **purges tombstoned data**. Efficient because all inputs are already sorted (merge-sort style).

> **Trade-off:** writes are cheap sequential appends; reads may touch several files. **Write-optimized over read-optimized.**

### Gossip

Peer-to-peer protocol for sharing cluster state (who's alive, schema, etc.). Every node knows everything → **no single point of failure**.

- Each node tracks, per peer:
  - **Generation** = timestamp of when the node bootstrapped.
  - **Version** = logical clock, ticks ~every second.
- Together these act like a **vector clock**, so nodes can ignore stale info.
- Nodes gossip with random peers, **biased toward seed nodes**.
- **Seed nodes** bootstrap the cluster and act as guaranteed gossip hubs, preventing isolated sub-clusters that never hear from each other.

### Fault tolerance

**Detecting failure:** **Phi Accrual Failure Detector**. Each node *independently* decides whether a peer is down, based on gossip heartbeats.

- Unresponsive node gets **convicted** → stop routing to it.
- Starts heartbeating again → rejoins.
- Convicted nodes **stay in the ring** until an admin changes topology. This prevents flaky networks or restarts from triggering expensive data rebalancing.

**Handling writes to a down node: hinted handoff.**

```
 1. Client ──write──▶ coordinator
 2. Coordinator writes to replicas; n8 is down ✗
 3. Coordinator stores a "hint" (the write meant for n8)
 4. n8 comes back → coordinator replays the hint to n8
```

- **Short-term** fix only; hints expire.
- Nodes down for a long time are **rebuilt** or fixed via **read repair**.

## How to use Cassandra

### Data modeling is query-driven

| Relational | Cassandra |
|---|---|
| **Entity-relationship driven** | **Query (access-pattern) driven** |
| Normalized: one copy per entity | **Denormalized**: duplicate data across tables per query |
| Foreign keys, JOINs | No FKs, no JOINs: **single-table queries** |

**Start from the queries**, then design tables around them. Consider:

| Factor | Question |
|---|---|
| **Partition key** | Which data must live together to serve a query from **one partition**? |
| **Partition size** | How big can the worst partition get? Can it **grow forever**? |
| **Clustering key** | What order do reads need? |
| **Denormalization** | Which data must be duplicated so each query hits one table? |

### Example: Discord messages

**Access pattern:** fetch the **most recent** messages in a channel, then scroll back a bit.

**v1:**

```sql
CREATE TABLE messages (
  channel_id bigint,
  message_id bigint,
  author_id bigint,
  content text,
  PRIMARY KEY (channel_id, message_id)
) WITH CLUSTERING ORDER BY (message_id DESC);
```

- Partition by `channel_id` → a channel's messages live in **one partition**, no scatter-gather.
- Cluster by `message_id DESC` → newest first.
- **Why `message_id` and not `created_at`?** It's a **Snowflake ID**: time-sortable *and* unique (timestamp + machine ID + sequence). Timestamps alone can **collide**, and a collision on a primary key silently overwrites a row.

**Problem:** busy channels → **huge partitions** → performance degrades. And partitions **grow forever**.

**v2: add a time bucket to the partition key.**

```sql
CREATE TABLE messages (
  channel_id bigint,
  bucket int,
  message_id bigint,
  author_id bigint,
  content text,
  PRIMARY KEY ((channel_id, bucket), message_id)
) WITH CLUSTERING ORDER BY (message_id DESC);
```

- `bucket` = a **10-day window** since Discord's epoch (Jan 1, 2015).
- Even the busiest channel's 10 days fits in one partition → **bounded size**.
- New buckets roll over with time → no unbounded growth.
- Recent messages are usually in **one bucket** → still mostly single-partition reads. Exceptions: right after a bucket rolls over, or quiet channels (a small minority of queries).

> **Pattern: bucketing.** When a partition can grow unbounded, add a time (or hash) bucket to the partition key.

### Example: Ticketmaster seat browsing

Browsing **doesn't need strict consistency**: availability changes while you look, and the checkout flow re-checks a consistent DB. Browsing **must stay up** (most users browse, few buy). Good fit for Cassandra.

**v1:**

```sql
CREATE TABLE tickets (
  event_id bigint,
  seat_id bigint,
  price bigint,
  PRIMARY KEY (event_id, seat_id)  -- seat_id only for uniqueness
);
```

**Problem:** events with 10,000+ seats in one partition, and the DB must **aggregate** (counts, prices) on every view. Repeated constantly for popular events.

**v2: let the UX drive the schema.** The UI shows a venue map → click a **section** → see its seats.

```sql
-- Seats within one section
CREATE TABLE tickets (
  event_id bigint,
  section_id bigint,
  seat_id bigint,
  price bigint,
  PRIMARY KEY ((event_id, section_id), seat_id)
);

-- Venue overview: one row per section, pre-aggregated
CREATE TABLE event_sections (
  event_id bigint,
  section_id bigint,
  num_tickets bigint,
  price_floor bigint,
  PRIMARY KEY (event_id, section_id)
);
```

- `tickets` is now **smaller partitions**, spread across nodes, matching the "click a section" query.
- `event_sections` is **denormalized** summary data: no aggregation at read time. Partitioned by `event_id`, and events have few sections (< 100), so it's one small partition.
- Counts can be **eventually consistent**. Ticketmaster just shows "100+" anyway.

> **Takeaway:** access patterns *and the UX* shape the schema. Split big partitions along how users actually navigate, and pre-compute aggregates into their own table.

## Advanced features

| Feature | What it does | When |
|---|---|---|
| **Storage Attached Indexes (SAI)** | Global secondary indexes on columns. Slower than partition-key reads, but decent. | **Infrequent** query patterns not worth a whole denormalized table |
| **Materialized views** | Cassandra auto-maintains a denormalized table from a source table | Avoid app code writing to multiple tables |
| **Search indexing** | Plug into Elasticsearch / Solr (e.g. Stratio Lucene Index) | Full-text / flexible search |

## Cassandra in an interview

### When to use it

- **Availability > consistency** (AP-leaning).
- **High write throughput** (LSM tree storage).
- **Massive scale**: horizontal, leaderless, multi-DC.
- **Flexible / sparse schemas** (wide-column).
- A few **clear, known access patterns** to model around.

Examples: chat messages, activity feeds, time-series / event logs, IoT sensor data, browsing views that tolerate staleness.

### When NOT to use it

| Don't use it for... | Because... |
|---|---|
| **Strict consistency / transactions** | No ACID; only row-level atomicity in a partition; LWW conflicts |
| **Ad hoc / complex queries** | No JOINs, no ad hoc aggregations; queries must match the partition key |
| **Unknown or rapidly changing access patterns** | Schema is built around specific queries |

## Summary

Cassandra is a leaderless, wide-column, write-optimized database: consistent hashing with vnodes for partitioning, ring-walk replication, tunable consistency, an LSM-tree storage engine, and gossip for cluster state. Use it with **query-driven modeling**: pick partition keys that serve each query from one partition, keep partitions bounded, and denormalize freely.

## Cheat sheet

```
What it is       → distributed, leaderless, wide-column NoSQL (Dynamo + Bigtable)
Strengths        → write throughput · availability · horizontal scale · multi-DC
Data model       → keyspace → table → row → column; rows can have different columns
Primary key      → ((partition key), clustering keys)
  partition key  → which node; clustering key → sort order within partition
Partitioning     → consistent hashing ring + vnodes (even load, minimal remap)
Replication      → walk ring clockwise, skip same physical node
                   NetworkTopologyStrategy (prod, DC/rack aware) · SimpleStrategy (dev)
Consistency      → tunable per query: ONE · QUORUM · ALL
                   QUORUM read + QUORUM write → overlap → see latest (R + W > RF)
Transactions     → none; row-level atomic within a partition; last write wins
Routing          → any node is coordinator; gossip shares cluster state
Write path       → commit log → memtable → flush to immutable SSTable
Read path        → memtable → Bloom filters → SSTables newest→oldest → merge
Deletes          → tombstones; purged by compaction
Compaction       → merge sorted SSTables, drop old versions + tombstones
Gossip           → peer-to-peer; generation + version; seed nodes as hubs
Failure detect   → Phi Accrual; convicted nodes stay in ring (no rebalance)
Down node writes → hinted handoff (short-term); long outage → rebuild / read repair
Modeling         → query-driven; denormalize; one query = one partition
Big partitions   → add a bucket to the partition key (Discord: 10-day buckets)
Aggregates       → precompute into a separate table (Ticketmaster event_sections)
Extras           → SAI (secondary idx) · materialized views · Elasticsearch/Solr
Avoid when       → need ACID/strong consistency · JOINs/ad hoc queries · unknown queries
```
