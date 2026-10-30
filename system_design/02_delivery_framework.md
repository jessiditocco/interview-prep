# Delivery Framework

Notes from [Hello Interview — System Design: Delivery](https://www.hellointerview.com/learn/courses/system-design/lesson/orientation/delivery).

## Why use a framework?

The #1 reason mid-level candidates fail: **they don't deliver a working system.** It often gets labeled "bad time management," but the root cause is no structure. Running the same steps every time keeps you focused on what matters.

## The steps at a glance

```
Requirements ──> Core Entities ──> API ──> [Data Flow] ──> High-Level Design ──> Deep Dives
   ~5 min           ~2 min         ~5 min    ~5 min (opt)      ~10–15 min          ~10 min
```

| Step | Time | Output |
|---|---|---|
| 1. Requirements | ~5 min | Top 3 functional + top 3–5 non-functional |
| 2. Core Entities | ~2 min | List of entities, optionally with a rough sketch of key fields (IDs, relationships) |
| 3. API / System Interface | ~5 min | Endpoints that map to the functional reqs |
| 4. Data Flow *(optional)* | ~5 min | Numbered list of processing steps |
| 5. High-Level Design | ~10–15 min | Boxes-and-arrows diagram that works end to end, **plus most of the data model** |
| 6. Deep Dives | ~10 min | Hardened design that meets the non-functional reqs |

## 1. Requirements (~5 min)

### Functional requirements

Core features. Phrase as **"Users should be able to..."**

- Ask targeted, product-manager-style questions to agree on a prioritized list.
- Keep it to the **top 3**. Interviewers are partly grading whether you can focus.
- Twitter example:
  - Users can post tweets
  - Users can follow other users
  - Users can see a feed of tweets from people they follow

### Non-functional requirements

System qualities. Phrase as **"The system should..."**

- **Quantify** when you can. Not "low latency" but "feed loads in < 200 ms."
- Aim for the **top 3–5** that matter for *this* system.

Checklist to run through:

| # | Category | Ask yourself |
|---|---|---|
| 1 | **CAP theorem** | Consistency or availability? (Partition tolerance is a given.) |
| 2 | **Environment constraints** | Device limits: battery, memory, bandwidth? |
| 3 | **Scalability** | Bursty or seasonal traffic? Read/write ratio? |
| 4 | **Latency** | How fast must responses be, especially heavy ones? |
| 5 | **Durability** | How much data loss is acceptable? |
| 6 | **Security** | Data protection, access control? |
| 7 | **Fault tolerance** | Redundancy, failover, recovery? |
| 8 | **Compliance** | Legal or regulatory rules? |

### Capacity estimation

Usually **skip it upfront.**

- Only do math when the answer **changes a design decision** (e.g. "Is the topic count small enough for one min-heap, or do I need to shard it?").
- Say so out loud: *"I'll skip estimates for now and do the math when a decision depends on it."*

## 2. Core Entities (~2 min)

List the main **nouns / actors**. This is a quick list, **not** the full data model.

- Ask: Who are the actors? Do they overlap? What nouns do the functional reqs need?
- Pick clear names.
- Optionally jot a few key fields (IDs, obvious relationships). Keep it rough.
- **Most data modeling happens in High-Level Design**, once you know what each endpoint reads and writes. Defining columns now is guessing.

Twitter example (rough sketch):

```
User     userId (PK), username
Tweet    tweetId (PK), userId (FK -> User), text, createdAt
Follow   followerId (FK -> User), followeeId (FK -> User)
```

### When the data model gets filled in

| Step | What you do to the data model |
|---|---|
| **Core Entities** | Light: name the entities, maybe a few key fields (IDs, relationships) |
| **High-Level Design** | **Most of the work.** Choose the database, then outline only the columns the functional reqs need, next to the DB box |

## 3. API / System Interface (~5 min)

The contract between the system and its users. Usually one or more endpoints per functional requirement.

### Choosing a protocol

| Protocol | Use when |
|---|---|
| **REST** | Default. HTTP verbs on resources. |
| **GraphQL** | Many different clients need different data shapes |
| **RPC (gRPC)** | Fast internal service-to-service calls |
| **WebSockets / SSE** | Real-time updates. Add these *after* the core API. |

### Conventions

- Plural resource names: `/tweets`, not `/tweet`.
- Get the current user from the **auth token**, never from the request body or path.

Twitter example:

```
POST /tweets              body: { text }          -> Tweet
GET  /tweets/{tweetId}                            -> Tweet
POST /follows             body: { followeeId }
GET  /feed                                        -> Tweet[]
```

## 4. Data Flow (optional, ~5 min)

Only for backend / data-processing systems with a long sequence of steps. Skip it otherwise.

Write it as a simple numbered list. Web crawler example:

1. Fetch seed URLs
2. Parse HTML
3. Extract URLs
4. Store data
5. Repeat

## 5. High-Level Design (~10–15 min)

Draw boxes and arrows: clients, servers, databases, caches, etc.

- **Practice your drawing tool** (e.g. Excalidraw) before the interview.
- **Keep it simple.** Only aim to satisfy the functional requirements here.
- **Walk through the API endpoints one by one** and build up the design as you go.
- **Talk as you draw.** Explain how data flows and what state changes, from request to response.
- See a spot where a cache or queue might help? **Note it briefly and move on.** Save it for deep dives.

### Data modeling in the high-level design

This is where most data modeling happens. Two steps:

1. **Choose the database.** Pick it when you draw the DB box (e.g. Postgres, DynamoDB). The choice affects how the data is stored: tables and joins vs. key-value items vs. documents.
2. **Outline the columns next to the DB box.** Include only the columns needed to satisfy the **functional requirements**. Add keys and indexes as each endpoint needs them. Skip obvious columns and types.

- Walk each endpoint and ask what data it reads and writes.
  - e.g. `GET /feed` needs tweets by followed users, newest first → add an index on `Tweet(userId, createdAt)`.

```
┌──────────────┐   Tweet:  tweetId (PK), userId, text, createdAt
│  Postgres    │           index (userId, createdAt)
└──────────────┘   Follow: followerId, followeeId
```

## 6. Deep Dives (~10 min)

Use the remaining time to harden the design:

- Check it meets each **non-functional requirement**
- Handle **edge cases**
- Find and fix **bottlenecks**
- Respond to **interviewer probes**

| Level | Expectation |
|---|---|
| Junior / mid | Interviewer will point out weak spots; you fix them |
| Senior+ | **You** spot the weak spots and lead the discussion |

Twitter example deep dives:
- **Scale:** horizontal scaling, caching, sharding
- **Feed latency:** fanout-on-write vs fanout-on-read

## Common mistakes

| Mistake | Fix |
|---|---|
| Not delivering a working system | Get a simple, complete design first |
| Adding complexity too early | Note it, move on, return in deep dives |
| Collecting too many requirements | Top 3 functional, top 3–5 non-functional |
| Doing math that doesn't change the design | Only estimate when a decision depends on it |
| Talking over the interviewer | Pause for questions. Their probes show what they want to see. |

## Cheat sheet

| Remember | |
|---|---|
| Order | Requirements → Entities → API → (Data Flow) → High-Level Design → Deep Dives |
| Functional reqs | "Users should be able to..." (top 3) |
| Non-functional reqs | "The system should..." (top 3–5, quantified) |
| Estimation | Skip upfront. Do math only when it changes a decision. |
| Entities | Quick list of nouns, maybe key fields. Most data modeling happens in high-level design. |
| Data model (HLD) | 1) Choose the DB. 2) Outline only the columns the functional reqs need, next to the DB. |
| API | REST by default, plural nouns, user comes from the auth token |
| High-level design | Simple, working, built endpoint by endpoint. Narrate. |
| Deep dives | Meet the non-functional reqs, fix bottlenecks. Senior candidates lead this. |
| #1 rule | **A working simple system beats an unfinished fancy one.** |
