# ZooKeeper

Notes from Hello Interview — Key Technologies — ZooKeeper.

> **Why it matters:** Distributed systems need servers to **agree** on small, critical facts: which servers are alive, who the leader is, and which server owns a given user or shard. Apache ZooKeeper (2008) is a **coordination service** that stores this metadata reliably and **notifies servers when it changes**. In interviews it shows up as "the thing that tracks the server list / leader / shard map".

> **Study tip:** ZooKeeper is old, and newer tools (etcd, Consul, KRaft) often replace it. Learn it anyway. Its primitives (ephemeral nodes, sequential nodes, watches, quorum writes) explain how **every** coordination service works.

| ✅ Is | ❌ Isn't |
|---|---|
| Small, strongly consistent store shaped like a filesystem tree | A general-purpose database |
| Source of truth for **config, membership, leadership, locks** | Built for large data (each znode ≤ ~1MB, usually bytes to KBs) |
| Read-heavy (~10:1 reads to writes), low-latency | Built for high write throughput (every write goes through one leader) |

## Motivating example: a chat app

Alice and Bob are chatting. Each step "fixes" scaling and creates a new coordination problem.

| Step | Setup | New problem |
|---|---|---|
| 1 | **One server.** Everyone connects to it, routing is in memory | Doesn't scale |
| 2 | **Two servers.** Alice is on S1, Bob is on S2 | How does S1 know where Bob is? |
| 3 | **Database** stores `user → server` | Single point of failure, a lookup on every message, a hot bottleneck |
| 4 | **Cache** the DB lookups | Stale cache: Bob moves to S3, but S1 still sends to S2 and messages are lost |
| 5 | **Servers broadcast** changes to each other | n² connections, which doesn't scale to 100s of servers |
| 6 | **Heartbeats** detect dead servers | Network partitions: some servers think S2 is dead, others think it's alive. The views are inconsistent |

Service discovery, config sharing, failure detection, leader election and consensus are all hard to get right by hand. **ZooKeeper solves them in one place:**

```
   Alice                         Bob
     │                            │
 Chat Server 1               Chat Server 2
     │  ▲                         │  ▲
     │  │ watch notifications     │  │
     ▼  │                         ▼  │
 ┌──────────────── ZooKeeper ────────────────┐
 │ 1. register servers  2. map users→servers │
 │ 3. track liveness    4. push changes      │
 └───────────────────────────────────────────┘
```

## Core concepts

ZooKeeper is like a **synchronized metadata filesystem**: every connected server sees the same view of the data.

### Data model: znodes

A tree of paths (like `/chat-app/config`). Each node (a **znode**) holds a **small** blob of data plus metadata (such as a version number), and can have children. There are usually **lots of znodes with little data in each**.

| Znode type | Behavior | Used for |
|---|---|---|
| **Persistent** | Lives until it's explicitly deleted | Config, shard maps |
| **Ephemeral** | **Deleted automatically when the creator's session ends** (disconnect or timeout) | Liveness, membership, "who's online" |
| **Sequential** | ZooKeeper appends a monotonically increasing counter to the name | Ordering, leader election, fair locks |

Ephemeral and sequential can be combined (`-e -s`). That combination is the basis of elections and locks.

```bash
# Persistent: config
create /chat-app/config/max_message_size "1024"

# Ephemeral: Server 2 registers itself, then Bob connects to it
create -e /chat-app/servers/server2 "192.168.1.102:8080"
create -e /chat-app/users/bob "server2"
# If Server 2 crashes, both nodes disappear automatically

# Sequential: ordered messages
create -s /chat-app/channels/global/msg- "Alice: Hello everyone!"
# -> /chat-app/channels/global/msg-0000000001
```

The chat app's tree:

```
/chat-app
├── servers
│   ├── server1        ephemeral   "192.168.1.101:8080"
│   ├── server2        ephemeral   "192.168.1.102:8080"
│   └── server3        ephemeral   "192.168.1.103:8080"
├── users
│   ├── alice          ephemeral   "server1"
│   └── bob            ephemeral   "server2"
└── config
    ├── max_users      persistent  "10000"
    └── message_rate   persistent  "100/sec"
```

To route Alice → Bob, Server 1 reads `/chat-app/users/bob`, sees `server2`, and forwards the message there.

> **At real scale**, don't create a znode per user. With millions of users online, that's far too much churn. Instead, register only **servers** in ZooKeeper and map users to servers with **[consistent hashing](../fundamentals/09_consistent_hashing.md)** on the user ID. ZooKeeper then tracks a few hundred servers, and ephemeral nodes still detect failures quickly.

### Ensemble and server roles

ZooKeeper runs on a cluster called an **ensemble**, usually **3, 5 or 7** nodes. An odd number makes majority decisions clean.

```
        ┌──────── ZooKeeper ensemble ────────┐
        │  Follower ◀── Leader ──▶ Follower  │
        └─────▲───────────▲───────────▲──────┘
              │ sessions  │           │
        Chat Server 1  Chat Server 2  Chat Server 3
```

| Role | Does |
|---|---|
| **Leader** | Processes **all writes** and orders them |
| **Followers** | Replicate the leader's writes and **serve reads** |

- The ensemble keeps working as long as a **majority (quorum)** is up. Tolerated failures = ⌊(n − 1) / 2⌋, so a 3-node ensemble survives 1 failure and a 5-node ensemble survives 2.
- Clients get the **full list** of ensemble addresses and connect to **one** server at a time. If that server dies, the client moves to another one and keeps its session.

```python
from kazoo.client import KazooClient

zk = KazooClient(hosts="zk1:2181,zk2:2181,zk3:2181", timeout=3.0)
zk.start()
```

### Watches: knowing when things change

A **watch** is a one-time subscription to a znode. ZooKeeper **pushes** a notification when the znode changes, so clients don't have to poll.

| Watch set by | Fires on |
|---|---|
| `get_data` / `exists` | That znode's data changes, or the znode is created or deleted |
| `get_children` | A child is added or removed (not when a child's data changes) |

Without watches, every chat message would need a ZooKeeper lookup, and ZooKeeper would become the bottleneck. With watches, each server **keeps a local cache** of the routing table and updates it only when notified:

```python
routing_table = {}


def watch_user(user: str) -> None:
    """Cache the user's server and re-watch for future changes."""

    @zk.DataWatch(f"/chat-app/users/{user}")
    def on_change(data, stat):
        if data is None:                 # znode deleted: user offline
            routing_table.pop(user, None)
            return False                 # stop watching
        routing_table[user] = data.decode()
        return True


# Bob reconnects to Server 3, and Server 3 updates his znode:
zk.set("/chat-app/users/bob", b"server3")
# -> Server 1's callback fires; routing_table["bob"] == "server3"
```

- **Watches fire once.** You must re-register after each notification. Kazoo's `DataWatch` / `ChildrenWatch` do this for you. Changes can happen between the notification and the re-register, so **always re-read state** when a watch fires.
- Only the servers that care about a znode get notified, so there's no n² broadcast.
- If Server 2 crashes, its session ends, its ephemeral nodes are deleted, and watchers are told that those users are offline.

> This is why ZooKeeper is a **coordination service**, not a database: it **notifies** systems of changes. It isn't meant to serve high-volume read traffic. Clients read from their local caches.

## Key capabilities

### 1. Configuration management

Store dynamic config in persistent znodes. Every service watches them, so **one write updates the whole fleet without restarts**.

```
/ecommerce/config
├── pricing_algorithm    "dynamic_v2"
├── discount_threshold   "50.00"
└── maintenance_mode     "false"
```

1. `set /chat-app/config/enable_reactions "true"`
2. All servers watching the znode get notified.
3. They reload the value and change behavior live.

You get real-time propagation, versioning (each znode has a version) and atomic updates.

- Use it for **runtime** values like feature flags and thresholds. Static config that only changes at deploy time belongs in files or env vars.
- In the cloud, managed options are often better: **AWS Systems Manager Parameter Store**, **Azure App Configuration**.

### 2. Service discovery

Instances register **ephemeral** znodes when they start. When an instance dies, its znode disappears.

```
/streaming/services
├── video-transcoder
│   ├── instance1   "10.0.0.1:8080"
│   └── instance2   "10.0.0.2:8080"
├── recommendation-engine
│   ├── instance1   "10.0.1.1:9000"
│   └── instance2   "10.0.1.2:9000"
└── payment-processor
    └── instance1   "10.0.2.1:5000"
```

To find a transcoder:

1. Read the children of `/streaming/services/video-transcoder`.
2. Connect to one of them, picking randomly or round-robin.
3. Set a **child watch** to hear about instances joining or leaving.

This gives you dynamic scaling, load balancing and health checking. Modern alternatives include **Consul**, **etcd**, **Kubernetes Services** and **AWS Cloud Map**. They use the same pattern.

### 3. Leader election

Use this when exactly **one** server should do a job, such as processing payments, scheduling jobs or sending global announcements.

1. Each candidate creates an **ephemeral + sequential** znode under `/election`.
2. **The lowest sequence number is the leader.**
3. Every other candidate watches the node **just before its own**, not the leader's node.
4. If the leader dies, its node disappears, the next candidate is notified, and it becomes the leader.

```bash
create -s -e /chat-app/leader/node- "server1"  # node-0000000001 ← leader
create -s -e /chat-app/leader/node- "server2"  # node-0000000002 watches ...01
create -s -e /chat-app/leader/node- "server3"  # node-0000000003 watches ...02
```

> **Why watch only your predecessor?** If everyone watched the leader, its death would wake **every** candidate at once (the **herd effect**). Watching only the predecessor wakes exactly one candidate.

Used by HBase (coordinating schema changes) and pre-KRaft Kafka (electing the controller broker).

### 4. Distributed locks

This is the same recipe as leader election. **Holding the lowest node means holding the lock.**

1. Each client creates an ephemeral + sequential znode under `/locks/<resource>`.
2. If its node is the lowest, it holds the lock. Otherwise it watches its predecessor.
3. To release the lock, the client deletes its node. **If the client crashes, its session ends and the lock is released automatically.**

```bash
create -s -e /chat-app/locks/send_message- "client1"  # ...01 → holds lock
create -s -e /chat-app/locks/send_message- "client2"  # ...02 → waits
delete /chat-app/locks/send_message-0000000001          # client2 notified
```

Good for resource allocation, concurrency control and clustered scheduling. It's **not** good for high-frequency locking (hundreds of locks per second).

| Pick | When |
|---|---|
| **Redis lock** | High frequency, short-lived locks, performance matters (Ticketmaster seat holds, Uber driver matching) |
| **ZooKeeper lock** | **Correctness beats speed** (financial operations), **long-lived** locks (hours), or **hierarchical** locks. Ephemeral nodes handle a crashed holder without fragile TTL and heartbeat tuning |

## How ZooKeeper works (under the hood)

> You probably won't need this in an interview, but the concepts (consensus, quorum, write-ahead logs) apply everywhere. Skip it if you're short on time.

### Consensus with ZAB

The irony: ZooKeeper solves coordination for others, but first it has to coordinate **itself**. It does this with **ZAB (ZooKeeper Atomic Broadcast)**, which is in the same family as Paxos and Raft. ZAB predates Raft.

| Phase | What happens |
|---|---|
| **1. Leader election** | Nodes vote. The node with the **most up-to-date transaction history** wins, and ties go to the **highest server ID**. This is the opposite of the app-level recipe above, where the *lowest* sequence number wins |
| **2. Atomic broadcast** | All writes go to the leader. The leader **proposes** to the followers, waits for a **majority to persist** the write, then **commits** it |

```
 write ──▶ Leader ── propose ──▶ Followers
             ▲                       │
             └──── ack (majority) ───┘
           commit + reply to client
```

When Server 2 registers Bob:

1. Server 2 → leader: "create `/chat-app/users/bob` = `server2`"
2. Leader → followers: proposal
3. Followers → leader: "persisted" (a majority is needed)
4. Leader → Server 2: success

### Consistency guarantees

| Guarantee | Meaning |
|---|---|
| **Sequential consistency** | A client's updates are applied in the order it sent them |
| **Atomicity** | An update fully succeeds or fully fails. There are no partial updates |
| **Single system image** | A client sees the same view whichever server it connects to (once that server has synced) |
| **Durability** | Once an update is applied, it persists until it's overwritten, even across crashes |
| **Timeliness** | A client's view is up to date within a bounded time |

Writes are **linearizable** because there's one leader with a total order. **Reads from followers can be stale.** Call **`sync()`** before reading if you need the latest value.

**CAP:** ZooKeeper is **CP**. A minority partition stops accepting writes. See [CAP Theorem](../fundamentals/10_cap_theorem.md).

### Reads vs writes

| Op | Path | Cost |
|---|---|---|
| **Read** | Any server answers from its **in-memory** copy | Cheap and fast. It scales by adding followers, but can be stale |
| **Write** | Leader → quorum → commit | Expensive. It's serialized through a single leader |

### Sessions

Sessions are how ZooKeeper detects failures, and they're what make ephemeral nodes work.

| Stage | What happens |
|---|---|
| **Establish** | The client connects and gets a session with a timeout (typically **10–30s**) |
| **Heartbeat** | The client pings periodically to keep the session alive |
| **Recover** | If the client loses its server, it reconnects to **another** ensemble node before the timeout, and the session, ephemeral nodes and watches all survive |
| **Expire** | No heartbeat within the timeout: **all of the client's ephemeral nodes are deleted** and its watches are removed |

> **Session timeout tradeoff:** If it's too short, network blips and GC pauses cause false failovers. If it's too long, real failures take a long time to detect.

### Storage

- **Transaction log (WAL):** every write is **fsynced to disk before ZooKeeper acknowledges it**, so an acknowledged write is never lost. This is the **most performance-critical** part. Give the log a **dedicated disk**.
- **Snapshots:** periodic dumps of the in-memory tree. To recover, ZooKeeper loads the latest snapshot and replays the log after it.
- **Avoid swapping.** Requests are processed strictly in order, so one request that hits swap stalls every request behind it. Size the JVM heap carefully.

### Handling failures

| Failure | Result |
|---|---|
| **Follower dies** | Nothing visible to clients while a quorum remains |
| **Leader dies** | ZAB elects a new leader automatically (most up-to-date node, then highest ID) |
| **Network partition** | Only the **majority side** accepts writes. If no side has a majority, writes stop. This prevents **split-brain** |
| **Client dies** | Its session expires and its ephemeral nodes are deleted, which notifies the watchers |

When chat Server 2 crashes:

1. Server 2's session times out after 10–30s.
2. Its ephemeral nodes are deleted: `/chat-app/servers/server2` and every `/chat-app/users/X` it created.
3. Watchers are notified and mark those users offline in their routing tables.
4. A replacement server starts, opens a new session and registers itself.

## ZooKeeper in the modern world

**Still used by:** the Apache ecosystem (HBase, Hadoop, SolrCloud, Storm, NiFi, Pulsar) and ClickHouse (replication coordination, distributed DDL, metadata).

**The trend is moving away from it.** **Kafka replaced ZooKeeper with KRaft** (built-in Raft) to cut operational complexity, remove a scaling bottleneck and drop an extra failure point. More systems now **embed consensus** instead of depending on an external coordination service.

### Alternatives

| Tool | Notes |
|---|---|
| **etcd** | Raft-based key-value store with similar guarantees and HTTP/JSON + gRPC APIs. Backs **Kubernetes**. Uses leases instead of ephemeral nodes. **The most common modern pick** |
| **Consul** | Service discovery + health checks + key-value store. It can also reconfigure load balancers and firewalls automatically as services change |
| **Cloud managed** | AWS Parameter Store, Azure App Configuration, AWS Cloud Map (discovery), **Amazon MSK** (managed Kafka, which runs ZooKeeper for you). Little to operate |
| **Redis locks** | Faster and simpler, but **not strongly consistent**. Fine for efficiency locks, risky when correctness depends on the lock |

### Limitations

- **Hot spots:** many clients watching the same znode means notification storms. Picture millions of users coming online at once.
- **Write throughput:** every write goes through one leader and a quorum. Never put per-request or high-churn data in it.
- **Memory-bound:** the whole dataset must fit in RAM. Keep znodes under 1MB and store pointers, not payloads.
- **Operationally heavy:** JVM tuning, disk layout, and monitoring timeouts and connections. *"ZooKeeper is simple to use but complex to operate."*

## When to use ZooKeeper in an interview

> It **rarely** should be the first thing you reach for. Modern load balancers and built-in service discovery cover most designs. Bring it in for **deep infrastructure** designs or when you need real coordination across servers.

### Smart routing (Staff+ / distributed-systems-heavy Senior)

For **live comments** or **live chat** (see [FB Live Comments](../practice_questions/4_fb_live_comments.md) and [Real-time Updates](../patterns/5_real_time_updates.md)), you want everyone in the **same room or stream on the same server**. That limits cross-server fan-out and the number of pub/sub topics each server subscribes to.

```
 client ──▶ API gateway ──"which server for room X?"──▶ ZooKeeper
                │                                   (room → servers,
                └──── SSE / WebSocket ──▶ Chat server    capacity)
```

- Each server registers its **capacity and the rooms it handles**.
- The gateway looks up (and caches, via watches) the right server for a user's room.
- When a hot room's servers fill up, ZooKeeper coordinates adding another server to that room.

### Infrastructure designs

For **"Design a distributed message queue"** or **"Design a distributed task scheduler"**, ZooKeeper is the system's consensus **brain**, the role it played in pre-KRaft Kafka:

```
 Producers ──▶ [Broker][Broker][Broker] ──▶ Consumers
                   ▲      ▲      ▲
                   └── ZooKeeper ┘
            membership, partition leaders, topic config
```

| Need | ZooKeeper recipe |
|---|---|
| Broker membership | Ephemeral `/brokers/<id>` |
| Topic metadata | Persistent znodes (partition count, replication factor) |
| Partition leader | Leader election per partition |
| Consumer groups | Membership and assignments stored in znodes. Rebalance when members change |
| Broker failure | Session expires → znode disappears → partitions are reassigned |

### Durable / hierarchical locks

Use it when locks have **parent–child structure**, like locking a directory and then its files in a distributed filesystem. Watches across the whole lock tree make **ordered acquisition and deadlock prevention** possible in a way Redis can't easily match.

### Talking points

- *"Servers register ephemeral nodes in ZooKeeper; the router watches the list and recomputes the hash ring."*
- Say **why** it fits: it's strongly consistent, ephemeral nodes detect failures automatically, and watches push changes.
- Make it clear it holds **metadata only**. The actual traffic never flows through it.
- "ZooKeeper or etcd" is a fine answer. Interviewers care about the **role**, not the brand.

## Summary

ZooKeeper is a distributed coordination service with a simple filesystem-like API: **znodes**, **watches** and **sessions**. On top of those it gives you **config management, service discovery, leader election and distributed locks**, backed by ZAB quorum writes. Newer tools (etcd, Consul, KRaft, cloud services) often replace it, but its patterns are fundamental. Only reach for it in an interview when the design truly needs coordination across many servers.

## Cheat sheet

| Concept | One-liner |
|---|---|
| Znode | Small data node in a tree (≤ 1MB) |
| Persistent | Lives until it's deleted. Used for config and shard maps |
| Ephemeral | Disappears when the session dies. Used for liveness and membership |
| Sequential | Auto-incrementing suffix. Used for ordering, elections and locks |
| Watch | **One-time** push notification. Re-register it and re-read state |
| Ensemble | 3, 5 or 7 nodes. Writes need a majority. Survives ⌊(n−1)/2⌋ failures |
| Leader / follower | Leader orders all writes. Followers serve reads |
| ZAB | Its consensus protocol (Paxos/Raft family): propose → majority ack → commit |
| Reads | Local and fast, possibly stale. Use `sync()` for the latest value |
| Session timeout | 10–30s. Trades false failovers against slow failure detection |
| Election / lock | Ephemeral + sequential. Lowest wins. Watch your predecessor (avoids the herd effect) |
| CAP | CP |
| Durability | fsynced WAL + snapshots |
| Limits | Write throughput, memory-bound, hot watches, hard to operate |
| Alternatives | etcd (k8s), Consul, KRaft, cloud-managed services |
| Use in interviews | Deep infra (message queue, scheduler), smart routing, hierarchical locks |
