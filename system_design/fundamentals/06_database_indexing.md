# Database Indexing

Notes from [Hello Interview — System Design: Database Indexing](https://www.hellointerview.com/learn/courses/system-design/lesson/foundations/db-indexing).

> **How deep to go:** Indexing is a bigger focus in **infra-style** interviews. Full-stack and product roles mostly need to know **when and why** to add an index. Mid-level: basic strategies expected. Staff: know the index types and their trade-offs.

## Why indexes?

Without an index, finding a user by email in a table with millions of rows means checking **every row** (a full table scan). That's like searching every book in a library for one novel.

An **index** is a separate data structure built for searching. It points the database straight at the rows it needs.

## How indexes work

### Storage basics

- Table data lives on disk, usually in a **heap file**: rows in no particular order, like a notebook written top to bottom.
- Data is read from disk into RAM in **pages**. Every query needs pages loaded into memory.
- **No index:** load every page and check it. Millions of pages = millions of slow disk reads.
- **With index:** follow a structured path to just the pages that hold the target rows, like using a table of contents.

> **Random access is still slower than sequential, even on SSDs.** The gap is smaller than on HDDs, but it's real. (Storage internals rarely come up unless it's a database-internals role.)

### Cost

| Cost | Why |
|---|---|
| **Disk space** | Each index takes extra space, sometimes nearly as much as the table. |
| **Slower writes** | Every insert/update must also update **every index** on the table. |

When indexes can hurt more than help:

- **Write-heavy, rarely read tables**, like a log table that's constantly inserted into and seldom queried.
- **Small tables** (a few hundred rows). A sequential scan can beat traversing an index.

Memory impact is often overstated. Buffer pools handle it well. Still, avoid indexes that don't earn their keep.

## Types of indexes

| Index | Best for | Weak at | Used by |
|---|---|---|---|
| **B-tree** | The default. Equality **and** range queries, `ORDER BY` | Very high write volume | PostgreSQL, MySQL, MongoDB |
| **LSM tree** | Write-heavy workloads (metrics, logs, IoT) | Reads (may check many files) | Cassandra, RocksDB, DynamoDB (likely) |
| **Hash** | Exact-match lookups, in memory | Range queries, sorting | Redis, MySQL MEMORY engine |
| **Geospatial** | "Find things near me" | Non-location data | PostGIS, Redis GEO |
| **Inverted** | Full-text search | Storage/update overhead | Elasticsearch, Lucene |

### B-tree indexes

A **self-balancing tree** that keeps data sorted. Unlike a binary tree, each node has **many children** (often hundreds).

```
                 [ 20 | 50 | 90 ]
               /     |      |     \
     [5 8 10]   [35]   [55 67]   [91 100 102]
```

Rules:

- All leaves are at the **same depth**.
- Each node holds between m/2 and m keys (m = the tree's order).
- A node with k keys has k+1 children.
- Keys in a node are sorted.

**Why it fits disks:** each node is sized to **one disk page** (~8 KB). Finding `id = 350` might take only **2–3 page reads**: root → internal → leaf.

Real-world:

- **PostgreSQL** uses B-trees for primary keys, unique constraints, and most indexes. This table gets two B-trees automatically:

  ```sql
  CREATE TABLE users (
      id SERIAL PRIMARY KEY,
      email VARCHAR(255) UNIQUE
  );
  ```

- **MongoDB** uses B+ trees (all data in the leaves): `db.users.createIndex({ "email": 1 })`.
- **DynamoDB** keeps items in sort-key order within a partition (for range queries), but is believed to use LSM-style storage underneath.

Why B-trees are the default:

- Sorted order → fast **range queries** and `ORDER BY`
- Self-balancing → **predictable** performance as data grows
- Node = disk page → **minimal disk I/O**
- Handle **equality** (`email = 'x'`) and **range** (`age > 25`) equally well

> **In an interview, B-tree is a safe bet** when you need to pick an index.

### LSM trees (Log-Structured Merge trees)

Built for **huge write volumes** (e.g. a DataDog-style system ingesting millions of metrics per second).

**The problem with B-trees here:** each write = find the leaf page, read it, update it, write it back. At ~100k writes/sec those random disk seeks become the bottleneck.

**Key difference:** a B-tree index is a separate structure on any column. An LSM tree **is the table's storage format**, sorted by primary key. Primary-key lookups are fast. Secondary indexes need extra structures (Cassandra, DynamoDB GSIs/LSIs).

**How a write works:** batch in memory, flush to disk sequentially. Many small random writes become a few big sequential ones.

```
Incoming write
     │
     ├──> WAL (disk, sequential append, for durability)
     │
     └──> Memtable (RAM, sorted)
              │ full? flush
              ▼
          SSTable (disk, immutable, sorted)
              │ many SSTables? 
              ▼
          Compaction (merge files, drop duplicates & deletes)
```

| Step | What happens |
|---|---|
| 1. **Memtable** | Write goes to a sorted in-memory structure (red-black tree or skip list). Very fast. |
| 2. **Write-ahead log (WAL)** | Write is also appended to a log on disk so it survives a crash. |
| 3. **Flush to SSTable** | When the memtable fills (a few MB), it's written to disk as an immutable **Sorted String Table** in one sequential write. |
| 4. **Compaction** | A background process merges SSTables, removing duplicates and deleted entries. |

**The cost: slower reads.** A lookup may check:

1. The current memtable
2. Memtables waiting to be flushed
3. Every SSTable on disk, newest first

Read optimizations:

| Optimization | How it helps |
|---|---|
| **Bloom filters** | Per SSTable. Quickly says a key is **definitely not** there, so you skip that file. "Maybe" still requires a check. |
| **Sparse indexes** | Each SSTable tracks key ranges per block. Looking for 500 in a 1000–2000 file? Skip it. |
| **Compaction strategy** | **Size-tiered:** fewer rewrites, more files to check. **Leveled:** fewer files, more rewrites. |

> **Interview takeaway:** LSM trees trade read speed for write speed. Writes far outnumber reads (metrics, audit logs, IoT)? → LSM. User-facing app with many queries per page load? → B-tree.

Real-world: **Cassandra** (Netflix viewing events), **RocksDB** (Facebook's storage engine), **DynamoDB** (generally understood to be LSM-style).

### Hash indexes

A **persistent hashmap**: value → row location. O(1) exact-match lookups.

```
buckets[hash("alice@example.com")] -> [ptr to page 1]
buckets[hash("bob@example.com")]   -> [ptr to page 2]
```

- Collisions: multiple entries per bucket, with **chaining** to overflow pages (as in PostgreSQL).
- **Useless for ranges and sorting**, because similar values are scattered across buckets on purpose.
- **Rare in practice.** PostgreSQL supports them but doesn't default to them. B-trees are nearly as fast for equality and also handle ranges.
- **Shine in memory:** Redis uses hash tables as its core structure. MySQL's MEMORY engine defaulted to hash indexes.

Consider a hash index only when:

- You need the **fastest possible exact matches**
- You'll **never** need ranges or sorting
- You have plenty of memory (they're often bigger than B-trees)

> **Don't overemphasize hash indexes in an interview.** *"Hash indexes solve a problem we rarely have."* — Bruce Momjian

### Geospatial indexes

Specialized in practice, but **popular in interviews** (Uber, Yelp, Find My Friends).

**The problem:** "restaurants within 5 miles" with B-tree indexes on `latitude` and `longitude` separately:

```sql
CREATE INDEX idx_lat ON restaurants(latitude);
CREATE INDEX idx_lng ON restaurants(longitude);
```

- **Use the latitude index:** you get a strip around the **whole globe**, then check longitude row by row.
- **Intersect both indexes:** you merge two huge result sets into a **rectangle** much bigger than your circle, then still filter.

Two 1D indexes can't solve a 2D problem. Spatial indexes group points by actual **proximity**.

| Approach | Idea | Pros | Cons |
|---|---|---|---|
| **Geohash** | Turn (lat, lng) into a string. Nearby places share a prefix. | Simple. Works on a **regular B-tree**. | Neighbors across a cell boundary may not share a prefix. |
| **Quadtree** | Recursively split space into 4 quadrants when a cell has too many points. | Adaptive: dense areas get finer cells. | Needs a custom tree. Rare in production DBs. |
| **R-tree** | Group nearby objects in flexible, **overlapping rectangles**. | Production default (PostGIS, MySQL). Handles points **and** shapes. | Overlaps can mean searching several branches. |

#### Geohash

Split the world into a grid, then split each cell again, and so on. Each level adds a character (base32).

```
"9q8y"    -> San Francisco
"9q8yy"   -> Mission District
"9q8yyk"  -> a city block
```

- Index the string with a normal B-tree: `CREATE INDEX idx_geohash ON restaurants(geohash);`
- Nearby search = **prefix range scan**. For a radius, also scan the **adjacent cells** in case the area crosses a boundary.
- Redis GEO uses geohash under the hood:

  ```
  GEOADD restaurants -122.4194 37.7749 "Restaurant A"
  GEOSEARCH restaurants FROMLONLAT -122.4194 37.7749 BYRADIUS 5 mi
  ```

#### Quadtree

- Start with one square. If it holds more than a threshold of points (often 4–8), split into 4. Repeat.
- Search: walk down to the target quadrant, check neighbors, move up/down levels to widen/narrow.
- Rare in DBs today, but its ideas shaped R-trees and map tiling (e.g. Google Maps zoom levels).

#### R-tree

- Rectangles **adapt to where the data clusters** instead of a fixed grid.
- Search: big rectangle (the city) → smaller overlapping rectangles → individual points.
- One index can hold restaurant points, delivery-zone polygons, and roads.

> **Sample interview answer:** *"B-trees treat latitude and longitude as independent, so they're bad at proximity. Geohash converts 2D coordinates into a 1D string that preserves proximity, so a regular B-tree can do prefix scans. Tree-based approaches like R-trees are more flexible, grouping nearby objects into a hierarchy of overlapping bounding boxes."*
>
> If you learn only one, learn **geohash**.

### Inverted indexes

For **full-text search**. A B-tree can't help with:

```sql
SELECT * FROM posts WHERE content LIKE '%database%';
```

A B-tree only helps with prefix matches (`'database%'`). A match **anywhere** means scanning every character of every post.

**The fix:** flip the mapping. Instead of document → words, store **word → documents**, like a textbook's index.

```
doc1: "B-trees are fast and reliable"
doc2: "Hash tables are fast but limited"
doc3: "B-trees handle range queries well"

b-trees  -> [doc1, doc3]
fast     -> [doc1, doc2]
reliable -> [doc1]
hash     -> [doc2]
range    -> [doc3]
...
```

**Text analysis pipeline** (e.g. Elasticsearch) before indexing:

- **Tokenize** into words/subwords
- **Lowercase**
- Remove **stop words** ("the", "and")
- **Stem** to root forms

So "Databases" matches "database", "DATABASE", "database's".

Features built on top: term frequency, **relevance scoring**, **fuzzy matching** ("databas"), **phrase queries**.

Used in GitHub code search, Slack message search, docs search.

**Trade-offs:** large storage overhead. Changing a document means updating the entry for **every term** in it.

## Index optimization patterns

### Composite indexes

**One index over multiple columns**, in a specific order. The most common optimization in practice.

Feed query:

```sql
SELECT * FROM posts
WHERE user_id = 123
AND created_at > '2024-01-01'
ORDER BY created_at DESC;
```

| Option | What the DB does |
|---|---|
| Two indexes: `(user_id)` and `(created_at)` | Find user's posts, find posts after the date, **intersect**, then **sort**. |
| **Composite** `(user_id, created_at)` | Jump to `user_id = 123`, scan in order. **Filter and sort in one pass.** |

```sql
CREATE INDEX idx_user_time ON posts(user_id, created_at);
```

Keys are tuples sorted by the first column, then the second:

```
(101, 2024-01-01)
(101, 2024-01-02)
(119, 2024-01-01)
(123, 2024-01-02)  <─┐ jump here, scan forward
(123, 2024-01-03)  <─┘ already sorted by created_at
(125, 2024-01-01)
```

#### Column order matters

- The index only helps queries that use a **prefix** of its columns. `(user_id, created_at)` helps `WHERE user_id = ...` but **not** `WHERE created_at > ...` alone.
- Rule of thumb: **most selective → least selective**. But query patterns can win. If you often sort by a column, include it to avoid a sort step.

Common interview examples:

| Use case | Composite index |
|---|---|
| Order history | `(customer_id, order_date)` |
| Event processing | `(status, priority, created_at)` |
| Activity feed | `(user_id, type, timestamp)` |

### Covering indexes

An index that holds **every column the query needs**, so the DB never reads the main table.

```sql
-- Regular: finds rows, then fetches each table page to get likes
CREATE INDEX idx_user_time ON posts(user_id, created_at);

-- Covering: likes is stored in the index itself
CREATE INDEX idx_user_time_likes ON posts(user_id, created_at) INCLUDE (likes);
```

- **Benefit:** skips per-row table lookups. Good for read-heavy features (feeds, leaderboards) that need a few columns from a big table.
- **Cost:** bigger index, more maintenance.
- **Today it's a niche optimization.** Query optimizers are good with regular indexes. In an interview, reach for it only with a clear reason. **When in doubt, keep it simple.**

## Choosing an index

```
Need efficient data access?
 └─ Table > ~10k rows?
     ├─ No  → full table scan is fine
     └─ Yes → what kind of data?
          ├─ Full-text search        → Inverted index
          ├─ Location data           → Geospatial index
          ├─ In-memory exact matches → Hash index
          └─ Everything else         → B-tree
                ├─ Multiple columns queried together? → consider composite
                └─ Heavy reads on a few columns?      → consider covering
```

## Interview takeaways

1. **Know when you need an index and on which columns.** Look at query patterns: what do you filter and sort on?
2. **Default to B-trees.** They handle exact matches and ranges, and are every DB's default.
3. **Exception: spatial data** → geospatial index. Know geohash, and how it compares to tree-based approaches.
4. **Exception: full-text search** → inverted index. Know the keyword → documents mapping.

## Cheat sheet

| Remember | |
|---|---|
| Why index | Avoid full table scans. Read fewer disk pages. |
| Cost | Disk space + slower writes (every index updates on every write) |
| Skip indexes | Write-heavy/rarely read tables, tiny tables |
| B-tree | Default. Sorted, balanced, node = disk page, equality + range |
| LSM tree | Write-heavy. Memtable + WAL → SSTables → compaction. Slower reads (bloom filters help). |
| Hash | O(1) exact match, no ranges. Mostly in-memory (Redis). Rarely the answer. |
| Geospatial | Geohash (string prefix on B-tree), quadtree (4-way splits), R-tree (overlapping rectangles, production default) |
| Inverted | Word → documents. Full-text search (Elasticsearch). |
| Composite | Multi-column, **order matters**, only prefixes help. Filters + sorts in one pass. |
| Covering | Index includes all queried columns. Niche; needs a clear reason. |
