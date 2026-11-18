# Flink

Notes from Hello Interview — Key Technologies — Flink.

> **Why it matters:** Apache Flink is a **stateful stream processing engine**. It handles the hard parts of real-time processing for you: **state that survives crashes**, **rescaling**, and **late / out-of-order events**. In interviews it usually sits **between Kafka and a database / warehouse**.

## First: do you actually need streaming?

Stream processing is hard and expensive to run. Before reaching for Flink, ask: **"Do I really need real-time latencies?"** Often a **batch** job (Spark, or Hadoop if you're ancient) is fine, and whoever maintains it later will thank you.

| Situation | Use |
|---|---|
| Stateless: read from Kafka, reformat, write to a DB | A **plain consumer service**. No Flink needed. |
| Stateful: "clicks per user in the last 5 min" | **Flink** (or similar) |
| Minutes/hours of latency is OK | **Batch** (Spark) |

```
Simple (stateless):   Kafka ──▶ Transform service ──▶ Database
```

### Why state makes it hard

Once you need a window (e.g. "last 5 minutes"), each message depends on earlier ones. Holding counters in memory in your own service creates problems:

| Problem | What goes wrong | Flink's answer |
|---|---|---|
| **Crash** | In-memory counts are gone; replaying all of Kafka is slow | **Checkpoints** |
| **Scaling** | Adding an instance means redistributing state between instances | **Managed, keyed state** |
| **Late / out-of-order events** | Counts end up wrong | **Watermarks** + event time |

## Basic concepts

Flink is a **dataflow engine**: you define a **directed graph** of computation and Flink figures out how to run it on the cluster.

| Graph part | Flink name | Examples |
|---|---|---|
| Entry node | **Source** | Kafka, Kinesis, files, custom |
| Middle node | **Operator** | map, filter, keyBy, window, join |
| Exit node | **Sink** | Postgres, Snowflake, Kafka, S3, Elasticsearch, Redis |
| Edge | **Stream** | Unbounded sequence of events |

```
 Clicks topic ──▶ Partition by ──▶ Window over ──▶ Postgres
   (Kafka)          ad_id          5-min intervals
   SOURCE         OPERATOR          OPERATOR         SINK
         └──────── streams (edges) ───────┘
```

### Sources and sinks

- In interviews the source is **almost always Kafka**. Handy, because Kafka already makes you think about topics and partitions, which matter for your Flink job too.
- Flink *can* do batch processing, but **don't pitch it for batch in an interview**. Interviewers know it less well there, and it's harder to keep optimal.

### Streams

A stream is an **unbounded sequence of events**, like an infinite array:

```json
{"user_id": "123", "action": "click",
 "timestamp": "2024-01-01T00:00:00.000Z", "page": "/products/xyz"}
```

- **Not like a Kafka log.** No offsets, no persistence in the stream itself.
- **Durability comes from checkpoints**, not the stream.

### Operators

An operator is a **(potentially) stateful transformation**: one or more input streams in, one or more output streams out.

| Operator | Does |
|---|---|
| **Map** | Transform each element |
| **FlatMap** | Each element → zero or more elements |
| **Filter** | Drop elements that fail a condition |
| **KeyBy** | Partition the stream by key → `KeyedStream` |
| **Reduce** | Combine elements within a key |
| **Aggregate** | Compute aggregates over windows or keys |
| **Window** | Group elements by time or count |
| **Join** | Combine elements from two streams |

> **vs MapReduce:** operators can play mapper *and* reducer roles, but Flink processes **one record at a time** (streaming), not in batches.

Example: clicks per ad, every 5 minutes (PyFlink):

```python
(clicks
    .key_by(lambda e: e.ad_id)                          # partition by ad
    .window(TumblingEventTimeWindows.of(Time.minutes(5)))  # 5-min buckets
    .reduce(lambda a, b: ClickEvent(a.ad_id, a.count + b.count)))
```

1. `key_by` partitions clicks by `ad_id` → a keyed stream.
2. `window` groups each key's events into non-overlapping 5-minute buckets.
3. `reduce` sums counts pairwise → one aggregated count per ad per window.

### State

Operators can **remember things across events**. Flink must **manage that state itself** so it can checkpoint, restore, and redistribute it.

| State type | Holds (per key) |
|---|---|
| **ValueState** | A single value |
| **ListState** | A list of values |
| **MapState** | A map |
| **ReducingState** | An incremental reduction |
| **AggregatingState** | An incremental aggregation |

Example: running click count per user:

```python
class ClickCounter(KeyedProcessFunction):
    def open(self, runtime_context):
        # Register state with Flink so it gets checkpointed
        self.count = runtime_context.get_state(
            ValueStateDescriptor("count", Types.LONG()))

    def process_element(self, event, ctx):
        count = (self.count.value() or 0) + 1
        self.count.update(count)
        yield ClickCount(event.user_id, count)
```

- Keyed by `user_id`, so each user gets their own `count`.
- Emits an updated count on **every** click.
- **The key point:** state lives in Flink's state API, not a plain instance variable, so it survives failures.

### Watermarks

Events arrive **late and out of order**: network delays, partitions processed at different speeds, upstream outages.

A **watermark** is a timestamp that flows through the stream alongside the data and says:

> "All events with timestamp ≤ T have (probably) arrived."

E.g. the "5:00pm has passed" watermark arrives at **5:01:15pm**, which leaves time for a 4:59pm event that was delayed.

Watermarks let Flink:
- Decide **when to fire** window computations.
- Handle **late events** gracefully.
- Keep **event time** consistent across the distributed job.

Configured **on the source** via a watermark strategy:

| Strategy | Behavior |
|---|---|
| **Bounded out-of-orderness** | Wait up to N seconds past an event's timestamp for stragglers. Most common. |
| **No watermarks** | Don't wait; process as events arrive. |

```python
WatermarkStrategy \
    .for_bounded_out_of_orderness(Duration.of_seconds(10)) \
    .with_timestamp_assigner(EventTimestampAssigner())
```

> **Interview tip:** show you've thought about late data. Mission-critical systems pair bounded out-of-orderness with an **offline true-up / reconciliation batch job** that eventually corrects for very late events (see the Ad Click Aggregator breakdown).

### Windows

Group stream elements **by time or count** so you can aggregate.

| Window | Shape | Emits |
|---|---|---|
| **Tumbling** | Fixed size, **non-overlapping** | Once per window (5-min window → every 5 min) |
| **Sliding** | Fixed size, **overlapping** (size + slide) | Every slide (5-min window, 1-min slide → every minute) |
| **Session** | **Dynamic** size; closes after an inactivity gap | When the session ends |
| **Global** | One window; you supply custom trigger logic | Whenever your trigger says |

```
Tumbling   |──A──|──B──|──C──|
           t0    t5    t10   t15

Sliding    |────A────|
              |────B────|
                 |────C────|

Session    |─A─|      |──B──|  |C|     (gaps of inactivity split sessions)
```

- Usually applied to **keyed** streams, giving an **independent window per key** (per user, per ad...).
- **Window choice drives accuracy *and* cost.** Work backwards from requirements and pick the **cheapest window that's accurate enough**.
- Works with watermarks to decide when to fire. **Allowed lateness** keeps a window open for a grace period after it closes to absorb late events.

## Basic use

### Defining a job

Every job is: **environment → source → transformations → sink → execute**.

```python
env = StreamExecutionEnvironment.get_execution_environment()

# Source
clicks = env.from_source(kafka_source, watermark_strategy, "clicks")

# Transformations
windowed = (clicks
    .key_by(lambda e: e.user_id)
    .window(TumblingEventTimeWindows.of(Time.minutes(5)))
    .aggregate(ClickAggregator()))

# Sink
windowed.sink_to(elasticsearch_sink)

env.execute("Click Processing Job")
```

### Submitting a job

`execute()` kicks off:

1. **Build a JobGraph:** your logical dataflow → optimized execution plan.
2. **Submit to the JobManager** (the cluster coordinator).
3. **Distribute tasks:** the JobManager splits the graph into tasks and hands them to TaskManagers.
4. **Execute:** TaskManagers each process a portion of the data.

### Sample jobs

The same primitives scale from trivial to sophisticated. A whole chunk of system design can live in **one job** instead of a pile of services.

**1. Real-time dashboard (Redis)**

```
Kafka clicks ──▶ key_by(page_id) ──▶ 1-min tumbling window ──▶ count ──▶ Redis
                                                                         │
                                                                     Dashboard
```

- Shows off flexible sinks: Flink as one piece of a larger system.

**2. Fraud detection**

```
                 ┌─▶ key_by(account) ──▶ connect(account info stream) ──▶ enrich
Kafka txns ──────┤                                                          │
 (+watermarks,   │        ┌─────────────────────────────────────────────────┘
  10s lateness)  │        ├─▶ sliding 30-min / 5-min window ──▶ velocity alerts
                 │        │     (3+ txns over $1000 in 30 min)
                 │        └─▶ CEP pattern: small tx (<$10) then large (>$1000)
                 │              within 5 min ──▶ pattern alerts
                 │
                 └─▶ union alerts ──▶ dedupe (key_by alert_id, 5-min window)
                                         ├──▶ Kafka "alerts" (auto-lock account)
                                         └──▶ Elasticsearch (querying)
```

| Technique | Used for |
|---|---|
| `connect` two keyed streams | **Enrichment**: join txns with account info |
| **Sliding window** | **Velocity**: too many big txns in a short time |
| **CEP** (Complex Event Processing) | **Sequences**: "small test charge, then a big one" |
| `union` + windowed dedupe | Merge alert streams, drop duplicates |
| **Multiple sinks** | Kafka for automation, Elasticsearch for search |

## How Flink works

### Cluster architecture

| Process | Role |
|---|---|
| **JobManager** | **Coordinator / supervisor.** Schedules tasks, coordinates checkpoints, handles failures. |
| **TaskManager** | **Worker.** Runs the actual processing. Offers a number of **task slots**. |

```
  JobManager 1 (leader)   JobManager 2 (standby)   JobManager 3 (standby)
           │        leader election via ZooKeeper
           ▼
  ┌──────────────┬──────────────┬──────────────┬──────────────┐
  TaskManager 1   TaskManager 2   TaskManager 3   TaskManager 4
```

- **Leader-based:** one active JobManager. **HA** = several JobManagers + quorum leader election (usually **ZooKeeper**).
- Job lifecycle: JobManager builds the execution graph → assigns tasks to slots → TaskManagers run them → JobManager monitors and handles failures.

> Unless it's a data-engineering-heavy role, interviewers rarely ask about cluster admin. Knowing **JobManager = coordinator, TaskManager = worker** is enough.

### Task slots and parallelism

- A **task slot** is the basic **unit of resource scheduling and parallelism**.
- Default: **slots = CPU cores** (can be configured to represent memory chunks or GPUs instead).
- Slots are **shared between operators of the same job**. E.g. 2 operators × 2 slots each can run together in 4 slots on one machine.

```
 TaskManager
 ┌────────┬────────┬────────┬────────┐
 │ Slot 1 │ Slot 2 │ Slot 3 │ Slot 4 │
 │ CPU 1  │ CPU 2  │ CPU 3  │ CPU 4  │
 └────────┴────────┴────────┴────────┘
```

Slots:
- **Isolate memory** between tasks.
- **Control parallelism** (how many parallel task instances).
- **Enable resource sharing** between tasks of the same job.

## State management

Distributing work doesn't give durability by itself. Flink's state management is what makes recovery possible.

### State backends

Where operator state physically lives.

| Backend | Stores state in | Trade-off |
|---|---|---|
| **Memory** (heap) | JVM heap | **Fastest**; limited by RAM. Default choice. |
| **FS** (filesystem) | Heap while running, snapshots to a filesystem | Fast, with durable snapshots |
| **RocksDB** | Local RocksDB on disk | Handles **state larger than memory** (TBs); higher latency |

- Snapshots can go to **remote storage** (S3, GCS) in the cloud.
- Modern Flink names: `HashMapStateBackend` (heap) or `EmbeddedRocksDBStateBackend`, plus separately configured **checkpoint storage**.
- **Interview framing:** "Heap if state fits in memory, RocksDB if it doesn't."

### Checkpointing → exactly-once

Based on the **Chandy–Lamport distributed snapshot** algorithm. Simpler than it sounds:

> Watermark = "all events ≤ T have arrived." **Checkpoint barrier** = "snapshot your state once everything before me has been processed."

```
Source ──[e5][e4][║ barrier n ║][e3][e2][e1]──▶ Operator ──▶ Sink
                        │
          operator gets barrier n from ALL inputs
                        ▼
          snapshot state → durable storage → ack JobManager
```

1. **JobManager** injects a **checkpoint barrier** at the sources.
2. Barriers flow through the graph **with the data**.
3. When an operator has the barrier from **all** its inputs, it **snapshots its state**.
4. All operators done → checkpoint **complete**, registered with the JobManager.

### Failure recovery (stop the world)

| Step | What happens |
|---|---|
| 1. **Detect** | JobManager stops getting heartbeats from a TaskManager → marks it failed |
| 2. **Pause** | **Whole job stops**, healthy tasks too (job = one consistent unit) |
| 3. **Fetch checkpoint** | Grab the latest completed checkpoint |
| 4. **Redistribute** | Move the failed TaskManager's tasks to healthy ones (maybe rebalance others) |
| 5. **Restore state** | Each operator reloads its state from the checkpoint |
| 6. **Rewind sources** | e.g. Kafka consumer seeks back to its checkpointed offsets |
| 7. **Resume** | Reprocess from there → **exactly-once w.r.t. Flink state** |

> **Gotcha: Kafka retention.** Rewinding only works if the data is still there. Retention must cover the gap back to the last checkpoint.

> **Gotcha: exactly-once ≠ end-to-end.** It covers **Flink's internal state**. On replay, writes to external DBs or API calls **can happen twice**. Make sinks **idempotent** (upserts, dedupe keys) or **transactional** (e.g. two-phase-commit sinks) for true end-to-end exactly-once.

## In your interview

**Good fit:** real-time processing of continuous data. Classic shape:

```
Kafka ──▶ Flink (stateful: windows, joins, aggregations) ──▶ DB / warehouse / cache
```

Keep in mind:

| Point | Why |
|---|---|
| **Often overkill** for simple transforms | A plain Kafka consumer service is enough |
| **Real ops overhead** | Deploying, monitoring, and scaling a cluster |
| **State is the superpower *and* the pain** | Be ready to discuss state growth and recovery |
| **Justify your windows** | They drive accuracy and resource usage |
| **Question exactly-once** | Adds overhead and complexity; do you need it? |

- **Don't model everything as a Flink job.** Interviewers may not know all of Flink's features (and may misjudge your design), and it adds complexity. Use it where it fits.

### Lessons to borrow even without Flink

| Idea | Apply it to |
|---|---|
| **Event time vs processing time** | Any system where *when it happened* ≠ *when we saw it* |
| **Watermarks** | Tracking progress through unordered events |
| **Local state + checkpoints** | Any stateful distributed system |
| **Barrier-based snapshots** | Exactly-once in other streaming systems |
| **Slot-based resources** | Isolating and sharing resources in a cluster |

## Summary

Flink is a stateful stream processing engine. You define a dataflow graph (**sources → operators → sinks**) and Flink runs it across **TaskManagers**, coordinated by a **JobManager**. **Keyed state** + **windows** + **watermarks** handle real-time aggregation over messy, late data, and **barrier-based checkpoints** give exactly-once state on failure. In an interview, **first ask whether you really need real-time**, then justify your **keys, windows, and late-data handling**.

## Cheat sheet

```
What it is        → stateful stream processing engine (dataflow graph)
First question    → do I REALLY need real-time? else batch (Spark)
Stateless only?   → plain Kafka consumer service, not Flink
Graph             → source → operators → sink; edges = streams
Sources           → usually Kafka (also Kinesis, files, custom)
Sinks             → DBs, warehouses, Kafka, S3, Elasticsearch, Redis
Stream            → unbounded events; no offsets/persistence (checkpoints do that)
Operators         → map · flatMap · filter · keyBy · reduce · aggregate
                    window · join · connect · union · CEP
keyBy             → partitions stream; state + windows are per key
State types       → Value · List · Map · Reducing · Aggregating
Watermark         → "all events ≤ T arrived"; set on source
                    bounded out-of-orderness (common) · none
Late data         → allowed lateness + offline true-up/reconciliation
Windows           → tumbling (fixed, no overlap) · sliding (overlap)
                    session (inactivity gap) · global (custom trigger)
Pick window       → cheapest one that meets accuracy needs
JobManager        → coordinator; leader + standbys via ZooKeeper
TaskManager       → worker; offers task slots
Task slot         → unit of parallelism; default = CPU cores
State backend     → heap (fast, RAM-bound) · RocksDB (bigger than RAM)
Checkpoint        → barriers flow with data (Chandy-Lamport); snapshot
                    when barrier received from all inputs
Recovery          → stop world · restore checkpoint · rewind Kafka offsets
Exactly-once      → for Flink STATE only; sinks must be idempotent/txnl
Kafka retention   → must cover rewind back to last checkpoint
Avoid when        → simple transforms · batch is fine · ops cost not worth it
```
