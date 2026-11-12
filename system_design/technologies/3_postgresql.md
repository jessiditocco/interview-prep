# PostgreSQL

Notes from Hello Interview — Key Technologies — PostgreSQL.

> **Why it matters:** PostgreSQL should be your **default database** in a system design interview. Start with Postgres, then justify why you'd deviate. The interviewer isn't looking for a DBA. They want to see informed trade-offs: when to pick it, when not to, and how it scales.

**Common traps:**
- Going too deep on internals (MVCC, WAL) when the interviewer just wants to know if it fits your data.
- Broad claims like "NoSQL scales better than Postgres" with no nuance.
- Saying "it's ACID compliant" without explaining *how* you'll use ACID to meet your requirements.

---

# Part 1: The basics

## Relational model

- Data lives in **tables** (a.k.a. *relations*). Think spreadsheet: typed **columns**, one **row** per record.
- **Primary key**: uniquely identifies a row. Postgres auto-creates a B-tree index on it.
- **Foreign key**: a column that must point at a valid row in another table. Postgres **enforces** it.

```sql
CREATE TABLE users (
    id         SERIAL PRIMARY KEY,
    username   VARCHAR(50)  UNIQUE NOT NULL,
    email      VARCHAR(255) UNIQUE NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE posts (
    id         SERIAL PRIMARY KEY,
    user_id    INTEGER REFERENCES users(id),   -- foreign key
    content    TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

| Constraint | Meaning |
|---|---|
| `PRIMARY KEY` | Unique row ID |
| `UNIQUE` | No two rows share this value |
| `NOT NULL` | Value is required |
| `REFERENCES t(col)` | Foreign key: must match a real row in `t` |
| `CHECK (...)` | Custom rule, e.g. `balance >= 0` |

### Referential integrity

**Referential integrity** = every foreign key points at a row that actually exists. No orphans.

- Can't insert a post with `user_id = 999` if user 999 doesn't exist → Postgres rejects it.
- Can't delete a user who still has posts → rejected by default, unless you choose a different behavior:

| `ON DELETE` option | What happens to the user's posts |
|---|---|
| *(default)* `NO ACTION` / `RESTRICT` | Delete is blocked |
| `CASCADE` | Posts are deleted too |
| `SET NULL` | `posts.user_id` becomes `NULL` |

```sql
user_id INTEGER REFERENCES users(id) ON DELETE CASCADE
```

> In NoSQL stores you usually enforce this yourself in app code. In Postgres the database guarantees it, which is a big reason to pick it for data like comments and follows.

### Relationship types

| Type | Example | How it's modeled |
|---|---|---|
| **One-to-one** | User ↔ profile settings | FK + `UNIQUE` on one side |
| **One-to-many** | User → posts | FK on the "many" side (`posts.user_id`) |
| **Many-to-many** | Users ↔ posts they like | **Join table** with two FKs |

```sql
-- Join table for likes (many-to-many)
CREATE TABLE likes (
    user_id    INTEGER REFERENCES users(id),
    post_id    INTEGER REFERENCES posts(id),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (user_id, post_id)   -- a user can like a post only once
);
```

### Normalization vs. denormalization

- **Normalization** = split data into separate tables linked by keys.
  - No duplicated data (user info isn't copied into every post).
  - Integrity: change a username once, it's updated everywhere.
  - Flexible: add user columns without touching posts.
- **Denormalization** = deliberately duplicate data for read speed.
  - e.g. store `like_count` on `posts` instead of `COUNT(*)` over `likes` each time.
  - Trade-off: faster reads vs. keeping the copy in sync. **Great interview talking point.**

## SQL command types

| Category | Stands for | Purpose | Examples |
|---|---|---|---|
| **DDL** | Data Definition Language | Define structure | `CREATE TABLE`, `ALTER TABLE`, `DROP TABLE` |
| **DML** | Data Manipulation Language | Read / change data | `SELECT`, `INSERT`, `UPDATE`, `DELETE` |
| **DCL** | Data Control Language | Permissions | `GRANT`, `REVOKE` |
| **TCL** | Transaction Control Language | Transactions | `BEGIN`, `COMMIT`, `ROLLBACK` |

> You rarely write SQL in a system design interview. Expect "how would you query this efficiently?" or "what indexes would you add?" instead.

## ACID

ACID = **Atomicity, Consistency, Isolation, Durability**. Postgres follows it strictly, unlike many NoSQL stores (MongoDB, Cassandra) that relax guarantees for speed.

Running example: move $100 from savings to checking.

```sql
BEGIN;
  UPDATE accounts SET balance = balance - 100 WHERE account_id = 'savings';
  UPDATE accounts SET balance = balance + 100 WHERE account_id = 'checking';
COMMIT;
```

| Property | Plain English | In the example |
|---|---|---|
| **Atomicity** | All or nothing | Crash after the debit? Whole transaction rolls back. Money never vanishes. |
| **Consistency** | Only valid states; every constraint holds | `CHECK (balance >= 0)` rejects a transfer that overdraws. |
| **Isolation** | Concurrent transactions don't step on each other | Two transfers at once behave predictably (see below). |
| **Durability** | Committed = survives a crash | Guaranteed by the **WAL** (Write-Ahead Log). |

> **ACID "C" ≠ CAP "C".** ACID consistency = data obeys your rules and constraints. CAP consistency = every read sees the latest write.

### Isolation: the anomalies

Isolation is about **what one transaction can see of another transaction that's running at the same time**. Weaker isolation is faster but allows these anomalies:

| Anomaly | What happens | Example (T1 and T2 run at the same time) |
|---|---|---|
| **Dirty read** | You read data another transaction **hasn't committed yet**. If it rolls back, you acted on data that never existed. | T2 sets balance to $0 (not committed). T1 reads $0. T2 rolls back. T1 used a value that was never real. |
| **Non-repeatable read** | You read the **same row twice** in one transaction and get **different values**, because someone committed an update in between. | T1 reads balance = $100. T2 updates it to $50 and commits. T1 reads again: $50. |
| **Phantom read** | You run the **same query twice** and get a **different set of rows**, because someone inserted or deleted matching rows in between. | T1 counts bids on item 123: 5. T2 inserts a bid and commits. T1 counts again: 6. |
| **Serialization anomaly** | Each transaction looks fine alone, but the combined result **couldn't happen in any one-at-a-time order**. | Two doctors are on call. Each checks "is someone else on call?" (yes), and both go off call. Now nobody is on call (a.k.a. *write skew*). |

Quick way to remember: **dirty** = uncommitted data; **non-repeatable** = same *row* changed; **phantom** = new or missing *rows*; **serialization** = the combination is wrong even though no single read was.

### Isolation: the levels

Each level blocks more anomalies than the one before it, at more cost. ✅ = prevented, ❌ = can happen.

| Level | Dirty read | Non-repeatable read | Phantom read | Serialization anomaly | How it behaves in Postgres |
|---|---|---|---|---|---|
| **Read Uncommitted** | ✅ *(standard allows it; Postgres doesn't)* | ❌ | ❌ | ❌ | Treated **exactly like Read Committed** |
| **Read Committed** *(default)* | ✅ | ❌ | ❌ | ❌ | Each **statement** sees a fresh snapshot of committed data. Fast, good for most workloads. |
| **Repeatable Read** | ✅ | ✅ | ✅ *(standard allows it; Postgres doesn't)* | ❌ | Whole **transaction** sees one snapshot from its start. Conflicting writes → error, must retry. |
| **Serializable** | ✅ | ✅ | ✅ | ✅ | Acts as if transactions ran **one at a time**. Conflicts → one is rolled back, **app must retry**. |

- Postgres has **3 distinct behaviors**, not 4. **MVCC** (multiversion concurrency control: readers see a snapshot instead of waiting on writers) means dirty reads are impossible at every level.
- Postgres's **Repeatable Read is stronger than the SQL standard** because it also blocks phantoms. You may not need Serializable where you would in other databases.
- Set it per transaction:

```sql
BEGIN;
SET TRANSACTION ISOLATION LEVEL SERIALIZABLE;  -- or REPEATABLE READ / READ COMMITTED
-- ...
COMMIT;
```

### Durability and the WAL

1. Changes are written to the **WAL** (Write-Ahead Log).
2. The WAL is flushed to disk (a fast, sequential write).
3. Only then is the transaction committed. After a crash, Postgres **replays the WAL**.

- You can trade durability for speed with `synchronous_commit = off`, which can lose the last few writes on a crash.

### When ACID matters

| Use case | Need ACID? |
|---|---|
| Financial transactions | **Yes**: no lost or double-spent money |
| User authentication | **Probably**: avoids security bugs |
| Social media likes | Eventual consistency is fine |
| Analytics events | Often favor throughput over strictness |

---

# Part 2: Postgres in system design

## Motivating example: a social media app

| Requirement | What it needs from the DB |
|---|---|
| Create a DM thread + participants + first message | **Atomic** multi-step write (transaction) |
| Comments and follows | **Referential integrity** (foreign keys) |
| Like counts | Can be **eventually consistent** |
| Profile page: recent posts, follower count | **Efficient reads** (indexes) |
| Search posts and users | **Full-text search** |
| Growth | Scaling reads and writes |

## Read performance

Reads usually far outnumber writes. The main tool is **indexes**: without one on `posts.user_id`, a profile page scans every post.

### B-tree (the default)

Good for:
- Exact match: `WHERE email = 'x@y.com'`
- Range: `WHERE created_at > '2024-01-01'`
- Sorting: `ORDER BY username` (when the sort matches the index column order)

```sql
CREATE INDEX idx_users_email     ON users(email);
CREATE INDEX idx_posts_user_date ON posts(user_id, created_at);  -- multi-column
```

> **Trap:** "index every column." Each index slows writes, uses disk, and might not even be used if the planner prefers a full scan.

### Specialized indexes (often replace a separate database)

| Need | Index / feature | Replaces |
|---|---|---|
| Full-text search | `tsvector` column + **GIN** index | Elasticsearch (for simple cases) |
| Flexible metadata | **JSONB** column + **GIN** index | MongoDB |
| Location queries | **PostGIS** extension + **GiST** index | Specialized geo DB |

**GIN** (Generalized Inverted Index) works like the index at the back of a book: word → every place it appears.

```sql
-- Full-text search
ALTER TABLE posts ADD COLUMN search_vector tsvector;
CREATE INDEX idx_posts_search ON posts USING GIN(search_vector);
SELECT * FROM posts WHERE search_vector @@ to_tsquery('postgresql & database');

-- JSONB metadata (location, mentions, hashtags, media...)
ALTER TABLE posts ADD COLUMN metadata JSONB;
CREATE INDEX idx_posts_metadata ON posts USING GIN(metadata);
SELECT * FROM posts WHERE metadata @> '{"mentions": ["user123"]}';

-- PostGIS: posts within 5 km of San Francisco
CREATE EXTENSION postgis;
ALTER TABLE posts ADD COLUMN location geography(Point, 4326);
CREATE INDEX idx_posts_location ON posts USING GIST(location);
SELECT * FROM posts
WHERE ST_DWithin(location,
                 ST_MakePoint(-122.4194, 37.7749)::geography,
                 5000);  -- meters
```

- Full-text search supports stemming (find/finds/finding), ranking, multiple languages, AND/OR/NOT.
- **Reach for Elasticsearch only when you need:** advanced relevance, faceted search, fuzzy / search-as-you-type, huge distributed datasets, heavy aggregations.
- **GiST** (Generalized Search Tree) uses bounding boxes for spatial lookups. Uber originally ran ride matching on PostGIS.
- You can **combine** all three in a single query (text + JSONB + distance).

### Query optimization

| Technique | Idea | Trade-off |
|---|---|---|
| **Covering index** | Store extra columns *in* the index (`INCLUDE`) so the query never touches the table | Bigger index, slightly slower writes |
| **Partial index** | Only index a subset of rows (`WHERE status = 'active'`) | Only helps queries that match the filter |

```sql
CREATE INDEX idx_posts_user_include ON posts(user_id) INCLUDE (title, created_at);
CREATE INDEX idx_active_users ON users(email) WHERE status = 'active';
```

### Rough performance numbers (single node)

| Read type | Throughput |
|---|---|
| Simple indexed lookup | Tens of thousands/s per core (often **50k+**) |
| Indexed multi-table join | Thousands to tens of thousands/s |
| Complex analytical query | Hundreds to low thousands/s |
| Full table scan | Depends on whether data fits in RAM |

| Scale rule of thumb | Threshold |
|---|---|
| Tables get unwieldy | > **100M rows** |
| Full-text search works well | Up to tens of millions of docs |
| Complex joins get hard | Tables > **10M rows** |
| Big performance drop | Working set > **RAM** |

> **Memory is king.** Keep the working set (hot data) in RAM.

## Write performance

### What happens on a write

```
 1. Buffer cache + WAL record   [memory]   page marked "dirty"
 2. WAL flush at COMMIT         [disk]     sequential → now durable
 3. Background writer           [mem→disk] dirty pages written later, batched
 4. Index updates               [both]     each index = more WAL + work
```

- **Commit latency is gated by the WAL flush** (disk I/O).
- More indexes = slower writes.

### Throughput (single node, good hardware, Read Committed)

| Write type | Throughput |
|---|---|
| Simple inserts | ~**5,000/s per core** |
| Updates touching indexes | ~1,000–2,000/s per core |
| Complex multi-table transactions | Hundreds/s |
| Bulk operations | Tens of thousands of rows/s |

**What limits it:** disk I/O for the WAL, number of indexes, synchronous replication, transaction complexity, and **connections**. Postgres forks one OS process per connection, so put a pooler like **PgBouncer** in front.

> Need more than ~5k writes/s? That doesn't rule out Postgres. It means you need to **shard**.

### Scaling writes

| Option | How | Catch |
|---|---|---|
| **Vertical scaling** | Faster NVMe (WAL), more RAM, more cores | Has a ceiling; weak interview answer by itself |
| **Batching** | Many rows in one `INSERT` / transaction | Crash mid-batch loses the batch |
| **Write offloading** | Queue (Kafka) → background workers write in batches | Async; only for non-critical writes (analytics, logs, "last seen") |
| **Table partitioning** | Split one big table into many by range  (often time) - usually on same node | Best for data with a natural lifecycle |
| **Sharding** | Spread data across multiple Postgres instances or machines | Cross-shard queries, schema sync, ops overhead |

```sql
-- Time-based partitioning
CREATE TABLE posts (
    id SERIAL, user_id INT, content TEXT, created_at TIMESTAMP
) PARTITION BY RANGE (created_at);

CREATE TABLE posts_2024_01 PARTITION OF posts
    FOR VALUES FROM ('2024-01-01') TO ('2024-02-01');
```

- **Partitioning** helps writes (parallel inserts, smaller per-partition indexes) **and** reads (only scan recent partitions). Old partitions can move to cheaper storage.
- **Sharding** is the most common interview answer. **Shard on the column you query by most** (e.g. `user_id`) so a user's data lives on one shard and you avoid scatter-gather.
- Postgres has **no built-in sharding** (unlike DynamoDB). Do it yourself or use **Citus**.

## Replication

Two purposes: **scale reads** and **high availability**.

| Mode | Behavior | Pro | Con |
|---|---|---|---|
| **Asynchronous** *(default)* | Primary confirms immediately, replicates in the background | Fastest writes | Primary dies before replicating → recent writes lost |
| **Synchronous** | Primary waits for ≥1 replica to confirm | Committed data is on multiple nodes | Added latency on every write |

- **Hybrid** is common: a few sync replicas for safety plus many async replicas for read scale.

### Read replicas

```
          writes                 reads
 App ───────────────▶ Primary ◀────┐
  │                     │ replicate │
  └──── reads ──▶ Replica 1, Replica 2, ... Replica N
```

- Read throughput × N replicas.
- **Caveat: replication lag** → a user may not see their own write (breaks **read-your-writes** consistency). Fix: route that user's reads to the primary for a short time after they write.

### High availability (failover)

1. Detect the primary is down.
2. Promote a replica to primary.
3. Update connection info and repoint apps.

> Managed services (AWS RDS, GCP Cloud SQL) automate failover. In an interview, knowing it exists is enough. Say: *"Replication isn't just for read load. It keeps us up if we lose a node."*

## Concurrency in practice

**Transactions alone aren't enough** when two users race. Classic example: **auction bidding**.

```sql
BEGIN;
SELECT maxBid FROM Auction WHERE id = 123;          -- both read $90
INSERT INTO bids (item_id, user_id, amount) VALUES (123, 456, 100);
UPDATE Auction SET maxBid = 100 WHERE id = 123 AND maxBid < 100;
COMMIT;
```

Under Read Committed:
1. A reads max = $90. B reads max = $90.
2. A bids $100, updates max, commits.
3. B (still thinking $90) inserts a $95 bid. Its `UPDATE` hits 0 rows, but the **INSERT still succeeds**.
4. Result: an invalid $95 bid is stored. The read and write weren't atomic together.

### Three fixes

**1. Row-level locking (`FOR UPDATE`):** lock the row while you check and write.

```sql
BEGIN;
SELECT maxBid FROM Auction WHERE id = 123 FOR UPDATE;  -- others wait here
INSERT INTO bids (item_id, user_id, amount) VALUES (123, 456, 100);
UPDATE Auction SET maxBid = 100 WHERE id = 123;
COMMIT;
```

> Say *"transactions **with row-level locking** on the auction row,"* not just "we'll use transactions."

**2. Serializable isolation:** `SET TRANSACTION ISOLATION LEVEL SERIALIZABLE`. Postgres detects the conflict and aborts one transaction, which must retry.

**3. Optimistic concurrency control (OCC):** no locks. Read a version, then write only if the version hasn't changed.

```sql
SELECT maxBid, version FROM Auction WHERE id = 123;   -- 90, version 5
UPDATE Auction SET maxBid = 100, version = 6
WHERE id = 123 AND version = 5;                         -- 0 rows → retry
```

| | Row-level locking | Serializable | OCC |
|---|---|---|---|
| **Best when** | You know exactly which rows to lock | Complex logic; hard to know what to lock | Conflicts are **rare** |
| **Example** | Auction bids, inventory | Multi-table financial calculations | Profile edits, low-contention updates |
| **Concurrency** | High (blocks only on same rows) | Lower | High |
| **Overhead** | Low (just the locks) | Higher (tracks read/write dependencies) | Low (version column) |
| **Failure mode** | Deadlocks | Serialization failures → retry | Version mismatch → retry |
| **Scales** | Well when conflicts are rare | Less well under heavy concurrency | Badly when conflicts are frequent |

> **Rule of thumb:** prefer row-level locking. Use Serializable only when the transaction is too complex to reason about which locks you need.

## When to use Postgres (and when not to)

**Default to it.** Postgres shines with:
- Complex relationships and strong consistency.
- Rich queries, a mix of structured data and JSONB.
- Built-in full-text and geospatial search.
- Read scaling via replicas, plus mature tooling.

Great fits: e-commerce, financial systems, CMS / social content, analytics (at reasonable scale).

| Look elsewhere when... | Why Postgres struggles | Consider |
|---|---|---|
| **Millions of writes/s** | WAL + index updates = I/O bottleneck; sharding coordination | Cassandra (events), Redis (counters) |
| **Global active-active (multi-region writes)** | Single-primary design; cross-region sync = latency | CockroachDB, Cassandra, DynamoDB global tables |
| **Pure key-value access** | MVCC, WAL, query planner are overhead you don't need | Redis, DynamoDB, Cassandra |

> **"Scalability" alone is not a reason to skip Postgres.** It scales far with good design.

## Cheat sheet

```
Default         → start with Postgres; justify deviating
ACID            → Atomic · Consistent (constraints) · Isolated · Durable (WAL)
Anomalies       → dirty (uncommitted) · non-repeatable (row changed)
                  · phantom (rows added/removed) · serialization (bad combo)
Isolation       → Read Committed (default) < Repeatable Read (no phantoms in PG)
                  < Serializable (retry on conflict); no dirty reads ever (MVCC)
Indexes         → B-tree default; GIN = full-text + JSONB; GiST = PostGIS
                  covering (INCLUDE) · partial (WHERE); each index slows writes
Read numbers    → indexed lookup ~50k/s/core; joins 1k–10k+/s
Write numbers   → ~5k inserts/s/core; 1–2k updates/s; commit gated by WAL flush
Size limits     → >100M rows unwieldy; joins hard >10M; working set must fit RAM
Scale writes    → vertical · batch · queue offload · partition (time) · shard
Sharding        → manual (or Citus); shard on most-queried column (user_id)
Connections     → process per connection → PgBouncer
Replication     → async default (may lose writes) vs sync (latency); hybrid common
Read replicas   → ×N reads; watch replication lag (read-your-writes)
Races           → FOR UPDATE (known rows) · SERIALIZABLE (complex) · OCC (rare conflicts)
Avoid when      → millions writes/s · global multi-writer · pure key-value
```
