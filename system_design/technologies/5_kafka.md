# Kafka

Notes from Hello Interview — Key Technologies — Kafka.

> **Why it matters:** Kafka is an open-source **distributed event streaming platform** used by ~80% of the Fortune 100. It works as either a **message queue** or a **stream**, and it's built for high throughput, horizontal scale, and durability. Configured properly (replication + `acks`), it gives strong guarantees against message loss.

## Motivating example: World Cup live stats

Each goal, booking, or substitution is an event. A **producer** puts events on a queue; a **consumer** reads them and updates the website.

```
 Producer ──▶ [Goal ARG 80'][Goal FRA 81'][Sub BRA 83'] ──▶ Consumer ──▶ Website
```

Now scale to 1,000 teams, all playing at once. One queue server and one consumer can't keep up. Each fix maps to a core Kafka concept:

| Problem | Fix | Kafka concept |
|---|---|---|
| One queue server is overloaded, but events for a game must stay **in order** | Split the queue, routing every event for a game to the same place | **Partitions** + **partition key** (`game_id`) |
| One consumer is overloaded, but each event should be processed **once** | Add consumers; each partition is owned by exactly one of them | **Consumer group** |
| Adding basketball, and the soccer site shouldn't see basketball events | Label events by category; consumers subscribe to what they need | **Topics** |

```
                    Soccer topic                         Soccer consumer group
 Producers ──▶  ┌ P0: [Goal ARG][Sub BRA] ┐ ──▶ Consumer 1
                └ P1: [Goal FRA][Foul POR]┘ ──▶ Consumer 2

                    Basketball topic                     Basketball consumer group
 Producers ──▶  ┌ P0: [3pt][Free throw]    ┐ ──▶ Consumer 1
                └ P1: [Sub CHN][3pt]       ┘ ──▶ Consumer 2
```

> Random distribution across servers would break ordering: goals before kickoff, bookings for fouls not yet committed. **Partition by the thing whose order matters.**

## Terminology and architecture

| Term | What it is |
|---|---|
| **Broker** | A server (physical or virtual) in the cluster. Stores data and serves clients. More brokers = more storage + more clients. |
| **Cluster** | A group of brokers. |
| **Partition** | An **ordered, immutable, append-only log** of messages. Physical unit of storage. **The unit of parallelism / scale.** |
| **Topic** | A **logical** grouping of partitions. You publish to and consume from topics. Always multi-producer. |
| **Producer** | Writes messages to a topic. |
| **Consumer** | Reads messages from a topic. |
| **Consumer group** | Consumers that share the work: each partition → exactly one consumer in the group. |
| **Offset** | A message's sequential position within a partition. |

**Topic vs partition:**
- **Topic** = logical, for **organizing** data.
- **Partition** = physical, for **scaling** data. A topic's partitions can live on different brokers.

Kafka doesn't care what your data is. It just stores and serves bytes; creating and processing messages is on you.

### Queue vs stream

The distinction is minor. Both track progress with **offset commits**; the difference is the consumption pattern.

| | Message queue | Stream |
|---|---|---|
| Consumption | Each message processed by one consumer in a group, then effectively "consumed" | Log retained and replayable |
| Readers | One consumer group | **Many independent consumer groups** read the same data |
| Style | Work distribution | Continuous, real-time processing |

Messages are still retained per the retention policy in both modes.

## How Kafka works

### 1. The message (record)

All four fields are technically optional:

| Field | Purpose |
|---|---|
| **Key** | Decides which partition the message goes to |
| **Value** | The payload |
| **Timestamp** | When it was created/ingested. **Ordering is by offset, not timestamp.** |
| **Headers** | Key-value metadata, like HTTP headers |

### 2. Producing

CLI:

```
kafka-console-producer --bootstrap-server localhost:9092 --topic my_topic \
  --property "parse.key=true" --property "key.separator=:"
> key1:Hello, Kafka with key!
> key2:Another message with a different key
```

Python (`confluent-kafka`):

```python
from confluent_kafka import Producer

producer = Producer({"bootstrap.servers": "localhost:9092"})

producer.produce("my_topic", key="key1", value="Hello, Kafka with key!")
producer.produce("my_topic", key="key2", value="Another message")
producer.flush()  # block until all buffered messages are delivered
```

### 3. Partition + broker selection

Two steps:

1. **Pick the partition.**
   - With a key: `partition = hash(key) % num_partitions` (murmur2 by default). **Same key → same partition → ordered.**
   - No key: default partitioner. Modern clients use a **sticky** partitioner (fill a batch for one partition, then rotate), which evens out over time.
2. **Find the broker.** The **controller** (a role within the cluster) maintains metadata mapping partitions → brokers. The producer uses that metadata to send **directly** to the broker hosting the partition's leader.

### 4. The append-only log

Each partition is a log file; messages are only appended to the end. Hence "**distributed commit log**."

| Benefit | Why |
|---|---|
| **Immutability** | Messages are never modified, only removed by retention or compaction. Simplifies replication and recovery; no in-place consistency issues. |
| **Efficiency** | Sequential appends minimize disk seeks. |
| **Scalability** | Add partitions across brokers; replicate each for fault tolerance. |

### 5. Offsets

```
 Partition A
 offset:   0      1      2      3      4
         [Msg A][Msg B][Msg C][Msg D][Msg E] ──▶ new writes append here
                         ▲
                 consumer's committed offset
```

- Consumers **commit** their offset back to Kafka periodically.
- On restart, they resume from the last committed offset.
- **At-least-once by default:** crash after processing but before committing → message is reprocessed.
- **Exactly-once** is possible but needs **idempotent producers + transactional APIs**.

### 6. Replication (leader-follower)

| Piece | Role |
|---|---|
| **Leader replica** | One per partition. Handles all writes and (by default) reads. Kafka 2.4+ lets consumers read from followers for lower latency. |
| **Follower replicas** | On other brokers. Passively copy the leader. Don't serve clients by default. |
| **In-sync replicas (ISR)** | Followers fully caught up with the leader. Only these are eligible for promotion. |
| **Controller** | Monitors broker health, spreads leaders across brokers, promotes an in-sync follower when a leader dies. |

### 7. Consuming (pull-based)

Consumers **poll** the broker; Kafka does not push. Deliberate design choice:

- Consumers control their own rate.
- Slow consumers aren't overwhelmed.
- Simpler failure handling.
- Efficient batching.

CLI:

```
kafka-console-consumer --bootstrap-server localhost:9092 --topic my_topic \
  --from-beginning --property print.key=true --property key.separator=": "

# key1: Hello, Kafka with key!
# key2: Another message with a different key
```

Python:

```python
from confluent_kafka import Consumer

consumer = Consumer(
    {
        "bootstrap.servers": "localhost:9092",
        "group.id": "my-group",
        "auto.offset.reset": "earliest",
    }
)
consumer.subscribe(["my_topic"])

while True:
    msg = consumer.poll(1.0)  # pull, with a 1s timeout
    if msg is None or msg.error():
        continue
    print(msg.key(), msg.value())
```

### Putting it together

```
 Producer 1 ─┐                     Kafka Cluster
 Producer 2 ─┼─▶ Producer API ─▶ ┌─────────────────────────┐ ┌─────────────────────────┐
 Producer 3 ─┘                   │ Broker 1                │ │ Broker 2                │
                                 │  Topic A P1 (leader)    │ │  Topic A P1 (follower)  │
                                 │  Topic A P2 (follower)  │ │  Topic A P2 (leader)    │
                                 │  Topic B P1 (leader)    │ │  Topic B P1 (follower)  │
                                 │  Topic C P3 (follower)  │ │  Topic C P3 (leader)    │
                                 └─────────────────────────┘ └─────────────────────────┘
                                                  │
                                            Consumer API
                                     ┌────────────┴────────────┐
                              Consumer Group 1           Consumer Group 2
                              (Topic A)                  (Topic B)
                              Consumer 1, 2              Consumer 3, 4
```

## When to use Kafka in an interview

**As a message queue** when:

| Need | Example |
|---|---|
| **Async processing** | YouTube: serve SD immediately; put a *link* to the video on a topic for later transcoding |
| **In-order processing** | Ticketmaster virtual waiting queue: let users in in arrival order |
| **Decouple producer and consumer** so they scale independently | Microservices where one service shouldn't be able to take down another (producer faster than consumer) |

**As a stream** when:

| Need | Example |
|---|---|
| **Continuous, real-time processing** | Ad Click Aggregator: aggregate clicks in real time |
| **Multiple consumers of the same messages** (pub/sub) | FB Live Comments: fan comments out to many consumers |

## Deep dives

> **Level guide:** junior/mid → you can mostly stop above. Senior → know some of this. Staff+ → know most of it. None of it is strictly required to pass.

### Scalability

**Single-broker ballpark** (very hand-wavy; depends on hardware and message size):

| Metric | Rough limit |
|---|---|
| Storage | ~**1 TB** per broker |
| Throughput | up to ~**1M messages/sec** per broker |
| Message size | Configurable (`message.max.bytes`), but keep it **< 1 MB** |

If your estimates fit under this, scaling probably isn't the conversation to have.

> **Anti-pattern: big blobs in Kafka.** Kafka is not a database or file store. For YouTube, put the video in **S3** and put a small message with the **S3 location** on the topic. The message is a *pointer*.

**How to scale:**

| Strategy | Notes |
|---|---|
| **More brokers** | Spreads load, adds fault tolerance. **Only helps if topics have enough partitions** to spread across the new brokers. Under-partitioned = new brokers sit idle. |
| **Partitioning strategy** | **The main decision in an interview.** Pick a key that spreads evenly: `hash(key) % num_partitions`. Bad key → **hot partitions**. |

- Think about scaling **per topic**, not the whole cluster. A high-throughput topic may need many partitions; a low-throughput one can live on one broker.
- Scale a topic by **adding partitions**.
- Managed services (**Confluent Cloud**, **AWS MSK**) handle much of this, but know the concepts.

### Hot partitions

Interviewers love this one. Ad Click Aggregator keyed by `ad_id` → Nike launches a LeBron ad → that one partition melts.

| Fix | How | Trade-off |
|---|---|---|
| **No key** | Let the default (sticky) partitioner spread messages | **Lose ordering** of related messages. Fine if order doesn't matter. |
| **Random salting** | Key = `ad_id` + random number / timestamp | Spreads load, but consumers must **re-aggregate** across partitions |
| **Compound key** | Key = `ad_id` + region (or user-ID segment) | Needs an attribute that varies independently of `ad_id` |
| **Back pressure** | Slow the producer when partition lag is high | Simple; may delay data. Some managed services do it for you. |

### Fault tolerance and durability

- Each partition is **replicated** across brokers (leader + followers).
- **Replication factor** = total copies per partition. **3** is common (1 leader + 2 followers): lose one broker, still have two copies, promote a follower.
- **`acks`** on the producer controls when a write counts as successful. **`acks=all`** → acked only once **all in-sync replicas** have it. Strongest durability.

> **"Kafka is always available, sometimes consistent."** "What if Kafka goes down?" isn't very realistic. It's fine to gently push back. The realistic question is: **what if a consumer goes down?**

**When a consumer fails:**

| Mechanism | What happens |
|---|---|
| **Offset management** | Restarted consumer reads its last committed offset and resumes. Nothing missed; some messages may be **reprocessed** (at-least-once). |
| **Rebalancing** | The group redistributes the dead consumer's partitions to the survivors. |

**When to commit offsets** is the real trade-off:
- Commit **only after the work is durably done**. Web Crawler: don't commit until the raw HTML is saved to blob storage.
- More work per message = more to redo on failure. **Keep consumer work small.** Web Crawler splits into two phases: download HTML, then parse it.

### Retries and errors

Kafka handles its own reliability; your failures happen getting messages **in** and **out**.

**Producer retries** (network blips, broker unavailable, transient errors):

```python
producer = Producer(
    {
        "bootstrap.servers": "localhost:9092",
        "retries": 5,  # retry up to 5 times
        "retry.backoff.ms": 100,  # wait 100ms between retries
        "enable.idempotence": True,
    }
)
```

- **Always enable idempotence with retries.** If the ack is lost but the write succeeded, the retry would otherwise create a **duplicate**. Idempotent mode lets the broker dedupe it.

**Consumer retries:** Kafka has **no built-in consumer retry** (AWS SQS does). Build it yourself:

```
                 fail                  fail N times
 Main topic ──▶ Consumer ──▶ Retry topic ──▶ Retry consumer ──▶ DLQ topic
                                                               (investigate later)
```

- Failed message → **retry topic**, processed by a separate consumer, so retries don't block the main flow.
- Too many failures → **dead letter queue (DLQ)**: a parking spot for inspection.
- If built-in retries/DLQ matter more than Kafka's strengths, consider **SQS** (the Web Crawler design does this).

### Performance optimizations

Matters most when using Kafka as a stream.

| Technique | How |
|---|---|
| **Batching** | Send many messages per request. Producers batch automatically (tune `linger.ms` / `batch.size`). |
| **Compression** | `compression.type` = `gzip`, `snappy`, `lz4` (or `zstd`). Smaller messages → faster sends. |
| **Partition key** | **Biggest lever.** Even spread = max parallelism. Start your performance discussion here. |

```python
producer = Producer(
    {
        "bootstrap.servers": "localhost:9092",
        "compression.type": "gzip",
        "linger.ms": 10,  # wait up to 10ms to fill a batch
    }
)
```

### Retention policies

- Controlled by **`retention.ms`** (time) and **`retention.bytes`** (size).
- **Default: 7 days.**
- Need longer (e.g. replay months of history)? Raise it, but call out **storage cost** and performance impact.

## Summary

Kafka is a distributed, durable, high-throughput commit log. Producers write to topics, topics are split into ordered, immutable partitions spread across brokers, and consumer groups read them in parallel. In an interview, **lead with your partitioning strategy and how you'll handle hot partitions.**

## Cheat sheet

```
What it is        → distributed event streaming platform / distributed commit log
Modes             → queue (one group does the work) · stream (many groups, replayable)
Broker            → a server; cluster = many brokers
Topic             → logical grouping (organize)
Partition         → physical append-only log (scale); unit of parallelism
Ordering          → only WITHIN a partition; same key → same partition
Partitioning      → hash(key) % num_partitions (murmur2); no key → sticky partitioner
Record            → key · value · timestamp · headers (order by offset, not timestamp)
Offset            → position in partition; consumers commit it to resume after restart
Consumer group    → each partition → exactly one consumer in the group
Pull model        → consumers poll; control their own rate
Delivery          → at-least-once default; exactly-once = idempotent producer + txns
Replication       → leader + followers; RF=3 common; controller promotes ISR follower
acks=all          → acked only when all in-sync replicas have it (strongest durability)
Single broker     → ~1 TB, ~1M msgs/s (hand-wavy); keep messages < 1 MB
Big blobs         → put in S3, send a pointer
Scale             → more brokers + ENOUGH PARTITIONS; scale per topic
Hot partitions    → no key · salting · compound key · back pressure
Consumer fails    → resume from committed offset + rebalance
Commit offsets    → after work is durably done; keep consumer work small
Producer retries  → retries + enable.idempotence
Consumer retries  → DIY: retry topic → DLQ (SQS has this built in)
Performance       → batching · compression · good partition key (biggest lever)
Retention         → retention.ms / retention.bytes; default 7 days
Mantra            → "always available, sometimes consistent"
```
