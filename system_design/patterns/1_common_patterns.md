# Common Patterns

Notes from Hello Interview — Part 2: The Patterns — Common Patterns.

> **Why it matters:** Interviews are time-boxed. If you **recognize the pattern** a design needs, you can fall back on best practices and known failure modes instead of reinventing them. Spotting patterns is a big part of what separates senior from junior candidates.

Patterns aren't mutually exclusive. Most systems combine several.

## At a glance

| Pattern | Use when | Key tech |
|---|---|---|
| **Pushing realtime updates** | Chat, notifications, live dashboards | Polling → SSE / WebSockets; Pub/Sub; stateful servers |
| **Managing long-running tasks** | Work takes more than a few seconds (encoding, reports, bulk ops) | Job queue + worker pool |
| **Dealing with contention** | Many users fighting over one resource (last ticket, auction bid) | Transactions, locks, OCC, distributed locks |
| **Scaling reads** | Read traffic is the bottleneck (usually first) | Indexes, denormalization, read replicas, cache, CDN |
| **Scaling writes** | A single DB can't keep up with writes | Sharding, partitioning, batching, queues, load shedding |
| **Handling large blobs** | Videos, images, documents | Presigned URLs, blob storage (S3), CDN |
| **Multi-step processes** | Workflows across services that must survive failures | Workflow engines (Temporal, Step Functions), event sourcing |
| **Proximity-based services** | Search by location (Uber, Gopuff) | Geospatial indexes (PostGIS, Redis geo, Elasticsearch) |

## 1. Pushing realtime updates

Synchronous APIs just return a response. Chat, notifications, and live dashboards need the server to **push** updates as they happen.

Two decisions:

```
Step 1: How do updates reach the client?      Client <──updates── Server
Step 2: How does the server learn about them?  Server <──trigger── ???
```

| Decision | Options |
|---|---|
| **Client protocol** | HTTP polling (simplest) → Server-Sent Events (SSE) → WebSockets |
| **Server side** | **Pub/Sub** to decouple publishers and subscribers (WhatsApp) · **stateful servers** on a consistent hash ring for heavier processing (Google Docs) |

- **Start with HTTP polling** until it stops meeting your needs. Then consider SSE or WebSockets.
- SSE and WebSockets are purpose-built but the infrastructure is tricky to get right.
- See: [Networking Essentials](../03_networking_essentials.md), [Consistent Hashing](../09_consistent_hashing.md).

## 2. Managing long-running tasks

Split slow work into an **instant acknowledgment** plus **background processing**.

```
Client ──HTTP──> Server ──add job──> Database (job status)
                   │
                   ├── respond immediately with job ID
                   ▼
               Job Queue ──pull──> Workers ──update status──> Database
```

1. Web server validates the request, pushes a job to a queue (Redis, Kafka), returns a **job ID in milliseconds**.
2. Workers pull jobs and do the work.
3. Client checks the job status (or gets a realtime update).

| Benefit | Why |
|---|---|
| Fast response | User isn't waiting on the work |
| Independent scaling | Scale web servers and workers separately |
| Fault isolation | Worker crashes don't take down the API |

**You must handle:** job status tracking, retries, and failures. Use **dead letter queues** for poison messages (jobs that keep failing).

> ⚠️ **Don't queue by reflex.** For **short-running** jobs, returning the result synchronously is simpler, gives clearer back-pressure, and a better user experience.

## 3. Dealing with contention

Multiple users hit the same resource at the same time → race conditions.

```
Time ─────────────────────────────────────────────>
Alice:  reads 1 seat available ── pays ── decrements seat count to 0
Bob:    reads 1 seat available ── pays ── decrements seat count to -1  ✗ oversold
```

| Approach | Level |
|---|---|
| Atomic operations / transactions | Single database |
| Pessimistic locking (lock first, e.g. `SELECT ... FOR UPDATE`) | Single database |
| Optimistic concurrency control (check version on write) | Single database |
| Distributed locks | Across services |
| Two-phase commit (2PC) | Across databases |
| Queue-based serialization | Process requests one at a time |

- Trade-off: **performance vs consistency**, and **simple DB solutions vs complex distributed coordination**.
- **Start with a single-database solution.** Only go distributed when you must.

> **Databases are built to solve contention.** Splitting data across multiple databases means taking on all those problems yourself. Interviewers will probe whether you understand what you're giving up.

## 4. Scaling reads

Read traffic grows much faster than write traffic and is usually the **first bottleneck**.

- Read:write ratio starts around **10:1** and often reaches **100:1+**.
- Example: opening Instagram triggers hundreds of queries (photos, users, likes). You might post once a day.

**Natural progression:**

```
1. Optimize the DB      → indexes, denormalization
2. Scale horizontally   → read replicas
3. Add external caching → Redis, CDN
```

```
Client ──> Server ──1. check cache──> Cache
              │
              └──2. on miss──> Database
```

**Watch out for:**
- **Cache invalidation** — keeping cached data fresh.
- **Replication lag** — replicas can serve stale data.
- **Hot keys** — millions of users requesting the same popular item.

See: [Caching](../07_caching.md), [Database Indexing](../06_database_indexing.md).

## 5. Scaling writes

When writes outgrow a single database or storage system.

| Strategy | What it does |
|---|---|
| **Horizontal sharding** | Spread rows across servers by a partition key |
| **Vertical partitioning** | Put different kinds of data in different stores |
| **Write queues** | Buffer temporary spikes |
| **Load shedding** | Drop or defer less important writes during overload |
| **Batching** | Group writes to cut per-operation overhead |

**Choosing a partition key:** spread load evenly while keeping related data together.

```
Bad key: Country                    Good key: hash(userId)
┌─────────────┐ ← overloaded        ┌──────────┐ ┌──────────┐ ┌──────────┐
│   China     │                     │ users    │ │ users    │ │ users    │
├─────────────┤                     │ 1xx–2xx  │ │ 3xx–4xx  │ │ 5xx–6xx  │
│ New Zealand │ ← nearly idle       └──────────┘ └──────────┘ └──────────┘
└─────────────┘                        even load across shards
```

See: [Sharding](../08_sharding.md). Check the numbers first: one DB handles ~10–20k writes/sec ([Numbers Crash Course](../11_numbers_crash_course.md)).

## 6. Handling large blobs

Don't route gigabytes through your app servers. Let clients talk **directly to blob storage**.

```
Client ──1. request presigned URL──> API Gateway ──> Server
                                                       │ creates presigned URL
Client <──────────── presigned URL ────────────────────┘
Client ──2. PUT file directly (transfer 2 GB just once)──> Blob Storage (S3)
```

- **Uploads:** server generates a temporary, scoped **presigned URL**; client uploads straight to S3.
- **Downloads:** served from a **CDN** with signed URLs for access control.
- **Benefits:** servers aren't a bottleneck; resumable uploads; progress tracking; global distribution.

**Challenges:**
- Keeping **DB metadata in sync** with blob storage → use storage **event notifications**.
- Handling failed or partial uploads.
- Managing the **lifecycle** of large files.

## 7. Multi-step processes

Workflows like order fulfillment, onboarding, or payments span multiple services and must survive failures, retries, and external dependencies.

```
Client ──> API Server ──write order──> Order Event Store
                                       (topics: Order, Payment, Inventory, Shipping)
                                          │
              ┌────────────┬──────────────┼─────────────┬───────────┐
              ▼            ▼              ▼             ▼           ▼
          Payment     Inventory      Shipping        Email     Payment Service
          Workers      Workers        Workers       Workers    ──webhook──> back
```

| Approach | Complexity |
|---|---|
| Single-server orchestration | Simplest |
| **Event sourcing** — each step emits events that trigger the next | Distributed |
| **Workflow engines / durable execution** (Temporal, AWS Step Functions) | Handles state, retries, and failure recovery for you |

**Key idea:** move from scattered state and manual error handling to **declarative workflows** where the system guarantees exactly-once execution and keeps a full audit trail.

## 8. Proximity-based services

Search for things near a location (Design Uber, Design Gopuff).

- Use a **geospatial index**: PostgreSQL + PostGIS, Redis geospatial types, or Elasticsearch geo-queries.
- Divide the map into **regions** and index entities within them, so queries skip huge areas with nothing relevant.
- Users usually search **locally**, not globally.

> **Only index when it's worth it.** Geospatial indexes pay off at hundreds of thousands to millions of items. For ~1,000 items, just scan them all.

## Pattern selection

Patterns combine. Example — **video platform:**

| Need | Pattern |
|---|---|
| Upload videos | Handling large blobs |
| Transcode videos | Managing long-running tasks |
| Show progress | Pushing realtime updates |
| Coordinate the whole flow | Multi-step processes |

- **Start simple** (polling, single-server orchestration). Add complexity only when a requirement demands it.
- **Name patterns proactively** in the interview. It shows architectural maturity and keeps you focused on the interesting parts.

## Cheat sheet

```
Realtime updates   → start with polling; SSE/WebSockets later; Pub/Sub or stateful servers
Long-running tasks → ack + job ID fast, queue + workers, retries, DLQ; skip for short jobs
Contention         → single-DB transactions/locks/OCC first; distributed locks/2PC last
Scaling reads      → indexes → read replicas → cache/CDN; watch invalidation, lag, hot keys
Scaling writes     → shard on an even key, partition, batch, queue spikes, shed load
Large blobs        → presigned URLs direct to S3, CDN for downloads, sync metadata via events
Multi-step         → event sourcing or workflow engine (Temporal, Step Functions)
Proximity          → geospatial index (PostGIS, Redis geo); scan if only ~1k items
Golden rule        → start simple, add complexity only when requirements demand it
```
