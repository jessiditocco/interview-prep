# Networking Essentials

Notes from [Hello Interview — System Design: Networking Essentials](https://www.hellointerview.com/learn/courses/system-design/lesson/foundations/networking-essentials).

> **How deep to go:** Infra and distributed-systems roles need real depth here. For product or full-stack roles, a surface-level understanding is enough.

## 1. Networking 101

### The layers that matter

Networking is built in **layers** (the OSI model). Each layer hides the one below it, so app developers can just say "send this HTTP request" without worrying about how packets get routed.

You only need three layers for interviews:

| Layer | Name | What it does | Protocols |
|---|---|---|---|
| **L7** | Application | What your code actually talks | HTTP, DNS, WebSockets, WebRTC, gRPC |
| **L4** | Transport | End-to-end delivery between two machines | TCP, UDP, QUIC |
| **L3** | Network | Addressing and routing packets across the internet | IP |

### What happens when you load a web page

```
Client                                       Server
  │  1. DNS lookup: example.com → 93.184.x.x   │
  │                                            │
  │  2. TCP 3-way handshake                    │
  │ ──────────── SYN ────────────────────────> │
  │ <─────────── SYN-ACK ───────────────────── │
  │ ──────────── ACK ────────────────────────> │
  │                                            │
  │  3. HTTP request ──────────────────────>   │
  │                          4. Server work    │  ← usually the latency YOU control
  │  <────────────────────── 5. HTTP response  │
  │                                            │
  │  6. TCP 4-way teardown (FIN, ACK, FIN, ACK)│
```

**Takeaways**
- Lots of "hidden" packets happen before your request even goes out, and every one adds latency.
- A TCP connection is **state** that both sides have to keep track of.
- **Keep-alive** and **HTTP/2 multiplexing** reuse connections so you don't pay the setup cost every time.

## 2. Network Layer (L3) — IP

- Every machine gets an **IP address**. Inside a network, a **DHCP** server usually hands them out.
- **Public IPs** (routable on the internet) are allocated by Regional Internet Registries. Internet routers know where each public IP range lives.
- IP is **best-effort**: it tries to deliver packets but guarantees nothing. Reliability comes from the layer above (TCP).
- (InfiniBand exists for large ML training clusters, but IP is all you need for interviews.)

## 3. Transport Layer (L4) — TCP vs UDP

In an interview you're picking between **TCP** and **UDP**. (QUIC is a modern TCP-like option built on UDP, but less widely used.)

| | UDP | TCP |
|---|---|---|
| Connection | Connectionless | Connection-oriented (handshake) |
| Reliability | Best-effort, packets can be lost | Guaranteed delivery |
| Ordering | None | In order |
| Duplicates | Possible | Removed |
| Flow / congestion control | No | Yes |
| Header size | 8 bytes | 20–60 bytes |
| Speed | Faster | Slower (more overhead) |
| Use cases | Live video, gaming, VoIP, DNS, high-volume telemetry | Pretty much everything else |

**UDP = "fast but unreliable."** Good when a dropped packet is fine but lag isn't. A missed video frame is better than a frozen call.

**TCP = "reliable with overhead."** The default.

**Gotcha:** Browsers don't support raw UDP (only through WebRTC). If you pick UDP, plan a fallback for web clients, e.g. batched HTTP.

> **Interview tip:** Assume TCP by default. You earn points by **justifying UDP** when latency matters more than reliability.

## 4. Application Layer (L7)

App-layer protocols run in user space (not the OS kernel), so they're easy to change and build on.

### Which protocol should I use?

| Need | Use |
|---|---|
| Public or general API | **REST** over HTTPS (default) |
| Clients need flexible, varied data shapes | **GraphQL** |
| Fast internal service-to-service calls | **gRPC** |
| Server pushes updates to client (one-way) | **SSE** |
| Frequent two-way real-time messages | **WebSockets** |
| Peer-to-peer audio/video | **WebRTC** |

### HTTP / HTTPS

A **stateless request → response** protocol. Each request stands on its own.

**Methods**

| Method | Purpose | Idempotent? |
|---|---|---|
| `GET` | Read a resource (no body) | Yes |
| `POST` | Create a resource | **No** |
| `PUT` | Replace a resource | Yes |
| `PATCH` | Partially update a resource | Not guaranteed |
| `DELETE` | Remove a resource | Yes |

*Idempotent = doing it twice has the same effect as doing it once. This matters for safe retries (see [Handling failures](#handling-failures)).*

**Status codes**

| Range | Meaning | Common ones |
|---|---|---|
| 2xx | Success | `200 OK`, `201 Created` |
| 3xx | Redirect | `301 Moved Permanently`, `302 Found` |
| 4xx | **Client** messed up | `401 Unauthorized`, `403 Forbidden`, `404 Not Found`, `429 Too Many Requests` |
| 5xx | **Server** messed up | `500 Internal Server Error`, `502 Bad Gateway` |

**Headers** are extensible key-value metadata. Example: `Accept-Encoding: gzip` lets client and server agree on a format (content negotiation).

**HTTPS** = HTTP + **TLS** encryption. Protects against eavesdropping and man-in-the-middle attacks.

> **Security gotcha:** Never trust the request body. If the client sends `{"userId": 123}`, a user can change it. Get the user's identity from the auth token on the server instead.

### REST

Model your API around **resources** (nouns, like database tables) and use **HTTP verbs** for actions.

```
GET    /users/{id}          → get a user
POST   /users               → create a user
PUT    /users/{id}          → update a user
GET    /users/{id}/posts    → get a user's posts
```

- ❌ `POST /updateUser`, `POST /startGame`
- ✅ `PATCH /games/{id}` with `{"status": "started"}`

JSON is less compact than binary formats, but it's rarely the bottleneck.

> **Interview default** for both public and internal APIs. Your **core entities** from the Delivery Framework usually map straight to REST resources.

### GraphQL

The client asks for **exactly the fields it needs** in one query.

- Fixes **under-fetching** (needing many round trips to get all the data)
- Fixes **over-fetching** (getting back way more data than needed)
- Great for mobile apps or fast-moving frontends where many teams query overlapping data

> **Interview caveat:** Interview requirements are fixed, so the flexibility benefit is often unclear. Bring it up only when flexible data fetching *is* the problem.

### gRPC

High-performance RPC framework using **HTTP/2** + **Protocol Buffers** (a binary, schema-based format).

- Much smaller payloads: a user record is ~40 bytes in JSON vs ~15 bytes in protobuf
- Built-in streaming, deadlines (timeouts), and client-side load balancing
- **Use for internal service-to-service calls.** Keep REST for public APIs, since browsers don't support gRPC well

> **Tip:** Don't swap in gRPC to optimize before you've fixed bigger bottlenecks.

### Server-Sent Events (SSE)

The server **pushes** many messages to the client over one long-lived HTTP response. **One-way: server → client.**

- The browser's `EventSource` reconnects automatically and sends the last message ID it saw, so the server must be able to **replay missed messages**
- **Gotcha:** Proxies and load balancers may cut long connections or buffer messages
- **Example:** live bid updates in an auction

### WebSockets

A **persistent, two-way** connection. It starts as HTTP and then "upgrades."

- Low overhead per message, broad browser support
- You design your own message format (often JSON)
- **Every** piece of infra in the path (load balancers, proxies) must support it
- Stateful connections are expensive to run at scale

> **Interview tip:** Only use it when you can justify **frequent, two-way, real-time** communication (chat, multiplayer games). Picking it when you don't need it signals poor judgment. If updates only flow server → client, SSE is simpler.

### WebRTC

**Peer-to-peer** connections directly between browsers, built on UDP.

How two peers connect:
1. Both contact a **signaling server** (a normal server used to swap connection info)
2. Each uses a **STUN** server to discover its own public IP (to get through NAT)
3. They exchange that info through the signaling server
4. They connect directly. If that fails, they fall back to a **TURN** relay server

**Best for:** video and audio calls and conferencing. Don't force P2P into problems that don't need it.

## 5. Load Balancing

### Scaling

| Vertical | Horizontal |
|---|---|
| Bigger machine | More machines |
| Simpler, and often fine with modern hardware | Needs a **load balancer** to spread traffic |
| Has a ceiling | The usual interview pattern |

### Client-side vs dedicated load balancer

```
Client-side:                        Dedicated:

Client ──> Registry (get list)      Client ──> Load Balancer ──┬──> Server A
   │                                                           ├──> Server B
   └──────> Server B (picks one)                               └──> Server C
```

| | Client-side | Dedicated LB |
|---|---|---|
| How | Client gets a list of servers and picks one | A middle box routes every request |
| Extra hop? | No | Yes |
| Server-list updates | Slower | Fast |
| Routing control | Limited | Fine-grained |
| Best for | Few clients you control (internal services), or clients that tolerate stale lists | Most public-facing traffic |
| Examples | Redis Cluster, DNS round robin, gRPC | NGINX, HAProxy, AWS ALB |

**Client-side examples**
- **Redis Cluster:** nodes gossip cluster info to each other. Clients hash the key to pick a shard. If they guess wrong, the node replies `MOVED` with the right one.
- **DNS:** returns a rotated list of IPs. The TTL limits how fast changes spread.

### L4 vs L7 load balancers

| | **Layer 4** | **Layer 7** |
|---|---|---|
| Looks at | IP + port only | Full HTTP request (URL, headers, cookies) |
| Connection | Passes the TCP connection through to one server | Terminates it and makes a new one to the backend |
| Speed | Faster, cheaper | More CPU-heavy |
| Smart routing | No | Yes (like an API gateway) |
| Best for | **WebSockets**, persistent connections, raw performance | **HTTP APIs**: route `/api` vs `/web`, sticky sessions via cookies |

### Health checks

- **TCP check:** can the server accept a connection?
- **HTTP (L7) check:** does `GET /health` return a `200`?

Servers that fail are taken out of rotation.

### Algorithms

| Algorithm | How it works | Use when |
|---|---|---|
| **Round robin** | Take turns: A, B, C, A... | Stateless services (default) |
| **Random** | Pick one at random | Stateless services |
| **Least connections** | Send to the server with the fewest open connections | **Long-lived connections** (WebSockets, SSE) |
| **Least response time** | Send to the fastest-responding server | Uneven server performance |
| **IP hash** | Same client IP always goes to the same server | Session persistence |

### Real-world options

- **Hardware:** F5 BIG-IP
- **Software:** NGINX, HAProxy, Envoy
- **Cloud:** AWS ELB / ALB (L7) / NLB (L4), Google Cloud Load Balancing, Azure Load Balancer

Scaling the load balancer itself rarely comes up in SWE interviews.

## 6. Common Deep Dives

### Regionalization and latency

Physics sets a floor on latency. Light in fiber travels ~200,000 km/s (about 2/3 the speed of light), so **New York ↔ London (~5,600 km) takes at least ~56 ms round trip**, no matter how fast your servers are.

- Cloud **regions** contain several **availability zones** (separate data centers) for fault isolation
- **Core principle: data locality.** Keep data close to the users and to the compute that uses it.

**Strategies**
- **CDN (Content Delivery Network):** edge servers in hundreds of cities cache static or highly cacheable content close to users. Also takes load off your origin servers. It can even cache things like popular search results.
- **Regional partitioning:** split data by geography. *Uber example:* a rider in Miami never needs drivers in New York, so each region gets its own database next to its own services.

### Handling failures

> **Assume the network is unreliable.** Calls will fail, hang, or return garbage.

#### Timeouts and retries

- Always set a **timeout**, and retry on transient failures
- Retries are only safe if the API is **idempotent**
- Use **exponential backoff** (wait 1s, 2s, 4s, 8s...) plus **jitter** (random variation) so clients don't all retry at the same moment

```python
import random
import time


def call_with_retry(fn, max_attempts: int = 5, base: float = 0.1):
    """Retry fn with exponential backoff and jitter."""
    for attempt in range(max_attempts):
        try:
            return fn()
        except TimeoutError:
            if attempt == max_attempts - 1:
                raise
            delay = base * (2 ** attempt)
            time.sleep(random.uniform(0, delay))  # jitter
```

> **Interview phrase:** "Retry with exponential backoff." Senior candidates should add **"and jitter."**

#### Idempotency keys

Stop a retry from causing a duplicate side effect, like **charging a card twice**.

- The client sends a unique key with the request, e.g. `Idempotency-Key: abc123`, or a natural key like `userId + date` for "one purchase per day"
- The server processes each key **once**. If the same key shows up again, it returns the original result (or waits for the in-flight one), or responds "already exists"

#### Circuit breakers

Stop calling a service that keeps failing, so you don't make things worse.

```
          too many failures
 CLOSED ─────────────────────> OPEN
(normal)                    (fail fast, don't call)
   ^                           │
   │ test succeeds             │ after a cooldown
   │                           v
   └────────────────────── HALF-OPEN
        test fails → OPEN   (let one test request through)
```

**Why it helps**
- Fails fast instead of waiting on timeouts
- Gives the struggling service room to recover (self-healing)
- Lets you serve a fallback (cached data, default response)
- Stops **cascading failures** and **thundering herds** (e.g. a database restarting and instantly getting flooded with retries)

**Put one on:** third-party APIs, database connections, calls between microservices, slow or expensive operations. Really, any network call that can fail.

## Cheat sheet

| Topic | Remember |
|---|---|
| Layers | L3 IP (routing) → L4 TCP/UDP (delivery) → L7 HTTP etc. (your app) |
| Request lifecycle | DNS → TCP handshake → HTTP request → server work → response → teardown |
| TCP vs UDP | TCP by default. Justify UDP when low latency beats reliability (video, games, VoIP) |
| API style | REST by default. GraphQL for flexible fetching. gRPC for internal services |
| Real-time | SSE = server → client. WebSockets = two-way. WebRTC = peer-to-peer audio/video |
| Idempotent methods | GET, PUT, DELETE (**not** POST) |
| Security | Never trust the request body. Identify users from the auth token |
| LB type | L4 = fast, persistent connections (WebSockets). L7 = smart HTTP routing |
| LB algorithm | Round robin for stateless. Least connections for long-lived connections |
| Latency | Physics floor (NY ↔ London ≥ ~56 ms). Use CDNs and regional partitioning |
| Failures | Timeouts + retries with exponential backoff **and jitter** |
| No duplicates | Idempotency keys |
| Stop cascades | Circuit breakers: Closed → Open → Half-open |

## Practice ideas

- Watch real traffic with **Wireshark** (see the handshake for yourself)
- Simulate latency and packet loss with Apple's **Network Link Conditioner** (part of Xcode's additional tools)
