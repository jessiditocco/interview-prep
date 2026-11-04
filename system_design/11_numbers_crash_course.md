# Numbers Crash Course: Bytes, Scale & Back-of-the-Envelope Math

Notes from Hello Interview — Thinking in Scale: Numbers to Know. Sections 1–8 build intuition for units and estimation math. Sections 9–13 are the 2026 hardware numbers to actually use in interviews.

> **Practice:** Drill these numbers with the flashcard app at [`apps/envelope_math_flashcards.html`](../apps/envelope_math_flashcards.html). Run `open apps/envelope_math_flashcards.html` from the repo root, or use the [hosted version](https://claude.ai/artifact/2jPKrc9poQTKf8ju7BQ1Kw).

> **Why it matters:** System design talks in "10M requests/day", "100 GB database", "50 MB/s". You need a gut feel for how big those are, and for what **modern** hardware can handle, so you can decide when to shard, cache, or queue. Using numbers from 2015 (or even 2020) leads to over-engineered designs and signals book knowledge without hands-on experience.

## 1. Bits and bytes

| Unit | What it is |
|---|---|
| **Bit** | Smallest unit. A single `0` or `1`. |
| **Byte** | **8 bits.** 2⁸ = **256** possible values (0–255). |

```
1 byte = 0 1 0 0 0 0 0 1  = 65 = "A" (ASCII / UTF-8)
```

- `"A"` → 1 byte. `"Hello"` → 5 bytes. 😀 → 4 bytes (UTF-8).
- A byte is just a value. Whether it means a letter, number, or pixel depends on the **encoding**.

## 2. The storage ladder

Each step is **~1,000×** the previous one.

```
B ──×1000──> KB ──×1000──> MB ──×1000──> GB ──×1000──> TB ──×1000──> PB
```

| Unit | Bytes | Power | Intuition |
|---|---|---|---|
| Byte (B) | 1 | 10⁰ | One ASCII letter |
| Kilobyte (KB) | 1,000 | 10³ | Short text doc / JSON response |
| Megabyte (MB) | 1,000,000 | 10⁶ | A high-quality photo |
| Gigabyte (GB) | 1,000,000,000 | 10⁹ | Hundreds of photos / an HD movie |
| Terabyte (TB) | 1 trillion | 10¹² | A laptop SSD; up to ~1 TB fits in one cache node |
| Petabyte (PB) | 1 quadrillion | 10¹⁵ | Normal scale for object storage like S3 |

### 1,000 vs 1,024

| System | Example |
|---|---|
| Decimal (SI) | 1 KB = 1,000 B; 1 MB = 1,000 KB |
| Binary (IEC) | 1 KiB = 1,024 B; 1 MiB = 1,024 KiB; 1 GiB = 1,024 MiB |

> **For interviews, use 1,000.** It's close enough. Just be consistent. (AWS often quotes binary units like 512 GiB or 64 TiB. Treat them as GB / TB.)

## 3. Real-world sizes

| Thing | Rough size |
|---|---|
| Plain text / short email / JSON | 1–10 KB |
| Smartphone photo (compressed) | 2–5 MB |
| HD movie | 2–6 GB |
| Laptop SSD | 512 GB–2 TB |

> **Takeaway:** text is tiny, images are big, video is enormous. 10M text messages ≠ 10M videos.

## 4. Sizes to memorize

| Data | Approx. size |
|---|---|
| 32-bit integer / float | 4 B |
| 64-bit integer | 8 B |
| UUID (binary) | 16 B |
| UUID (text) | 36 B |
| Short DB record / row | 100 B–1 KB |
| Small JSON API response | 1–10 KB |
| JPEG photo | 2–5 MB |
| 1 min compressed HD video | 50–150 MB |

> A DB row and a video are **~5–6 orders of magnitude** apart. That's why rows go in a database and blobs go in object storage (e.g. S3).

## 5. Worked example: messaging app storage

> 10M users, 20 messages/user/day, 200 B per message (incl. metadata). How much new data per day?

| Step | Math | Result |
|---|---|---|
| Messages/day | 10M × 20 | 200M messages |
| Bytes/day | 200M × 200 B | 40 billion B |
| GB/day | 40 × 10⁹ ÷ 10⁹ | **40 GB/day** |
| Per year | 40 GB × 365 | **~14.6 TB/year** |

Excludes replication, indexes, attachments, and other overhead.

**Trick: multiply the powers of 10 separately.**

```
10M × 20 × 200 B
= (10⁷) × (2 × 10¹) × (2 × 10²)
= 4 × 10¹⁰ B
= 40 × 10⁹ B = 40 GB
```

**Now apply 2026 numbers:** a single database instance holds up to 64 TiB and the shard trigger is ~50 TiB. At ~15 TB/year, one database lasts **~3 years** before sharding is even a question.

## 6. Storage vs memory vs bandwidth

| Concept | What it measures | Units | 2026 example |
|---|---|---|---|
| **Storage** (SSD/disk) | Data kept persistently | GB, TB, PB | One Postgres instance holds up to 64 TiB |
| **Memory** (RAM) | Fast working data held at once | GB, TB | One cache node (e.g. Redis) holds up to ~1 TB |
| **Bandwidth / throughput** | Data moved per second | MB/s, GB/s, Mbps, Gbps | Standard cloud instance: 25 Gbps network |

### Bytes vs bits (watch the capital B!)

| Notation | Meaning |
|---|---|
| **MB/s** | Mega**bytes** per second |
| **Mbps** | Mega**bits** per second |

```
100 Mbps ÷ 8 = 12.5 MB/s
1 Gbps   ÷ 8 = 125 MB/s
25 Gbps  ÷ 8 ≈ 3 GB/s     (standard cloud instance, before overhead)
```

## 7. Requests per second (RPS)

```
1 day = 24 × 60 × 60 = 86,400 s  ≈  100,000 s (10⁵) for mental math
```

**Rule:** requests/day ÷ 100,000 ≈ RPS.

| Requests/day | Avg RPS (approx.) |
|---|---|
| 100K | 1 |
| 1M | 10 |
| 10M | 100 (exact: ~116) |
| 100M | 1,000 |
| 1B | 10,000 |

- Traffic is spiky. **Peak can be several × average.**
- E.g. avg 1,000 RPS → plan for ~5,000 RPS at peak.
- Compare against component limits (section 10): 1B writes/day ≈ 10k writes/sec, which is right at a single database's write scale trigger.

## 8. Powers of 10 & Big O

| Power | Number | Name | Bytes equivalent |
|---|---|---|---|
| 10³ | 1,000 | Thousand | KB |
| 10⁶ | 1,000,000 | Million | MB |
| 10⁹ | 1,000,000,000 | Billion | GB |
| 10¹² | 1,000,000,000,000 | Trillion | TB |
| 10¹⁵ | 1,000,000,000,000,000 | Quadrillion | PB |

Connects to Big O: an O(n²) algorithm does roughly:

| n | n² operations |
|---|---|
| 100 | 10,000 (10⁴) |
| 1,000 | 1 million (10⁶) |
| 1,000,000 | 1 trillion (10¹²) |

That's why quadratic algorithms fall over at scale.

## 9. Modern hardware limits (2026)

Many apps that once needed a distributed system now fit on **one machine**.

| Resource | 2026 numbers | Example |
|---|---|---|
| General-purpose server | 512 GiB RAM, 128 vCPUs | AWS M6i.32xlarge |
| Memory-optimized server | 4 TB RAM, up to 24 TB | X1e.32xlarge, U-24tb1.metal |
| Local SSD | ~60 TB per instance | i3en.24xlarge |
| Local HDD | ~336 TB per instance | D3en.12xlarge |
| Object storage (S3) | Effectively unlimited; PB-scale is normal | |
| Network bandwidth | 25 Gbps standard; 50–100+ Gbps high-performance | |

### Latency

| Path | Latency |
|---|---|
| Same availability zone (AZ) | < 1 ms |
| Cross-AZ, same region | 1–2 ms |
| Cross-region | 50–150 ms |
| Indexed row lookup on SSD | sub-ms to a few ms |

> Textbook advice like "split databases at 100 GB" or "avoid large objects in memory" is based on outdated constraints.

## 10. Numbers per component

### Caching (e.g. Redis / ElastiCache)

| Metric | Value |
|---|---|
| Memory | Up to **~1 TB** per instance |
| Read latency | < 1 ms in-region |
| Write latency | < 1 ms same-AZ, 1–2 ms cross-AZ |
| Throughput | **100k–200k+ ops/sec** per instance |

**Scale when:** dataset nears ~1 TB · sustained 100k+ ops/sec · latency > 1 ms or need < 0.5 ms consistently · hit rate < 80% · memory > 80% · cache churn/thrashing.

- The old "32–64 GB Redis" limits are gone. You can often **cache the entire dataset** and skip complex partial-caching logic. This "cache everything" approach usually costs less than the engineering time spent on selective caching.
- When you do scale, the bottleneck is usually **ops/sec or network**, not memory.

### Databases (Postgres / MySQL / Aurora)

| Metric | Value |
|---|---|
| Storage | Up to **64 TiB** per instance (Aurora: 256 TiB) |
| Read latency | 1–5 ms cached, 5–30 ms from disk |
| Write (commit) latency | 5–15 ms |
| Read throughput | Up to **50k TPS** |
| Write throughput | **10k–20k TPS** (20k+ for simple writes on tuned Postgres) |
| Connections | 5k–20k concurrent |

**Consider sharding when:** data nears **~50 TiB** · writes consistently **> 10k TPS** · need < 5 ms uncached reads · geographic distribution · backup windows stretch into hours.

- For millions or even tens of millions of users, a well-tuned single database can often handle the load. The bottleneck is usually operational (backups, failover), not raw performance.
- Only the world's largest systems (social networks, e-commerce giants) truly need sharding.
- When you do scale, name what's driving it: data volume, write throughput, backup windows, or geographic distribution.

> **Single instance ≠ single point of failure.** You still run a primary with read replicas and multi-AZ failover. Replication (availability) is a separate concern from sharding (scale).

### Application servers

| Metric | Value |
|---|---|
| Connections | **100k+** concurrent per instance |
| CPU | 8–64 cores @ 2–4 GHz |
| Memory | 64–512 GB standard, up to ~2 TB |
| Network | 25 Gbps standard, 50–100 Gbps high-performance |
| Startup time | Tens of seconds to minutes |

**Scale horizontally when:** CPU > 70–80% · memory > 70–80% · latency over SLA · connections near 100k · network near limit.

- **CPU is almost always the first bottleneck**, not memory. Local caching, in-memory computation, and session handling are fair game.
- Fast startup makes **auto-scaling** a good alternative to over-provisioning.

### Message queues (e.g. Kafka)

| Metric | Value |
|---|---|
| Throughput | Up to **1M messages/sec** per broker |
| Latency | 1–5 ms end-to-end in-region |
| Message size | 1 KB–10 MB |
| Storage | Up to 50 TB per broker |
| Retention | Weeks to months |

**Scale when:** nearing **~800k msgs/sec** per broker · ~200k partitions per cluster · consumer lag keeps growing · need cross-region replication.

- Sub-5 ms latency means queues can sit **inside synchronous request flows** (as long as there's no backlog). You get reliable delivery and decoupling without making the API async.
- Speed plus long retention makes queues a backbone for **event sourcing, real-time analytics, and data integration**.

## 11. Common interview mistakes

### Premature sharding

| Example | Math | Verdict |
|---|---|---|
| Design Yelp | 10M businesses × 1 KB = **10 GB**; ×10 for reviews = **100 GB** | One database. Don't shard. |
| LeetCode leaderboard cache | 100k competitions × 100k users × (36 B ID + 4 B score) = **400 GB** | One large cache. Don't shard. |

> Candidates with 500 GB or a couple of TB often start explaining sharding. **Do the math first.**

### Overestimating latency

- Indexed SSD lookups are **sub-ms to a few ms**. Don't add a cache just to speed up a simple row lookup.
- Do still cache **expensive queries**.

### Over-engineering high write throughput

- 5k writes/sec does **not** need a message queue. Tuned Postgres handles **20k+ simple writes/sec**.
- What actually limits writes: complex multi-table transactions, too many indexes, cascading updates, heavy read contention.
- Try first: batch writes, better schema/indexes, connection pooling, async commits for non-critical writes.
- Queues are worth it for: guaranteed delivery, event sourcing, spikes above DB capacity (~20k+ WPS), decoupling producers from consumers.

## 12. What about cost?

- Interviews want **order-of-magnitude** estimates, not exact dollars. Don't memorize AWS pricing.
- Still be sensible: 100 machines when 1 will do, or in-memory caches for data users only need within hundreds of ms, will raise a flag.

## 13. Key takeaways

- Single databases handle **terabytes**.
- Caches can hold **entire datasets** in memory.
- Message queues are fast enough for **synchronous flows**.
- App servers have enough memory for **local optimization**.
- The skill is knowing **where the real limits are**, so you avoid premature optimization.

## Cheat sheet

```
UNITS & MATH
1 byte = 8 bits                    2⁸ = 256 values
KB → MB → GB → TB → PB             each ×1,000
thousand/million/billion/trillion  = KB/MB/GB/TB
1 day ≈ 100,000 s                  req/day ÷ 10⁵ ≈ RPS
Mbps ÷ 8 = MB/s                    25 Gbps ≈ 3 GB/s
int = 4–8 B · UUID = 16 B · row ≈ 1 KB · photo ≈ MB · video ≈ GB
Peak RPS ≈ several × average

LATENCY
same AZ < 1 ms · cross-AZ 1–2 ms · cross-region 50–150 ms
indexed SSD lookup: sub-ms to a few ms

2026 LIMITS (per instance)          SCALE / SHARD WHEN
Cache:  ~1 TB, 100k+ ops/s, <1 ms   ~1 TB, 100k+ ops/s, hit rate < 80%
DB:     64 TiB, 50k read TPS,       ~50 TiB, > 10k write TPS,
        10–20k write TPS             geo distribution, long backups
App:    100k+ conns, 8–64 cores,    CPU/mem > 70–80%, latency > SLA
        64–512 GB RAM
Kafka:  1M msgs/s, 1–5 ms, 50 TB    ~800k msgs/s, growing lag
```
