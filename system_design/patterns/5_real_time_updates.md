# Real-time Updates

Notes from Hello Interview — Part 2: The Patterns — Real-time Updates.

> **Why it matters:** Chat, live dashboards, collaborative editing, ride tracking: users expect to see changes **the moment they happen**. Plain HTTP is request → response → close, so the server can't push to the client on its own. This pattern covers how to get low-latency updates out to clients without crushing your infrastructure.

Problems using this pattern: Ticketmaster, Uber, WhatsApp, Robinhood, Google Docs, Strava, Online Auction, FB Live Comments, Online Chess, ChatGPT, Flash Sale.

## The two hops

Every real-time design has to solve **two separate problems**:

```
 Update source ──(hop 2)──> Server ──(hop 1)──> Client
                 how does the        how do updates
                 server find out?    reach the client?
```

| Hop | Question | Options |
|---|---|---|
| **1. Server → Client** | How do updates reach the client? | Simple polling, long polling, SSE, WebSockets, WebRTC |
| **2. Source → Server** | How does the server get triggered when something changes? | Pull via polling, push via consistent hashing, push via pub/sub |

Solve each hop separately. The trade-offs are different, but the two choices have to fit together.

## Networking refresher

For more detail, see [Networking Essentials](../fundamentals/03_networking_essentials.md).

| Layer | Protocols | What it gives you |
|---|---|---|
| **L3: Network** | IP | Routing and addressing. Best effort: packets can be lost, duplicated, or reordered |
| **L4: Transport** | TCP, UDP | **TCP**: connection-oriented, reliable, ordered, but costs setup time and state. **UDP**: connectionless, no guarantees ("spray and pray") |
| **L7: Application** | DNS, HTTP, WebSockets, WebRTC | Higher-level protocols built on top of TCP/UDP |

### Request lifecycle (simple HTTP)

```
Client                                  Server
  │── DNS lookup (domain → IP) ──────────>
  │── SYN ──────────────────────────────>│
  │<───────────────────────────── SYN-ACK│   TCP 3-way handshake
  │── ACK ──────────────────────────────>│
  │── HTTP GET ─────────────────────────>│
  │<──────────────────────── HTTP response│
  │── FIN / ACK / FIN / ACK ────────────>│   4-way teardown
```

**Two takeaways for interviews:**

- **Every round trip adds latency**, including the ones that only set up the connection.
- **A TCP connection is state** that both sides must hold. Without HTTP keep-alive, you pay the setup cost on every request.

### L4 vs L7 load balancers

| | **L4 load balancer** (e.g. AWS NLB) | **L7 load balancer** (e.g. AWS ALB) |
|---|---|---|
| Operates on | TCP/UDP: IPs and ports | HTTP: URL, headers, cookies |
| Connection | Behaves like one TCP connection straight from client to server | **Terminates** the client connection and opens new ones to backends |
| Routing smarts | None, no packet inspection | Content-based routing, sticky sessions via cookies |
| Speed | Fast, cheap | More CPU-intensive |
| Best for | **WebSockets** and other persistent connections | HTTP-based approaches like **long polling** |

- **L4 mental model:** as if the client picked a random backend and opened a TCP connection straight to it. Every request in that TCP session hits the same server, which is exactly what persistent connections need.
- **L7 example:** send `/api/*` to one server pool and web pages to another (API-gateway-like), or pin a user to a server with a cookie. The backend TCP connection is just plumbing for forwarding HTTP, so it is **not** tied to the client's connection.

> Some L7 LBs support WebSockets, but support is spotty. Default answer: **L4 for WebSockets, L7 for HTTP-based approaches.**

## Hop 1: Server → Client protocols

Running example: a chat app where users need new messages for their rooms.

### Simple polling (the baseline)

The client asks "anything new?" on a fixed interval.

```js
setInterval(async () => {
  const res = await fetch('/api/updates');
  processData(await res.json());
}, 2000);
```

| Pros | Cons |
|---|---|
| Dead simple, stateless | Latency up to the poll interval plus request time |
| No special infra | Wastes bandwidth and requests when nothing changed |
| **Quick to explain** (underrated) | Expensive with many clients |

- **Use when:** you aren't latency sensitive (an update every 2–5s is fine) or the window that needs updates is short.
- **Interview tips:**
  - Ask whether real-time is actually required. *"I'll start with simple polling so I can focus on X, and we can upgrade if needed."* Check with the interviewer first, in case they want WebSockets.
  - Expect the two usual objections: **too slow** or **too inefficient**. Justify why your poll interval is good enough for the product.
  - Reduce overhead with an **HTTP keep-alive longer than the poll interval**, so you set up the TCP connection once instead of on every poll.

### Long polling (the easy upgrade)

The client sends a request and the server **holds it open until there's data** (or a timeout). The server responds, and the client immediately sends the next request.

```
Client ──req──>  Server waits ...  <──resp (data)──  Client ──req──> ...
```

```js
while (true) {
  try {
    const res = await fetch('/api/updates');
    processData(await res.json());
  } catch (e) {
    await new Promise(r => setTimeout(r, 1000)); // back off on error
  }
}
```

**Latency gotcha with bursty updates.** Assume 100ms one-way latency and two updates 10ms apart:

- Update 1 arrives **~100ms** after it happened.
- Update 2 arrives up to **~290ms** after it happened: 90ms for response 1 to finish, 100ms for the new request, 100ms for the response.

| Pros | Cons |
|---|---|
| Plain HTTP, works everywhere | Extra latency between back-to-back updates |
| Easy, no special infra | HTTP overhead on every update |
| Stateless server side | Long-hanging requests make monitoring harder |
| | Browsers cap concurrent connections per domain |

- **Use when:** updates are infrequent and you want near real-time with minimal complexity. A classic case is waiting for an async job to finish, like **payment status** before showing the success page.
- **Interview tips:** state the hold timeout (**15–30s** is common). Every hop in between must allow it. Don't let the LB cut the request at 30s while the server holds it for 60s.

### Server-Sent Events (SSE): one-way streaming

One long-lived HTTP response that the server **streams in chunks** (`Transfer-Encoding: chunked` instead of `Content-Length`). The server keeps writing events as they happen.

```js
// Client: built into browsers
const es = new EventSource('/api/updates');
es.onmessage = (e) => updateUI(JSON.parse(e.data));

// Server (Express)
app.get('/api/updates', (req, res) => {
  res.setHeader('Content-Type', 'text/event-stream');
  res.setHeader('Cache-Control', 'no-cache');
  res.setHeader('Connection', 'keep-alive');
  const send = (d) => res.write(`data: ${JSON.stringify(d)}\n\n`);
  dataSource.on('update', send);
  req.on('close', () => dataSource.off('update', send));
});
```

| Pros | Cons |
|---|---|
| Built into browsers (`EventSource`) | **One-way only** (server → client) |
| **Automatic reconnection** | Some proxies/LBs **buffer** streamed responses, which silently blocks the stream and is painful to debug |
| Plain HTTP | Browser per-domain connection limits |
| No setup/teardown per update, so no burst-latency problem | Long requests make monitoring harder |

- **Use when:** the server pushes and the client rarely sends. The most popular example today is **AI chat apps streaming tokens**. Pair it with normal HTTP POSTs for the occasional client write.
- **Interview tips:**
  - Connections are often short-lived (30–60s), so explain reconnection.
  - SSE has a **Last-Event-ID**. On reconnect the client sends the last ID it saw, and the server replays what was missed. `EventSource` handles this for you.
  - Most interviewers won't dig into SSE infra details, except possibly for frontend-heavy roles.

### WebSockets: full duplex

Starts as HTTP, then **upgrades** the same TCP connection to the WebSocket protocol, so you can reuse cookies and headers for auth. After that, **both sides send messages** (opaque blobs: JSON, Protobuf, anything) until someone closes the connection. Think of it as a TCP connection that browsers can open easily.

```js
// Client
const ws = new WebSocket('ws://api.example.com/socket');
ws.onmessage = (e) => handleUpdate(JSON.parse(e.data));
ws.onclose = () => setTimeout(connectWebSocket, 1000); // reconnect

// Server (Node ws)
wss.on('connection', (ws) => {
  ws.on('message', (m) => processMessage(JSON.parse(m)));
  dataSource.on('update', (d) => ws.send(JSON.stringify(d)));
});
```

**Extra challenges with a stateful connection:**

- **Infra:** every hop must support WebSockets. Prefer an **L4 LB**.
- **Deployments:** a restart drops connections. The simpler option is to sever them and let clients reconnect, but clients must then **catch up on missed updates**.
- **Load balancing:** connections are sticky for their whole lifetime, so you can't rebalance them freely. Use a **least-connections** strategy.

**Reference architecture.** Terminate WebSockets early in a dedicated service so everything behind it stays stateless:

```
User ──> L4 LB ──> WebSocket Service ──> Driver Service (stateless)
                   (owns connections,     (business logic,
                    rarely redeployed)     scales independently)
```

| Pros | Cons |
|---|---|
| Full duplex (read and write) | More complex to build |
| Low per-message overhead (no HTTP headers) | Needs WebSocket-aware infra |
| Great for **high-frequency** messages | Stateful, which complicates scaling and LB |
| Wide browser support | You must handle reconnection |

- **Use when:** you need **high-frequency, bidirectional** traffic (chat, games, collaborative editing).
- **Common mistake:** reaching for WebSockets too early. If writes are infrequent, **SSE plus HTTP POST** is usually enough.
- **Interview tips:** cover connection management, reconnection, deploys, hotspots, and **minimizing how far state spreads** through the system (a senior/staff signal). Keep WebSocket servers thin and move heavy work to other services.

### WebRTC: peer-to-peer

Browsers connect **directly to each other**. Servers are only used to help them find and reach each other.

**Why it needs helpers:** most clients sit behind **NAT** and don't accept inbound connections, so two peers usually can't just dial each other. STUN and TURN work around that.

| Component | Role |
|---|---|
| **Signaling server** | Peers discover each other and exchange connection info (ICE candidates). It is itself a real-time system, usually WebSocket or SSE |
| **STUN** | NAT traversal ("hole punching") so a peer can find its public address and port |
| **TURN** | Relay fallback when peers can't connect directly |

```
1. Client A, B ──> Signaling server   (discover peers)
2. Client A, B ──> STUN               (find public address/port)
3. Exchange connection info via signaling
4. A <══════ direct P2P ══════> B     (TURN relay if that fails)
   periodically refresh connection info
```

| Pros | Cons |
|---|---|
| Direct, lowest latency | Most complex setup (more than WebSockets) |
| **Lower server cost** | Needs signaling, STUN, and TURN |
| Native audio/video | NAT/firewall issues, slow connection setup |

- **Use when:** **video/audio calls**, screen sharing, gaming. Also useful to **offload server load** when clients talk to each other a lot. Canva uses it for cursor/presence, and P2P doc editing uses it with **CRDTs**.
- **Chat example:** connect to the signaling server over a WebSocket to find others in the room, then broadcast messages directly to each peer.
- **Interview tips:**
  - Only use it when the reason is obvious: video/audio, or scale that forces clients to talk directly.
  - Watch for "cute" constraints (e.g. *"must run on a Raspberry Pi"*) that hint at P2P, but tread carefully.
  - Explain how peers eventually **sync back to a central server**, since almost every design needs to persist something.

### Choosing a hop 1 protocol

```
Latency sensitive?
 ├─ No ──> Simple polling
 └─ Yes ─> Frequent, bidirectional?
            ├─ No ──> SSE
            └─ Yes ─> Peer-to-peer / audio-video?
                       ├─ No ──> WebSocket
                       └─ Yes ─> WebRTC
```

| | Latency | Direction | Infra lift | Sweet spot |
|---|---|---|---|---|
| **Simple polling** | Poll interval | Client pulls | None | Not latency sensitive |
| **Long polling** | Near real-time | Server → client | None (watch timeouts) | Infrequent updates, waiting on async jobs |
| **SSE** | Real-time | Server → client | Streaming-friendly proxies | Feeds, dashboards, LLM tokens |
| **WebSocket** | Real-time | **Both** | L4 LB, connection mgmt | Chat, games, collab editing |
| **WebRTC** | Lowest | Peer ↔ peer | Signaling, STUN, TURN | Audio/video, P2P |

## Hop 2: Source → Server (the trigger)

Updates are produced somewhere (another user's edit, a driver's location, a chat message). How does the server holding the client's connection find out?

### Pull via polling

The source writes updates to a **DB**. Clients poll, and each poll is the trigger.

```
Update source ──write──> DB <──query── Server <──poll── Client
```

*"Give me messages in room X with timestamp > my last seen."*

| Pros | Cons |
|---|---|
| Dead simple | High latency |
| **State lives only in the DB** | Wasted DB load when polls far outnumber updates |
| Producer and consumer fully decoupled | |

- **Use when:** responsiveness is nice to have but not critical.
- **Interview tips:** cover how updates are stored and queried. **Do the math:** 1M clients polling every 10s is **100k reads/s**.

### Push via consistent hashing

With persistent connections (long polling, SSE, WebSockets), each client is attached to **one specific server**. To push to User C, you need to know **which server holds C's connection**.

**Fix: make server ownership deterministic.**

**Step 1: simple hashing.** `server = hash(user_id) % N`. A coordination service (**ZooKeeper** or **etcd**) tracks N and server addresses.

```
Connect:
  Client ──> any server ──"you belong on Server 2"──> Client ──> Server 2
                 │                                              (stores user → conn)
                 └── reads server list from ZooKeeper

Send:
  Update server ──hash(C) % N = 2──> Server 2 ──conn #432──> User C
```

**Problem:** changing N remaps **almost every user**, so nearly everyone reconnects.

**Step 2: consistent hashing.** Put servers and users on a **hash ring**. Each user maps to the next server clockwise. Adding or removing a server only moves users in **that server's segment**. See [Consistent Hashing](../fundamentals/09_consistent_hashing.md).

| Pros | Cons |
|---|---|
| Predictable owner per user/entity | Complex to implement correctly |
| Minimal churn when scaling | Needs a coordination service |
| Works well with **heavy per-connection state** | Every server needs routing info |
| | A server failure loses that connection state |

- **Use when:** each connection carries **expensive server-side state**. Example: **Google Docs**, where a doc's loaded state, pending ops, and collaborators live on one server. That state lives in exactly one place, and scaling only rebuilds it for a small slice of users.
- **Don't use when:** you're just passing small messages with little state. Use **pub/sub** instead, so state lives in the pub/sub service and endpoint servers stay interchangeable.
- **Interview tips:** the follow-up is usually *"what happens when you scale?"* Walk through it:
  1. Signal the start of the scaling event and record both old and new assignments.
  2. Gradually disconnect clients and let them reconnect to their new server.
  3. While transitioning, **send messages to both old and new servers**.
  4. Signal the end and update the coordination service.
- Also discuss **initial discovery**: clients knowing the topology, redirect-on-connect, or a lookup service (which can become a bottleneck during scaling).

### Push via pub/sub

A **pub/sub service** (Redis, Kafka) sits in the middle. Connections go to lightweight, interchangeable **endpoint servers** that just subscribe and forward.

```
Connect:
  User A ──> (any) Endpoint server 1 ──subscribe "user:A"──> Pub/Sub (Redis)

Send:
  Update server ──publish "user:A"──> Pub/Sub ──> Endpoint server 1 ──> User A
```

1. The client connects to **any** endpoint server.
2. The endpoint server subscribes to the relevant topic (e.g. one per user) and keeps a `topic → connections` map.
3. The update source **publishes** to the topic.
4. Pub/sub delivers to subscribed endpoint servers, which forward over the open connection.

| Pros | Cons |
|---|---|
| Easy LB: **least connections** | Doesn't know whether subscribers are actually connected or have disconnected |
| Efficient broadcast to many clients | Pub/sub is a **SPOF and bottleneck** |
| State concentrated in pub/sub; endpoints stay thin | Extra hop adds latency (usually **< 10ms**) |
| | Many-to-many links between pub/sub nodes and endpoint servers |

- **Use when:** broadcasting to many clients, with little per-client state, and you don't need connect/disconnect events. **This is the default for most designs.**
- **Interview tips:**
  - Scale with **Redis Cluster**, which shards subscriptions by key.
  - Every endpoint server connects to every cluster node. That's usually fine because clusters are small, and you can sometimes reduce it with smart topic partitioning.
  - Load-balance endpoint servers on **least connections**, since connections are the main resource they use.

### Choosing a hop 2 trigger

| | Latency | Where state lives | Best for |
|---|---|---|---|
| **Pull (polling + DB)** | High | DB only | Not latency sensitive |
| **Consistent hashing** | Low | On the owning server | Heavy per-connection state (Google Docs) |
| **Pub/sub** | Low (+<10ms) | Pub/sub service | Broadcast, lightweight messages (chat, feeds) |

## When to use in interviews

**Call it out early.** *"Messages must be delivered instantly to all participants. I'll handle that with WebSockets."*

| Scenario | Typical approach | Things to mention |
|---|---|---|
| **Chat** | WebSockets + pub/sub | Ordering, typing indicators, presence |
| **Live comments** | SSE/WebSockets + hierarchical aggregation | Massive fan-out, batching |
| **Collaborative editing** | WebSockets + consistent hashing (or WebRTC P2P) | Conflict resolution with **OT or CRDTs**, cursors, selections |
| **Live dashboards** | SSE | Aggregation interval, what counts as real-time enough |
| **Gaming** | WebRTC (P2P) + WebSockets (coordination) | Different update rates for different elements |

### When NOT to use it

If you aren't latency sensitive, **just poll**. That skips both hops: no persistent-connection protocol and no push propagation. Simplicity is highly valued in senior+ interviews.

## Common deep dives

### "How do you handle connection failures and reconnection?"

- Networks are flaky: mobile drops, WiFi blips, server restarts.
- **Detect** dead connections with **heartbeats**. A WebSocket can look open to one side after the other side has cleaned it up (a "zombie" connection).
- **Recover** without data loss by tracking what the client has received:
  - **Sequence numbers / last event ID** that the client sends on reconnect.
  - A **per-user message queue** of undelivered updates. **Redis Streams** is a popular choice.

### "One user has millions of followers. How do they all get the update?"

The **celebrity / fan-out problem**.

- Don't write the update into millions of per-user feeds.
- **Cache once, distribute hierarchically.** Regional or broadcast nodes pull the update and push it to their local clients.
- Batch high-volume events (likes, comments) per time window. See [Scaling Writes: batching and hierarchical aggregation](4_scaling_writes.md).

```
Writers ──> Write processors 1..N ──> Root processor (last 1s of likes/comments)
                                          │
                              ┌───────────┴───────────┐
                         Broadcast node 1        Broadcast node 2
                              │                       │
                         Users A, B, C...        Users A, B, C...
```

### "How do you keep messages ordered across servers?"

- Messages can take different paths and arrive out of order.
- **Vector clocks / logical timestamps** establish ordering between messages. These mostly belong in deep-infra questions.
- **Practical answer for product interviews:** send all related messages (e.g. one chat room or one auction) **through a single server or partition**. One host stamps them, which gives a total order. You trade some scalability for much simpler reasoning.

## Cheat sheet

| Need | Pick |
|---|---|
| Updates every few seconds are fine | **Simple polling** (+ keep-alive) |
| Near real-time, infrequent updates, minimal infra | **Long polling** (15–30s timeout) |
| Server → client stream | **SSE** (+ HTTP POST for writes) |
| High-frequency, bidirectional | **WebSockets** behind an **L4 LB** |
| Audio/video, or P2P to offload servers | **WebRTC** (signaling + STUN/TURN) |
| Route updates, lightweight state, broadcast | **Pub/sub** (Redis), least-connections LB |
| Route updates, heavy per-entity state | **Consistent hashing** + ZooKeeper/etcd |
| Missed updates on reconnect | Sequence numbers / Last-Event-ID + Redis Streams |
| Celebrity fan-out | Cache once + hierarchical broadcast |
| Ordering | Single partition/server per entity |

**Key lines to remember:**

- Real-time = **two hops**. Name both.
- **Start simple and escalate.** Over-engineering real-time features is the most common mistake.
- **SSE for one-way, WebSockets for two-way.**
- **Pub/sub by default. Consistent hashing when connection state is expensive.**
