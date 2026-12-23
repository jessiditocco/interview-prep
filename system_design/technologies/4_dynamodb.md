# DynamoDB

Notes from Hello Interview — Key Technologies — DynamoDB.

> **Why it matters:** DynamoDB is AWS's **fully-managed**, **highly scalable**, **key-value / document NoSQL** database. AWS handles provisioning, patching, replication, and scaling. In an interview it covers almost any persistence need: single-digit-ms latency, auto-sharding, per-request strong consistency, **ACID transactions**, built-in caching (DAX), and CDC (Streams). Not open source, so internals come from AWS docs and the DynamoDB paper.

> **Study tip:** DynamoDB and [Cassandra](6_cassandra.md) are very similar (partition key + sort/clustering key, query-driven modeling, NoSQL at scale). For interviews, you probably only need to know **DynamoDB well**. Better to know one deeply than both shallowly.

> **Ask first:** "Can I use DynamoDB?" Many interviewers say yes; others want vendor-neutral / open-source (e.g. Cassandra, Postgres).

| Buzzword | What it actually means |
|---|---|
| **Fully-managed** | No hardware, config, patching, or scaling work for you |
| **Highly scalable** | Auto-splits partitions as data/traffic grows, no downtime |
| **Key-value** | NoSQL; items looked up by key, flexible attributes |

## Data model

| Concept | What it is | Relational analog |
|---|---|---|
| **Table** | Top-level container. Must define a **primary key**. Can have secondary indexes. | Table |
| **Item** | One record. Must have the primary key. **Max 400KB** including all attributes. | Row |
| **Attribute** | Key-value pair. Scalars (string, number, bool), sets, and **nested** maps/lists. | Column |

**Schema-less:** only the primary key is required. Items in the same table can have different attributes; add new ones anytime. Trade-off: **validation is the app's job**.

```python
# users table: same table, different shapes
{
    "PersonID": 101,
    "LastName": "Smith",
    "FirstName": "Fred",
    "Phone": "555-4321",
}
{
    "PersonID": 102,
    "LastName": "Jones",
    "FirstName": "Mary",
    "Address": {
        "Street": "123 Main",
        "City": "Anytown",
        "State": "OH",
        "ZIPCode": 12345,
    },
}
{
    "PersonID": 103,
    "LastName": "Stephens",
    "FirstName": "Howard",
    "Address": {
        "Street": "123 Main",
        "City": "London",
        "PostalCode": "ER3 5K8",
    },
    "FavoriteColor": "Blue",
}
```

- JSON is only the **transport** format; on-disk storage is proprietary.

### Primary key

`PRIMARY KEY = partition key + (optional) sort key`

| Part | Required? | Decides |
|---|---|---|
| **Partition key** | Yes | **Hashed** → which partition (node) the item lives on |
| **Sort key** | No | **Order** of items within a partition → range queries, sorting |

> **In an interview:** always state the **partition key** (and sort key if you need ranges/sorting). Pick it for your **most common query** and **even distribution**.

**Example: group chat** → partition key `chat_id`, sort key `message_id`. Fetch all messages for a chat, already sorted.

**Why `message_id` and not a timestamp?** Timestamps **collide** (two messages in the same ms → same key → overwrite). Use a **monotonically increasing, unique** ID:

- Per-partition auto-increment counter
- **UUID v7** (timestamp-first → sortable as a string; unlike v1, no MAC address leak)
- **Snowflake ID**
- **ULID**

### Under the hood: partitioning + B-trees

```
 request ──▶ request router ──▶ partition metadata service
                 │                 (hash(PK) → which storage node)
                 ▼
          storage node / partition
          └── B-tree ordered by sort key ──▶ range scan / point lookup
```

| Layer | Mechanism | Gives you |
|---|---|---|
| **Partition key** | Hash → **centralized partition map** looks up the node | Horizontal scale |
| **Sort key** | **B-tree** inside each partition | Efficient ranges + sorted reads |

- Conceptually like consistent hashing, but **not** a peer-to-peer ring (that was the 2007 *Dynamo* paper, which Cassandra follows). DynamoDB uses a **central partition map + placement service**, which also **splits/merges** partitions automatically.
- Query with both keys: hash PK → find node → walk B-tree by SK.

## Secondary indexes

Need to query by something that isn't the partition key? Add an index.

| | **GSI** (Global) | **LSI** (Local) |
|---|---|---|
| **Keys** | **Different** partition key (+ optional sort key) | **Same** partition key, **different** sort key |
| **Use when** | Query on non-PK attributes across all partitions | Extra sort order **within** a partition |
| **Storage** | Own partitions + replicas (basically a **separate table**) | **Co-located** with base table partitions |
| **Size limit** | None | **10GB per partition key** value |
| **Throughput** | Own RCU/WCU | Shares base table's RCU/WCU |
| **Consistency** | **Eventually consistent only** (async updates) | Eventual (default) **or strong** (sync updates) |
| **Create / delete** | **Anytime** | **Only at table creation**; can't remove without dropping table |
| **Max per table** | 20 | 5 |
| **Example** | Users by `email` | Customer's orders by `order_date` |

**Chat example:**

```
 Main table               PK = chat_id   SK = message_id
 GSI  "messages by user"  PK = user_id   SK = message_id   → all msgs a user sent
 LSI  "by attachments"    PK = chat_id   SK = num_attachments
                                         → most-attachment msgs in a chat
```

- Index items can **project** (copy) some or all attributes so you don't need a second lookup.
- **Plan LSIs up front** — you can't add them later.

### Under the hood

- **GSI** = separate internal table with its own hash partitioning. Base-table writes propagate **asynchronously** → index can lag.
- **LSI** = a second **B-tree per partition**, keyed on the LSI sort key. Updated **synchronously** with the base write.
- DynamoDB maintains both automatically and routes index queries to the right structure. Index writes consume extra write capacity.

## Accessing data

| Operation | What it does | Cost |
|---|---|---|
| **GetItem** | One item by full primary key | Cheapest |
| **Query** | Items matching a **partition key** (+ optional sort-key condition) on a table or index | Reads only matching items |
| **Scan** | Reads **every item** in a table/index, paginated | Expensive. **Avoid.** |

- Primary API is the **AWS SDK**. **PartiQL** offers SQL-ish `SELECT/INSERT/UPDATE/DELETE`, but it's just a wrapper over the same operations (no joins).

```python
import boto3
from boto3.dynamodb.conditions import Key

users = boto3.resource("dynamodb").Table("users")

# SQL: SELECT * FROM users WHERE user_id = 101
resp = users.query(KeyConditionExpression=Key("user_id").eq(101))

# SQL: SELECT * FROM users   (scan: reads the whole table)
resp = users.scan()

# Range query on sort key: last 50 messages in a chat
messages = boto3.resource("dynamodb").Table("messages")
resp = messages.query(
    KeyConditionExpression=Key("chat_id").eq(1),
    ScanIndexForward=False,  # newest first
    Limit=50,
)
```

### Reads fetch the whole item

- `ProjectionExpression` returns fewer attributes, but only saves **network**. The **full item is still read** and you're **charged RCUs for its full size**. Not like SQL column selection.
- So **don't stuff big, rarely-needed data into hot items.**

**Example: Yelp.** Don't store reviews inside the `business` item. Every "show business name/address" read would pay for all reviews. Put reviews in their own table, `PK = business_id`.

## Consistency (CAP)

"Pick DynamoDB for AP" is outdated. **Consistency is chosen per read request** (`ConsistentRead=True`), not per table.

| Read type | Behavior | Cost | Served by |
|---|---|---|---|
| **Eventual** (default) | May miss the latest write. AP / BASE. | **0.5 RCU** per 4KB | **Any** of 3 replicas |
| **Strong** | Sees all writes acknowledged before the read | **1 RCU** per 4KB, slightly slower | **Leader** only |

- Strong reads work on the **base table and LSIs only, not GSIs**.
- **Transactions:** `TransactWriteItems` / `TransactGetItems` → **ACID, serializable**, up to **100 items across multiple tables**.
- So DynamoDB fits strong-consistency use cases (e.g. bookings) while keeping hot read paths eventually consistent.

```python
users.get_item(Key={"user_id": 101}, ConsistentRead=True)
```

See [CAP Theorem](../fundamentals/10_cap_theorem.md).

## Architecture

### Replication and fault tolerance

- Every partition has **3 replicas across 3 Availability Zones** (not configurable): **1 leader + 2 followers**.
- Replication group runs **Multi-Paxos**.

```
 Write path:
   client ──▶ leader ──WAL entry──▶ follower A, follower B
              ack once quorum (2 of 3) persisted the log record

 Strong read    ──▶ leader (always up to date)
 Eventual read  ──▶ any replica (follower may lag)
```

### Scalability

- **Auto-sharding:** partition hits size or throughput limits → **split** and redistributed. Hash partitioning keeps load even.
- **Global Tables:** multi-region, active-active replication → local reads/writes worldwide. In an interview, **just naming Global Tables is usually enough** for a global design.
- Pick regions for **user proximity** and **compliance** (data locality).

### Security

- **Encrypted at rest** by default; **TLS enforced** in transit.
- **IAM** for fine-grained access control.
- **VPC endpoints** to reach DynamoDB without the public internet.
- Interview: "encrypted at rest + in transit by default" is enough.

## Pricing and capacity (for back-of-envelope)

| Mode | How it bills | Best for |
|---|---|---|
| **On-demand** | Per request | Unpredictable / spiky traffic |
| **Provisioned** | Reserved RCU/WCU, billed hourly | Predictable traffic (cheaper, but you pay for idle) |

| Unit | Size | Notes | ~Cost |
|---|---|---|---|
| **RCU** | 4KB | 1 strong or 2 eventual reads/sec | $1.12 per million reads |
| **WCU** | 1KB | 1 write/sec; **rounds up** to the next 1KB | $5.62 per million writes |

**Per-partition limits (the numbers to remember):**

| | Units | Throughput |
|---|---|---|
| Reads | **3,000 RCU** | 3,000 × 4KB = **12MB/s** |
| Writes | **1,000 WCU** | 1,000 × 1KB = **1MB/s** |

**Example: YouTube view counts.** 10M views/sec, each write ≥ 1 WCU.

```
 10,000,000 writes/s ÷ 1,000 WCU/partition  ≈ 10,000 partitions
 Provisioned: 10M WCU × $0.00065/WCU-hr × 24 hr ≈ $156,000 / day
 On-demand: much more
```

→ Good gut check that you'd want to **batch/aggregate counts** (e.g. in a stream processor) before writing.

## Advanced features

### DAX (DynamoDB Accelerator)

Built-in **in-memory cache** → **microsecond** reads. Often removes the need for Redis/Memcached.

- **Read-through + write-through.**
- Swap to the **DAX client SDK** (API-compatible, small code change, not fully transparent).
- Two caches, both always on: **item cache** (GetItem / BatchGetItem) and **query cache** (Query / Scan).
- Evicts **LRU** when full; entries also expire via **TTL**.

| Gotcha | Detail |
|---|---|
| **Writes that bypass DAX** | Don't invalidate the cache → **stale** until TTL/eviction |
| **Strongly consistent reads** | **Not cached**; passed straight through to DynamoDB |

```
 read ──▶ DAX ──hit──▶ return
            └─miss──▶ DynamoDB ──▶ cache in DAX ──▶ return
 write ──▶ DAX ──▶ DynamoDB + update cache
```

### Streams (CDC)

**DynamoDB Streams** emit a record for every insert / update / delete, in near real time.

| Use case | How |
|---|---|
| **Keep Elasticsearch in sync** | Stream → Lambda → index into ES/OpenSearch (search on DynamoDB data) |
| **Real-time analytics** | Enable **Kinesis Data Streams** on the table → Firehose → S3 / Redshift / OpenSearch |
| **Change notifications** | Stream → **Lambda** → send notifications, update caches, etc. |

- Firehose **can't read DynamoDB Streams directly**; go through Kinesis Data Streams or a Lambda.

## DynamoDB in an interview

### When to use it

- Almost any persistence layer, **if the interviewer allows AWS**.
- Need **scale + availability** with low ops.
- **Known access patterns** you can model with PK/SK + a few indexes.
- Bonus points: DAX for caching, Streams for syncing other stores, Global Tables for multi-region, transactions when you need ACID.

### When NOT to use it

| Don't use it for... | Because... |
|---|---|
| **Very high-volume workloads on a budget** | Pay per read/write; 100Ks of writes/sec gets expensive fast |
| **Complex / ad hoc queries** | No joins, no ad hoc aggregations |
| **Lots of index juggling** | If you're piling on GSIs/LSIs to fake relational queries, use **Postgres** |
| **Vendor-neutral designs** | AWS lock-in; use Cassandra / Postgres instead |

### DynamoDB vs Cassandra (quick contrast)

| | DynamoDB | Cassandra |
|---|---|---|
| Hosting | Fully managed (AWS only) | Self-hosted / open source |
| Partition lookup | Central partition map | Peer-to-peer hash ring + gossip |
| Replication | Leader + 2 followers, Multi-Paxos | Leaderless, tunable `R + W > RF` |
| Storage in partition | B-tree | LSM tree |
| Transactions | ACID, up to 100 items | None (row-level atomicity only) |

See [Cassandra](6_cassandra.md).

## Summary

DynamoDB is a managed key-value store: hash the **partition key** to find the partition, walk a **B-tree** on the **sort key** within it. Add **GSIs** for other access patterns (eventually consistent) and **LSIs** for extra sort orders (defined at creation). Choose **eventual vs strong** per read, use **transactions** for ACID, **DAX** for caching, and **Streams** for CDC. Model around your queries, avoid scans, and keep hot items small.

## Cheat sheet

```
What it is        → AWS fully-managed key-value / document NoSQL
Data model        → table → item (≤ 400KB) → attributes (scalar, set, nested)
Schema            → schema-less; only primary key required
Primary key       → partition key (hashed → node) + optional sort key (B-tree order)
Sort key IDs      → unique + monotonic: UUID v7 · Snowflake · ULID (not raw timestamps)
Partition lookup  → request router + central partition map (not a gossip ring)
GSI               → different PK; own partitions/throughput; eventual only;
                    add anytime; max 20
LSI               → same PK, different SK; shares throughput; strong OK;
                    creation-time only; 10GB/PK; max 5
Access            → GetItem · Query (by key, ranges on SK) · Scan (avoid)
Projection        → saves network, NOT RCUs; full item is still read
Consistency       → per request: eventual (0.5 RCU/4KB, any replica)
                    vs strong (1 RCU/4KB, leader; not on GSIs)
Transactions      → ACID, serializable, ≤ 100 items, across tables
Replication       → 3 AZs; leader + 2 followers; Multi-Paxos; quorum 2/3
Scaling           → auto split/merge partitions; Global Tables for multi-region
Security          → encrypted at rest + TLS by default; IAM; VPC endpoints
Capacity units    → RCU = 4KB read · WCU = 1KB write (rounds up)
Per partition     → 3,000 RCU (12MB/s) · 1,000 WCU (1MB/s)
Pricing           → on-demand (spiky) vs provisioned (predictable)
DAX               → in-memory read/write-through cache, µs reads;
                    no caching of strong reads; bypass writes → stale
Streams           → CDC → Lambda / Elasticsearch sync / Kinesis analytics
Avoid when        → huge write volume on a budget · joins/ad hoc queries ·
                    index-heavy relational needs · must stay vendor-neutral
```
