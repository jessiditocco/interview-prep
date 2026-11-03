# Numbers Crash Course: Bytes, Scale & Back-of-the-Envelope Math

Foundation for Hello Interview — Thinking in Scale: Numbers to Know.

> **Why it matters:** System design talks in "10M requests/day", "100 GB database", "50 MB/s". You need a gut feel for how big those are so you can decide when to shard, cache, or use object storage, and avoid over-engineering.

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
| Terabyte (TB) | 1 trillion | 10¹² | A large laptop SSD |
| Petabyte (PB) | 1 quadrillion | 10¹⁵ | Massive data infrastructure |

### 1,000 vs 1,024

| System | Example |
|---|---|
| Decimal (SI) | 1 KB = 1,000 B; 1 MB = 1,000 KB |
| Binary (IEC) | 1 KiB = 1,024 B; 1 MiB = 1,024 KiB; 1 GiB = 1,024 MiB |

> **For interviews, use 1,000.** It's close enough. Just be consistent.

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
| 32-bit integer | 4 B |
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

## 6. Storage vs memory vs bandwidth

| Concept | What it measures | Units | Example |
|---|---|---|---|
| **Storage** (SSD/disk) | Data kept persistently | GB, TB, PB | Postgres DB uses 500 GB of SSD |
| **Memory** (RAM) | Fast working data held at once | GB, TB | Redis instance with 32 GB RAM |
| **Bandwidth / throughput** | Data moved per second | MB/s, GB/s, Mbps, Gbps | Link transfers 100 MB/s |

### Bytes vs bits (watch the capital B!)

| Notation | Meaning |
|---|---|
| **MB/s** | Mega**bytes** per second |
| **Mbps** | Mega**bits** per second |

```
100 Mbps ÷ 8 = 12.5 MB/s   (theoretical max, before overhead)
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

## Cheat sheet

```
1 byte = 8 bits                    2⁸ = 256 values
KB → MB → GB → TB → PB             each ×1,000
thousand/million/billion/trillion  = KB/MB/GB/TB
1 day ≈ 100,000 s                  req/day ÷ 10⁵ ≈ RPS
Mbps ÷ 8 = MB/s
int = 4–8 B · UUID = 16 B · row ≈ 1 KB · photo ≈ MB · video ≈ GB
Peak RPS ≈ several × average
Always state: excludes replication, indexes, overhead
```
