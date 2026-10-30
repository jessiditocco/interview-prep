# Data Modeling

Notes from [Hello Interview — System Design: Data Modeling](https://www.hellointerview.com/learn/courses/system-design/lesson/foundations/data-modeling).

> **How deep to go:** The bar is much lower than in a dedicated data modeling interview (common in data engineering loops). You don't need to normalize everything or draw a full schema diagram. Design something **clear, functional, and tied to the requirements**, then move on.

## What is data modeling?

Deciding how your app's data is **structured, stored, and related**:

- What entities exist
- How each one is identified (keys)
- How they connect to each other (relationships)

A "good enough" model sets up the rest of the design: scaling reads and writes, keeping consistency where it matters, and answering growth or audit questions without backtracking. A sloppy one causes pain later.

## Where it shows up in the delivery framework

| Step | What you do |
|---|---|
| **Core Entities** | List the main entities. They usually map 1:1 to tables or collections. |
| **High-Level Design** | Choose the database and sketch a basic schema next to the DB box: key fields, relationships, and notes on indexing or partitioning for the main queries. |

## 1. Pick a database model

Pick the database type **before** designing the schema. It shapes everything that follows.

> **Default to a relational database (Postgres).** Don't show off with exotic databases. Only switch when the requirements clearly call for it. Knowing *when* the others fit still shows you're thinking about trade-offs.

| Model | Shape of data | Consider over SQL when... | Data modeling impact | Examples |
|---|---|---|---|---|
| **Relational (SQL)** | Tables with fixed schemas, foreign keys, ACID | The default. Clear entities and relationships, strong consistency needed. | Normalized tables, joins, constraints | PostgreSQL, MySQL, SQLite |
| **Document** | JSON-like documents, flexible schema | Schema changes often, deeply nested data, records with very different shapes | Embed related data in one document. Denormalize heavily. | MongoDB, Firestore, CouchDB |
| **Key-value** | Value looked up by exact key | Caching, sessions, feature flags, single-ID lookups, very high writes | Very flat. Duplicate data across keys for each access pattern. | Redis, DynamoDB, Memcached |
| **Wide-column** | Rows in column families, grouped by partition key | Huge write volume, time series, logs, IoT, analytics | Design around query patterns. Time is first-class. | Cassandra, HBase |
| **Graph** | Nodes and edges | Almost never in interviews | Traversal-optimized relationships | Neo4j, Amazon Neptune |

### Relational (SQL)

- Rows = entities, columns = attributes. Relationships enforced by foreign keys.
- **Good at complex queries.** e.g. "posts by users I follow, newest first" is a join.
- **Watch out for multi-table joins at scale.** Mentioning heavy reporting-style queries raises performance flags. Consider denormalized views, caching, or precomputed results.
- **ACID** is the right tool when strong consistency is required (no double charges, no overselling inventory).
- **"SQL doesn't scale" is overstated.** Read replicas, sharding, connection pooling, and caching go a long way. Facebook and Airbnb run on relational foundations.

#### What ACID stands for

The guarantees a database gives for **transactions** (a group of reads/writes treated as one unit).

| Letter | Stands for | Meaning | Example |
|---|---|---|---|
| **A** | Atomicity | All or nothing. If any step fails, the whole transaction is rolled back. | Transfer $100: the debit and the credit both happen, or neither does. |
| **C** | Consistency | A transaction moves the DB from one valid state to another. Constraints (FKs, `UNIQUE`, `CHECK`) are never broken. | A balance can't go negative if a `CHECK` forbids it. |
| **I** | Isolation | Concurrent transactions don't see each other's half-finished work. Result is as if they ran one at a time. | Two buyers grabbing the last item can't both succeed. |
| **D** | Durability | Once committed, data survives crashes and power loss. | A confirmed payment is still there after a restart. |

> **ACID "C" ≠ CAP "C".** ACID consistency means "constraints hold." CAP consistency means "every read sees the latest write."

### Document

Posts embedded inside the user document instead of a separate table:

```json
{
  "_id": "507f1f77bcf86cd799439011",
  "username": "john_doe",
  "posts": [
    { "content": "Hello, world!", "created_at": "2024-01-01T10:00:00Z" },
    { "content": "My first post", "created_at": "2024-01-01T10:05:00Z" }
  ]
}
```

- No joins, but updating one post means modifying the whole user document.
- Interviews scope requirements tightly, so "evolving schemas" rarely applies. **Only pick it if the interviewer mentions rapidly changing data structures.**

### Key-value

- Usually used **alongside** SQL, not instead of it. SQL is the source of truth, with a Redis cache in front for hot data.
- The cache can hold a flattened document shaped for a specific query.

```
Server ── 1. check cache ──> Key-Value Cache (flattened, per query pattern)
   │
   └──── 2. on miss ───────> Postgres (source of truth)
```

### Wide-column

- New post = new row keyed by `(user_id, timestamp)`.
- Rows with the same partition key (`user_id`) are stored together. Writes are fast appends, and reads scan a contiguous range.

```
Row key   column family: posts
User 1    posts:t2025-09-01 "Hello world!"   posts:t2025-09-03 "My first post"
User 2    posts:t2025-07-03 "Another post"
```

### Graph

- **A common interview mistake.** Sounds sophisticated, adds needless complexity.
- Even Facebook models its social graph in MySQL. LinkedIn and Twitter use SQL for core relationship data.

## 2. Start with requirements

Three factors drive the schema. You likely already found them in requirements and API design.

| Factor | Question | Example |
|---|---|---|
| **Data volume** | Where can the data physically live? | Millions of users may mean users and posts live in separate stores, each with its own schema. |
| **Access patterns** *(most important)* | What queries does each endpoint need? | "Recent posts by followed users" → denormalized data or careful indexes. |
| **Consistency** | How tightly coupled must the data be? | Payments need ACID in one DB. A like count can be eventually consistent and live elsewhere. |

> **Tie choices back to these out loud.** e.g. *"Feeds must load fast and likes can be eventually consistent, so I'll denormalize like counts onto the posts table."*

Everything below (keys, relationships, indexes, normalization, sharding) is a tool for these three factors.

## 3. Entities, keys & relationships

Map each entity to a table with a clear identifier.

```
users:    id (PK), username, email
posts:    id (PK), user_id (FK -> users.id), content, created_at
comments: id (PK), post_id (FK -> posts.id), user_id (FK -> users.id), content
likes:    user_id (FK -> users.id), post_id (FK -> posts.id)
```

### Primary keys

- Use **system-generated IDs** (`user_id`, `post_id`), not business data like email. They stay stable when business rules change.
- In the interview, pick one and say why: *"post_id is the primary key so comments and likes can reference it."*

### Relationships

| Type | Example | Note |
|---|---|---|
| **One-to-many (1:N)** | User → posts, post → comments | Most common |
| **Many-to-many (N:M)** | Users like posts | Join table (e.g. `likes`) |
| **One-to-one (1:1)** | Rare | Often a sign the tables should merge |

### Foreign keys & constraints

- **Foreign keys** enforce referential integrity (no posts pointing at a missing user). In SQL the DB enforces them. In NoSQL the app does.
- **Trade-off:** the DB validates every insert/update. At very large scale some companies drop FKs and enforce integrity in the app. Mentioning this shows you know the trade-off.
- **Constraints** like `NOT NULL`, `UNIQUE`, and `CHECK` protect data quality (unique emails, positive prices) at the cost of some write overhead.
- Use domain names (`users`, `tweets`, `follows`), not abstract "entities".

## 4. Indexing for access patterns

An index lets the DB find rows without scanning every one, like a book's index.

Indexes should support your **most important queries**:

| Index | Supports |
|---|---|
| `posts.user_id` | All posts by a user |
| `posts.created_at` | Recent posts, chronologically |
| `(user_id, created_at)` composite | A user's recent posts |

> **Connect indexes to endpoints.** *"`GET /users/{id}/posts` needs an index on `posts.user_id`."*

## 5. Normalization vs. denormalization

**Normalized:** each fact is stored in exactly one place.

```
users:  id | username | email
        1  | john_doe | john@example.com

posts:  id | user_id | content       | created_at
        1  | 1       | Hello, world! | 2024-01-01 10:00
        2  | 1       | My first post | 2024-01-01 10:05
```

**Denormalized:** user data is copied onto every post.

```
posts:  id | user_id | username | email            | content
        1  | 1       | john_doe | john@example.com | Hello, world!
        2  | 1       | john_doe | john@example.com | My first post
```

If the user changes their username, every post must be updated. Miss one and the data is inconsistent.

> **Start normalized. Denormalize only when needed.** Consistency bugs are harder to fix than the performance problems you're avoiding.

When denormalizing can make sense:

- **Analytics / reporting** on data that rarely changes
- **Event logs / audit trails** that capture a point-in-time snapshot
- **Read-heavy systems** like search, where speed beats consistency

Often better: keep the source of truth normalized and put a **cache with a denormalized view** (precomputed joins, aggregates) in front.

## 6. Scaling & sharding

When data outgrows one machine, shard it. Keep related data together.

```
            Server
         /    |    \
   Shard 1  Shard 2  Shard 3
   0–10k   10k–20k  20k–30k
```

| Rule | Why |
|---|---|
| **Shard by the main access pattern** | Mostly query "posts by user"? Shard by `user_id` so a user's posts live together. |
| **Be careful with time-range sharding** | All new writes hit the latest shard, creating a **hot shard**. Better for archival/analytics. |
| **Avoid cross-shard queries** | A feed across many followed users sharded by `user_id` means querying many shards and merging. Slow and complex. |

> **The shard key is often permanent** and affects every query. Choose it carefully.

## Interview checklist

Outline core entities early. Then, when you add the database in the high-level design:

1. **Choose the database type** (default: Postgres).
2. **List the columns** each entity needs to satisfy the functional requirements.
3. **Mark primary and foreign keys** for each relationship.
4. **Mark indexes** needed by the main queries (if any).
5. **Decide whether to denormalize** for performance.
6. **Decide whether to shard.** If yes, pick a shard key that matches the main access pattern.

Final whiteboard should look roughly like:

```
┌──────────────┐
│   Database   │   Users                 Posts                   Comments
│  (Postgres)  │   - userId (pk)         - postId (pk)           - commentId (pk)
└──────────────┘   - name                - userId (fk, index)    - postId (fk, index)
                   - email (unique)      - content               - userId (fk, index)
                   - createdAt           - mediaUrls             - content
                                         - createdAt (index)     - createdAt (index)
```

## Cheat sheet

| Remember | |
|---|---|
| Bar | Clear, functional, tied to requirements. Not a full schema. |
| Default DB | Postgres. Switch only if requirements clearly demand it. |
| ACID | Atomicity, Consistency, Isolation, Durability |
| Document DB | Only for rapidly changing schemas |
| Key-value | Cache next to SQL, not a replacement |
| Wide-column | Massive writes, time series, logs |
| Graph | Almost never |
| Drivers | Data volume, **access patterns**, consistency |
| Keys | System-generated IDs, not business data |
| FKs | Integrity vs. write overhead |
| Indexes | Tie each one to an endpoint |
| Normalization | Start normalized. Denormalize in a cache if needed. |
| Sharding | Shard by main access pattern. Avoid hot shards and cross-shard queries. |
