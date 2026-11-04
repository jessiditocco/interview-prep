# CAP Theorem

Notes from Hello Interview — System Design: CAP Theorem.

> **Why it matters:** It's one of the **first things to discuss** in the non-functional requirements phase, and it shapes the rest of your design. Boils down to one question: **consistency or availability?**

## What it says

In a distributed system you can only have **two of three**:

| Property | Meaning |
|---|---|
| **Consistency (C)** | All nodes see the same data at the same time. After a write, every read from any node returns the new value. |
| **Availability (A)** | Every request to a non-failing node gets a response, but it might not be the latest data. |
| **Partition tolerance (P)** | The system keeps working despite message loss or network splits between nodes. |

> **CAP consistency ≠ ACID consistency.** Different concepts, same word.

### The key insight

**Partition tolerance is a must.** Networks *will* fail. So CAP really means:

> **When a network partition happens, do you choose consistency or availability?**

## Example: profile name update

Two servers, USA and Europe. User A (USA) updates their display name; it replicates to Europe; User B (Europe) reads it.

```
 User A ──write──> USA Server ──replicate──> Europe Server <──read── User B
                    [Data]                     [Data]
```

Now the link between servers goes down:

```
 User A ──write──> USA Server ──── ✕ ────> Europe Server <──read── User B
                    [Data]     partition    [stale Data]
```

When User B reads User A's profile:

| Option | Choice | Result |
|---|---|---|
| A | **Consistency** | Return an error (can't guarantee fresh data) |
| B | **Availability** | Show the possibly stale name |

Here, **availability wins**: an old name is better than an error.

## When to choose which

> **Ask:** *"Would it be catastrophic if users briefly saw inconsistent data?"* Yes → consistency. No → availability.

| Choose **consistency** | Why |
|---|---|
| **Ticket booking** | Two users book seat 6A → two people, one seat |
| **E-commerce inventory** | One toothbrush left, shown as available to many → overselling |
| **Financial systems** | Stale order books → trades at wrong prices |

| Choose **availability** (most systems) | Why it's fine |
|---|---|
| **Social media** | Old profile picture for a few minutes is OK |
| **Content platforms** (Netflix) | Old movie description briefly is OK |
| **Review sites** (Yelp) | Slightly outdated hours beat no hours |

Choosing availability means accepting **eventual consistency**: data converges after seconds or minutes.

## In interviews

Order of the interview:

1. Functional requirements (features).
2. **Non-functional requirements** (system qualities) ← **start here with CAP**: *"Does this system need to prioritize consistency or availability?"*

### How the choice shapes your design

| | Prioritize **consistency** | Prioritize **availability** |
|---|---|---|
| **Patterns** | **Distributed transactions** (e.g. 2PC to keep cache + DB in sync) → higher latency | **Multiple read replicas** with async replication → faster reads, possible staleness |
| | **Single-node solution**: one DB as the single source of truth (limits scale) | **Change Data Capture (CDC)**: propagate changes async to replicas, caches, other systems |
| **Tech** | PostgreSQL, MySQL | Cassandra |
| | Google Spanner | DynamoDB (multi-AZ config) |
| | DynamoDB (strong consistency mode) | Redis clusters |

> Most modern distributed DBs can be configured either way. The skill is knowing **which to pick for your use case**.

## Advanced (senior / staff)

### Different features, different choices

Real systems often need **both**, for different features.

| System | Consistency | Availability |
|---|---|---|
| **Ticketmaster** | **Booking a seat** (no double-booking) | **Viewing event details** |
| **Tinder** | **Matching** (both swipe right → both see the match) | **Viewing profiles** |

Say it like:

- *"For this ticketing system, I'll prioritize consistency for booking transactions but optimize for availability when users are browsing and viewing events."*
- *"For this dating app, I'll prioritize consistency for matching but optimize for availability when users are viewing profiles."*

### Levels of consistency

From strictest (most expensive) to most relaxed:

| Model | Guarantee | Example |
|---|---|---|
| **Strong** | Every read sees the latest write | Bank balances |
| **Causal** | Related events appear in the same order for everyone | Comments always appear after their post |
| **Read-your-own-writes** | You see your own updates immediately; others may lag | Seeing your own profile update right away |
| **Eventual** | Converges over time; temporary inconsistency OK | DNS; the default for most distributed DBs (what "choose availability" means) |

When people say "consistency" in CAP, they usually mean **strong** consistency.

## Cheat sheet

| Topic | Remember |
|---|---|
| CAP | Consistency, Availability, Partition tolerance — pick two |
| Reality | P is mandatory → choose **C or A** during a partition |
| Not ACID | CAP consistency is a different concept from ACID consistency |
| Decision question | "Does every read need the most recent write?" |
| Choose C | Bookings, inventory, money, trading |
| Choose A | Social media, content, reviews (most systems) |
| C design | 2PC / distributed transactions, single node; Postgres, Spanner, DynamoDB strong mode |
| A design | Async replicas, CDC; Cassandra, DynamoDB multi-AZ, Redis cluster |
| When in interview | First thing in non-functional requirements |
| Senior move | Pick C or A **per feature** (Ticketmaster booking vs browsing) |
| Consistency spectrum | Strong → causal → read-your-own-writes → eventual |
