# Consistent Hashing

Notes from Hello Interview — System Design: Consistent Hashing.

> **Why it matters:** It's how distributed systems decide **which server holds which data**, while moving as little data as possible when servers are added or removed. Mention it briefly in most interviews; go deep only in **infrastructure** questions (distributed DB, cache, message broker).

## The problem

Example: a ticketing system (like TicketMaster). One database stops being enough, so you **shard** across several. How do you decide which events go on which database?

```
              ┌──> Database 1
Client ──> Server ──> Database 2
              └──> Database 3
```

## First attempt: modulo hashing

```python
database_id = hash(event_id) % number_of_databases
```

With 3 databases:

| Event | `hash % 3` | Database |
|---|---|---|
| #1234 | 1 | DB 1 |
| #5678 | 0 | DB 0 |
| #9012 | 2 | DB 2 |

Works fine **until the number of databases changes**.

| Change | New formula | What happens |
|---|---|---|
| **Add a node** (3 → 4) | `hash % 4` | Almost every key maps to a **different** DB. e.g. #1234 moves from DB 1 → DB 0. |
| **Remove a node** (3 → 2) | `hash % 2` | Same problem: nearly all data moves, not just the failed node's data. |

**Result:** massive data movement, load spikes on **every** database, slow or unavailable reads.

## Consistent hashing: the hash ring

Put **both data and databases** on a circle.

1. Create a ring with a fixed number of points (say **0–99**; in reality usually **0 to 2³² − 1**).
2. Place databases on the ring, e.g. 4 DBs at **0, 25, 50, 75**.
3. To place a key: hash it, find that spot on the ring, **walk clockwise** to the first database.

```
                 0
               DB1
        75            25
       DB4    ring    DB2
               DB3
                50

  key hashes to 30 → walk clockwise → DB3 (at 50)
  key hashes to 80 → walk clockwise → wraps to DB1 (at 0)
```

### Adding a database

Add **DB5 at 90**:

- Only keys hashing to **75–90** move (they used to wrap to DB1 at 0).
- Everything else stays put.
- That's 15 of DB1's 25-unit span (~60% of DB1's data), or **~15% of all data** — vs. almost all of it with modulo.

### Removing a database

**DB2 (at 25) fails:**

- Only DB2's keys (**0–25**) move, to the next node clockwise: **DB3**.
- Everything else stays put.
- **New problem:** DB3 now has **2x the load** of DB1 and DB4.

## Virtual nodes

Place each database at **many points** on the ring by hashing variations of its name:

```
hash("DB1-vn1") → 20
hash("DB1-vn2") → 35
hash("DB1-vn3") → 65
...
```

Virtual nodes from different DBs end up **mixed around the ring**.

| Event | Without virtual nodes | With virtual nodes |
|---|---|---|
| **Node fails** | All its data goes to **one** neighbor (2x load) | Each vnode's data goes to a different neighbor → load spreads across **all** remaining nodes |
| **Node added** | Takes load from **one** neighbor only | Takes a small chunk from **many** nodes → balanced from the start |

More virtual nodes per database → more even distribution.

## Hot spots

Consistent hashing spreads **keys** evenly, not **traffic**. A Taylor Swift concert might get 100x the reads of any other event, all on one node.

| Fix | How |
|---|---|
| **Read replicas** (most common) | Replicate hot keys across nodes, load-balance reads |
| **Key salting** | Add a suffix (`taylor-swift-{0..9}`) so the key lands on several nodes; scatter reads and aggregate |
| **Adaptive rebalancing** | Watch traffic, move hot key ranges off busy nodes (complex; DynamoDB does it automatically) |

> **Key distinction for interviews:** virtual nodes fix **structural imbalance** (uneven keys). Replication and salting fix **workload imbalance** (uneven traffic).

## Data movement in practice

Consistent hashing says **where** data should live. It doesn't move terabytes instantly when a node dies.

- Real systems pair it with **replication**, so failures usually need **no data movement**:
  - **DynamoDB:** each partition replicated across **3 availability zones**; on failure, a replica is promoted via consensus (e.g. Raft).
  - **Cassandra:** replicates data to **N consecutive nodes** on the ring; reads go to surviving replicas.
- Data moves mainly during **planned changes** (adding capacity, permanently replacing a node). Even then, only a bounded fraction of keys moves.

## Real-world use

Applies to any cluster: databases, **caches**, **message brokers**, app servers.

| System | Approach |
|---|---|
| **Cassandra** | Consistent hashing ring |
| **DynamoDB** | Consistent hashing under the hood for partition placement |
| **CDNs** | Pick which edge server caches which content |
| **Redis Cluster** | **Not** a ring: **16,384 fixed hash slots** via `CRC16(key) % 16384`, slot ranges assigned to nodes. Simpler to reason about, more coordination to rebalance. |

> **Ring vs fixed slots** is a real design trade-off worth mentioning.

The term is used loosely: some "consistent hashing" systems really use fixed slot ranges (per Kleppmann, *Designing Data-Intensive Applications*). The core idea is **minimizing data movement when rebalancing**.

## In interviews

**Most interviews:** using DynamoDB / Cassandra? Just say they use consistent hashing (or a form of it) under the hood. Don't go deeper.

**Infrastructure interviews** (design a distributed database / cache / message broker) — be ready to explain:

1. Why consistent hashing beats modulo sharding.
2. How virtual nodes balance load.
3. How node failures and additions are handled.
4. How hot spots arise and how to fix them (replication, key salting).
5. How consistent hashing works with replication for fault tolerance.

## Cheat sheet

| Topic | Remember |
|---|---|
| Problem | `hash % N` remaps almost every key when N changes |
| Fix | Hash ring: hash key, walk **clockwise** to the first node |
| Add node | Only keys between it and its counter-clockwise neighbor move |
| Remove node | Only its keys move, to the next node clockwise |
| Virtual nodes | Many points per node → even load on failure and on add |
| Hot spots | Ring balances keys, not traffic → replicas, salting, adaptive rebalancing |
| Failures in practice | Replication means a failed node usually moves no data |
| Alternative | Redis Cluster's 16,384 fixed hash slots |
| Interview depth | Mention it by default; go deep only for infra design questions |
