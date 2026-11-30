# ZooKeeper

> **Why it matters:** Distributed systems need a few servers to **agree** on small, critical facts: which servers are alive, who the leader is, and who owns a given user or shard. Apache ZooKeeper is a **coordination service** that stores this metadata reliably and **notifies servers when it changes**. In interviews it shows up as "the thing that tracks the server list / leader / shard map".

## What it is (and isn't)

| ✅ Is | ❌ Isn't |
|---|---|
| Small, strongly consistent key-value store (a tree of paths) | A general-purpose database |
| Source of truth for **config, membership, leadership, locks** | Built for large data (each znode ≤ ~1MB, usually bytes to KBs) |
| Read-heavy, low-latency | Built for high write throughput (every write goes through the leader) |

## Data model: znodes

A filesystem-like tree. Each node (a **znode**) holds a small blob of data and can have children.

```
/
├── config
│   └── db_url            "postgres://..."
├── servers               (membership)
│   ├── server-1          ephemeral, "10.0.0.1:8080"
│   └── server-2          ephemeral, "10.0.0.2:8080"
└── election
    ├── n_0000000001      ephemeral + sequential  ← lowest = leader
    └── n_0000000002
```

| Znode type | Behavior | Used for |
|---|---|---|
| **Persistent** | Lives until it's deleted | Config, shard maps |
| **Ephemeral** | **Deleted automatically when the creator's session dies** | Liveness, membership |
| **Sequential** | ZooKeeper appends an increasing counter to the name | Ordering, leader election, fair locks |

**Watches:** a client can set a one-time watch on a znode and gets notified when it changes. This lets servers react to changes without polling.

## How it works

```
        ┌──────── ZooKeeper ensemble (3 or 5 nodes) ────────┐
        │   Follower  ◀──  Leader  ──▶  Follower            │
        └──────▲───────────────▲──────────────▲─────────────┘
               │ sessions      │              │
           App server 1   App server 2   App server 3
```

- **Ensemble:** an odd number of nodes (3 or 5). One node is the **leader**, the others are **followers**.
- **Writes** go to the leader and commit once a **majority (quorum)** acknowledges them. ZooKeeper uses the **ZAB** consensus protocol, which is similar to Raft/Paxos. A 5-node ensemble survives 2 failures.
- **Reads** are served locally by any node. They're fast but can be slightly stale. Call `sync()` first if you need the latest value.
- **Guarantees:** writes are linearizable, each client sees its own operations in FIFO order, and every client sees updates in the same order.
- **Sessions + heartbeats:** each client keeps a session alive with heartbeats. If the heartbeats stop, the session expires and its **ephemeral znodes disappear**.
- **CAP:** ZooKeeper is **CP**. A minority partition stops accepting writes. See [CAP Theorem](../fundamentals/10_cap_theorem.md).

## Common use cases

| Use case | Recipe |
|---|---|
| **Service discovery / membership** | Each server creates an ephemeral `/servers/<id>`. Others watch `/servers` and the list stays current automatically |
| **Leader election** | Each candidate creates an ephemeral + sequential znode. **Lowest number wins.** Each candidate watches only the znode just ahead of it, which avoids a herd of notifications when the leader dies |
| **Distributed lock** | Same recipe as leader election. Holding the lowest node means holding the lock. If the holder crashes, its session ends and the lock is released |
| **Config management** | Store config in a persistent znode. Servers watch it and reload on change |
| **Shard / partition assignment** | Store the `shard → server` map or the hash-ring membership. Routers watch it. Used for routing in [Real-time Updates](../patterns/5_real_time_updates.md) |

**Real-world users:** Kafka (older versions; newer ones replace it with built-in **KRaft**), HBase, Hadoop, Solr.

## Limitations

- **Write throughput is limited**, because every write goes through one leader and a quorum. Never put per-request or per-user high-churn data in it.
- **Small data only.** Store pointers and metadata, not payloads.
- **Operational overhead:** it's another cluster to run, and expired sessions or GC pauses can cause false failovers.
- **Watches fire once.** You must re-register them, and you can miss changes in between, so re-read state after every notification.

## Alternatives

| Tool | Notes |
|---|---|
| **etcd** | Raft-based key-value store with similar guarantees. Backs **Kubernetes**. Simpler API (leases instead of ephemeral nodes). The most common modern pick |
| **Consul** | Service discovery + health checks + key-value store |
| **Redis locks** | Faster and simpler, but **not strongly consistent**. Fine for efficiency locks, risky for correctness |

## In interviews

- Bring it up when the design needs **membership, leader election, or a shard map**: *"Servers register ephemeral nodes in ZooKeeper; the router watches the list and recomputes the hash ring."*
- Say **why** it's appropriate: it's strongly consistent, ephemeral nodes detect failures automatically, and watches push changes.
- Make it clear that it's for **metadata only**. The actual traffic doesn't flow through it.
- "ZooKeeper or etcd" is an acceptable answer. Interviewers care about the role it plays, not the brand.

## Cheat sheet

| Concept | One-liner |
|---|---|
| Znode | Small data node in a tree |
| Ephemeral | Disappears when the client dies, used for liveness |
| Sequential | Auto-incrementing suffix, used for ordering, elections, locks |
| Watch | One-time change notification |
| Ensemble | 3 or 5 nodes, writes need a majority |
| ZAB | Its consensus protocol (Raft/Paxos family) |
| CAP | CP |
| Alternative | etcd |
