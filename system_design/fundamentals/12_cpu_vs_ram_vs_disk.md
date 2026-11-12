# CPU vs RAM vs Disk

> **Why it matters:** Every design choice (cache it? shard it? add servers? use a queue?) comes down to which of these three runs out first. If you know what each one is good at and how fast it is, you can name the bottleneck and pick the right fix.

## The kitchen analogy

| Part | Kitchen | Job |
|---|---|---|
| **CPU** | The chef | Does the work: runs code, computes, compares, encrypts |
| **RAM** | The countertop | Small, very fast workspace for what you're using **right now** |
| **Disk** | The pantry / fridge | Huge, slower, **keeps things when the power's off** |

The chef can only cook what's on the counter. Going to the pantry is slow, so you keep hot ingredients on the counter (that's **caching**).

## At a glance

| | CPU | RAM | Disk (SSD / HDD) |
|---|---|---|---|
| What it does | Executes instructions | Holds working data | Stores data persistently |
| Survives restart? | — | **No** (volatile) | **Yes** (durable) |
| Access latency | ~1 ns (L1 cache) | ~100 ns | SSD ~100 µs · HDD ~10 ms |
| Size per server (2026) | Up to ~128+ vCPUs | 512 GB typical, up to TBs | SSD tens of TB · HDD hundreds of TB |
| Cost per GB | — | High | SSD low · HDD very low |
| Measured in | Cores, GHz, utilization % | GB | GB/TB, IOPS, MB/s |
| Runs out → | Slow responses, high CPU % | Swapping, OOM kills, evictions | High I/O wait, slow queries, full disk |

## The memory hierarchy

Faster is smaller and pricier. Each step down is roughly **10–1000× slower**.

```
          ┌──────────┐
          │ CPU regs │  < 1 ns        bytes
          ├──────────┤
          │ L1/L2/L3 │  1–40 ns       KB – MB      (on the CPU chip)
          ├──────────┤
          │   RAM    │  ~100 ns       GB – TB
          ├──────────┤
          │   SSD    │  ~100 µs       TB
          ├──────────┤
          │   HDD    │  ~10 ms        10s–100s TB
          ├──────────┤
          │ Network  │  0.5 ms (same AZ) – 150 ms (cross-region)
          └──────────┘
   fast, small, $$$  ─────────────>  slow, big, $
```

### Scale it to human time

If one CPU cycle (~0.3 ns) took **1 second**:

| Operation | Real | Human scale |
|---|---|---|
| CPU cycle | 0.3 ns | 1 second |
| L1 cache hit | 1 ns | 3 seconds |
| RAM access | 100 ns | ~5 minutes |
| SSD random read | 100 µs | ~4 days |
| Same-AZ network round trip | 500 µs | ~3 weeks |
| HDD seek | 10 ms | ~1 year |
| Cross-region round trip | 150 ms | ~15 years |

> **Takeaway:** RAM is ~**1,000× faster** than SSD. That gap is the whole reason caches exist.

## CPU

- Runs your code: parsing JSON, business logic, hashing, compression, encryption (TLS), serialization, sorting.
- **Cores** = how many things it can do at once. **Clock speed** = how fast each one goes.
- Modern servers have many cores, so **parallelism** (more threads/processes/servers) is usually how you scale CPU work.

**CPU-bound work:** video transcoding, image resizing, ML inference, encryption, heavy computation, big JSON serialization.

**Fixes:**
- Scale **horizontally** — add stateless app servers behind a load balancer.
- Move heavy work **async** to a queue + worker pool.
- Cache computed results so you don't redo them.
- Use a better algorithm (Big O still matters).
- Specialized hardware (GPUs for ML/video).

## RAM (memory)

- Fast, **volatile** working space. Lose power → lose everything in it.
- Holds: running processes, in-process caches, DB buffer pool (hot pages), Redis data.
- Random access is cheap — reading byte 0 or byte 1,000,000,000 costs about the same.

**Memory-bound signs:** OS starts **swapping** to disk (huge slowdown), **OOM** (out of memory) kills, cache eviction rate climbing, DB buffer pool hit rate dropping.

**Fixes:**
- Bigger instance (servers with hundreds of GB to TBs of RAM are normal now).
- Shard data across machines (e.g. Redis cluster).
- Eviction policy (LRU) + TTLs — only keep hot data.
- Store less: smaller objects, compression, don't load whole datasets.

> A DB with its **working set** (hot data) in RAM is fast even if the full dataset is on disk. This is why "add RAM" often fixes a slow database.

## Disk (storage)

- Persistent. Survives restarts and crashes. This is where your **source of truth** lives.
- **SSD:** no moving parts, fast random access. Default for databases.
- **HDD:** spinning platter + moving head, slow random access, very cheap. Fine for big sequential workloads (backups, logs, cold archives).
- **Object storage (S3):** effectively unlimited, accessed over the network, for blobs (images, video, backups).

### Sequential vs random I/O

| | Sequential | Random |
|---|---|---|
| Pattern | Read/write one block after another | Jump around |
| HDD | Decent (~100s MB/s) | **Terrible** (head must seek) |
| SSD | Very fast (GB/s) | Fast, but still slower than sequential |
| Examples | Append-only logs, Kafka, WAL, video streaming | B-tree index lookups, random row fetches |

> Kafka and write-ahead logs (WAL) are fast because they **only append**. Sequential writes are the cheapest way to make data durable.

**Disk-bound (I/O-bound) signs:** high I/O wait, slow queries on large scans, high IOPS, disk filling up.

**Fixes:**
- **Indexes** — turn a full scan into a few page reads.
- Cache hot data in RAM (Redis, DB buffer pool).
- Read replicas to spread read I/O.
- Shard to spread data and write I/O.
- Batch writes / append-only designs.
- Move blobs to object storage and serve them through a CDN.

## Which one is my bottleneck?

| Symptom | Likely bottleneck | First move |
|---|---|---|
| CPU pegged near 100%, RAM/disk fine | **CPU** | Add app servers, offload to workers |
| Swapping, OOM kills, cache misses rising | **RAM** | Bigger instance, shard cache, evict smarter |
| High I/O wait, slow queries, CPU mostly idle | **Disk** | Index, cache in RAM, replicas |
| Everything low but requests slow | **Network / waiting on others** | Fewer round trips, co-locate, async |

> Most web apps are **I/O-bound** (waiting on the DB or network), not CPU-bound. That's why caching and indexing are usually the first answer.

## How this shows up in system design

| Component | Main resource it leans on |
|---|---|
| Stateless app servers | **CPU** — scale horizontally |
| Redis / Memcached | **RAM** — everything in memory, sub-ms reads |
| Postgres / MySQL | **Disk** for durability + **RAM** for the buffer pool |
| Kafka | **Disk** (sequential appends) + page cache in RAM |
| S3 / blob storage | **Disk** (cheap, huge, over the network) |
| CDN | **RAM + SSD** at the edge, near users |
| Video transcoding / ML workers | **CPU / GPU** |

### Common trade-offs

- **Speed vs durability:** RAM is fast but forgets on crash. Redis adds snapshots/AOF to disk; databases write a WAL to disk before confirming a write.
- **Speed vs cost:** RAM costs much more per GB than SSD, and SSD more than HDD. Put **hot** data in RAM, **warm** on SSD, **cold** on HDD/S3.
- **Compute vs storage:** precompute and store results (denormalize, materialized views) to save CPU on reads, at the cost of more disk.

## Interview tips

- Name the bottleneck before proposing a fix: *"This is read-heavy and I/O-bound, so I'll cache hot items in Redis."*
- Don't forget **durability**: anything only in RAM can be lost. Say how you persist it.
- Use modern numbers: one server can have hundreds of GB of RAM and tens of TB of SSD. Don't shard too early (see [Numbers Crash Course](11_numbers_crash_course.md)).
- Prefer **sequential/append-only** writes for high-throughput ingestion (logs, events).

## Cheat sheet

```
CPU   = the worker      ~1 ns     compute     scale: more servers / workers
RAM   = the countertop  ~100 ns   fast, lost on restart   scale: bigger box / shard
SSD   = the pantry      ~100 µs   durable, big            scale: index, cache, shard
HDD   = the warehouse   ~10 ms    cheap, huge, slow random seeks

RAM ≈ 1,000× faster than SSD  → why caches exist
Sequential >> random I/O      → why logs / Kafka append
Most web apps are I/O-bound   → index + cache first
```

See also: [Caching](07_caching.md), [Database Indexing](06_database_indexing.md), [Numbers Crash Course](11_numbers_crash_course.md), [Scaling Reads](../patterns/2_scaling_reads.md).
