# Dealing with Contention

Notes from Hello Interview — Part 2: The Patterns — Dealing with Contention.

> **Why it matters:** Contention happens when **multiple processes compete for the same resource at the same time**: the last concert ticket, an auction item, a driver. Handle it badly and you get race conditions, double-bookings, and inconsistent state.

Problems using this pattern: Ticketmaster, Rate Limiter, Online Auction, Online Chess, Flash Sale.

## The race condition

One seat left. Alice and Bob both hit "Buy Now" at the same instant. The naive purchase is **read → check → write**:

```sql
SELECT available_seats FROM concerts WHERE concert_id = 'weeknd_tour';
-- app checks available_seats > 0, then:
UPDATE concerts SET available_seats = available_seats - 1
WHERE concert_id = 'weeknd_tour';
```

```
Time ──────────────────────────────────────────────>
Alice:  read 1 seat ──> pay ──> decrement to  0
Bob:       read 1 seat ──> pay ──> decrement to -1
```

- Both read `1`, both charge $500, both get a confirmation for Row 5, Seat 12.
- **Root cause:** the read and the write aren't **atomic**. Bob slips into the gap and acts on a value that's already stale.
- This is a **lost update**, the classic failure of a **read-modify-write** cycle.
- The window is tiny (µs in memory, ms over a network), but at 10k concurrent users it's guaranteed to bite. Multi-node coordination makes it worse.

**The fix family:** every solution is a form of **compare-and-set**: make the write conditional on the value not having changed. Start simple and add coordination only as each approach hits its limit.

## 1. Conditional writes

If your safety rule is an `if` about the current row, let the database check it **in the same statement** as the write:

```sql
UPDATE concerts
SET available_seats = available_seats - 1
WHERE concert_id = 'weeknd_tour'
  AND available_seats > 0;
```

- The DB won't let two updates change the same row at once. Bob waits for Alice, **re-checks the WHERE** against her result, and matches **zero rows**.
- No locks, no version numbers. Check + write is one atomic step.
- At stricter isolation levels the loser aborts with a serialization error instead and retries. Either way: one seat, one sale.

### Gotcha: zero rows is not an error

Wrapping the decrement + ticket insert in a transaction isn't enough. An `UPDATE` that matches nothing **succeeds**, so an unconditional `INSERT` still creates a ticket. Gate the insert on the update:

```sql
BEGIN;
WITH reservation AS (
  UPDATE concerts
  SET available_seats = available_seats - 1
  WHERE concert_id = 'weeknd_tour' AND available_seats > 0
  RETURNING concert_id
)
INSERT INTO tickets (user_id, concert_id, seat_number, purchase_time)
SELECT 'user123', concert_id, 'A15', NOW() FROM reservation;
COMMIT;
```

Or in app code: check the **affected row count** and roll back if it's 0.

### Gotcha: guard the thing actually being contended

With 20 seats left, both decrements succeed and **both buyers get A15**. The counter answers "is *a* ticket left?", not "is *this* ticket left?". Give each seat its own row and guard that:

```sql
UPDATE tickets
SET status = 'sold', user_id = 'user123'
WHERE concert_id = 'weeknd_tour'
  AND seat_number = 'A15'
  AND status = 'available';
```

The seat count becomes derived data (compute it, or cache it on the concert row and update it in the same transaction).

> **The guard must protect the resource being contended.**

### Same move elsewhere

A `WHERE` clause is just SQL's spelling of compare-and-set:

| Store | Conditional write |
|---|---|
| DynamoDB | `ConditionExpression` |
| Redis | `SET NX` |
| Cassandra | Lightweight transaction (`IF ...`) |
| HTTP | `If-Match` header |

**Limit:** the DB can only enforce rules it can read in a `WHERE` clause.

## 2. Pessimistic locking

A group of four wants **adjacent** seats. The app has to read the seat map, find a contiguous block, then claim it. That logic lives in application code between the read and the write, so it can't collapse into one `WHERE`. Two groups pick A15–A18 → lost update again.

**Fix:** lock the rows you read, decide while they're held, write, then release.

```sql
BEGIN;
SELECT seat_number FROM seats
WHERE concert_id = 'weeknd_tour'
  AND section = 'floor'
  AND status = 'available'
FOR UPDATE;              -- locks every returned row

-- app finds A15–A18 open and adjacent
UPDATE seats SET status = 'sold', user_id = 'user123'
WHERE concert_id = 'weeknd_tour'
  AND seat_number IN ('A15', 'A16', 'A17', 'A18');
COMMIT;
```

- "Pessimistic" = assume conflicts **will** happen and block them upfront.
- A second group running the same query **waits**, then sees A15–A18 gone and picks from what's left.
- Same shape for any **read → decide in app → write**: balance vs. daily limit, stock across a bundle.
- If the logic simplifies back to a `WHERE` predicate, drop the lock and use a conditional write.

```
Row  ──[ Thread 1 ]──[ Thread 2 ]──[ Thread 3 ]──>   (one writer at a time)
```

### Failure modes

| Mistake | Why it hurts | Fix |
|---|---|---|
| **Locking too much / too long** | Table locks serialize all writers; long holds pile up waiters | Lock the fewest rows for the shortest time. **Never do slow I/O (e.g. payment API calls) inside the lock** |
| **Inconsistent lock ordering** | Two txns grab rows in opposite order → deadlock | Always lock in a consistent order (e.g. sorted by ID); treat deadlock errors as retryable |

**Main downside:** *every* transaction pays the lock cost, even the vast majority that would never have collided.

## 3. Optimistic concurrency control (OCC)

The opposite bet: assume conflicts are **rare**, don't block, and **detect the collision at write time**.

- Keep a value on the row that changes on **every** write (usually an integer `version`).
- Read the row, note the version. Write only `WHERE version = <what I read>`.
- 0 rows updated → someone beat you. Re-read and retry, or tell the user it's gone.

```sql
-- Alice and Bob both read: 1 seat, version 42

-- Alice
BEGIN;
UPDATE concerts
SET available_seats = available_seats - 1, version = version + 1
WHERE concert_id = 'weeknd_tour' AND version = 42;
INSERT INTO tickets (...) VALUES ('alice', ...);
COMMIT;                       -- seats = 0, version = 43

-- Bob
BEGIN;
UPDATE concerts
SET available_seats = available_seats - 1, version = version + 1
WHERE concert_id = 'weeknd_tour' AND version = 42;  -- stale
-- 0 rows → check count, ROLLBACK, skip insert
ROLLBACK;
```

- Same trap as before: a stale version **doesn't raise an error**. Check the affected row count.
- You've seen this before: **HTTP ETags / `If-Match`** (412 on mismatch), **etcd revision**, **DynamoDB version attribute**.

### What can be the "version"?

| Option | Works when | Risk |
|---|---|---|
| **Dedicated version counter** | Always. **The safe default** | None |
| **Last-updated timestamp** | Every write touches it; clock resolution is fine enough | Two fast writes with the same timestamp |
| **Business value** (seat count, high bid) | The value only moves **one direction** (e.g. ever-increasing bid) | **ABA problem**: $100 → $50 → $100 looks unchanged |

### Pessimistic vs. optimistic

> **How often do writers actually collide?** Common → lock upfront (retries cost more than the lock). Rare (most e-commerce) → go optimistic and eat the occasional retry.

**Shared blind spot of tools 1–3:** they only protect rows that **both** transactions touch.

## 4. Isolation levels (write skew)

**Write skew:** two transactions read an overlapping set of rows, each makes a decision that's valid alone, and together they break a rule. No single row collides, so conditional writes, row locks, and version checks all miss it.

**Example:** at least one engineer must be on call. Alice and Bob are both on call and both step down at once.

```
Alice's txn: reads schedule → sees Bob on call  → sets alice inactive
Bob's txn:   reads schedule → sees Alice on call → sets bob inactive
Result: nobody on call
```

They wrote **different rows**. The conflict lives in what they **read**.

| Level | Behavior | Catches write skew? |
|---|---|---|
| READ UNCOMMITTED | Can see uncommitted changes (rarely used) | No |
| READ COMMITTED | Only committed changes (**Postgres default**) | No |
| REPEATABLE READ | Re-reads within a txn stay consistent (**MySQL default**) | No |
| **SERIALIZABLE** | Result is as if txns ran one at a time | **Yes** |

These are options, not a ladder you have to climb.

```sql
BEGIN TRANSACTION ISOLATION LEVEL SERIALIZABLE;
SELECT count(*) FROM on_call WHERE team_id = 'payments' AND is_active = true;
-- app sees 2, decides it's safe
UPDATE on_call SET is_active = false WHERE engineer_id = 'alice';
COMMIT;
-- if Bob did the same concurrently, one commit aborts → app retries
```

On retry, the loser sees they'd be the last one out and backs off.

**Costs:**

- Most expensive option: the DB tracks reads/writes, and aborted work must be redone.
- Mostly a **relational** feature. Most NoSQL/distributed stores don't offer true SERIALIZABLE.

**Often cheaper: materialize the conflict onto one row.** Keep an active count on the team row, or `FOR UPDATE` the team row before stepping down. That turns a cross-row invariant back into ordinary same-row contention.

> **The database can only protect a conflict it can see.** Make the contended thing exist as a single addressable cell: a row, a key, or an item.

## 5. Distributed locks

Everything so far lives inside **one DB transaction**, and a DB lock only lasts as long as that transaction. Sometimes exclusivity must span **a wait, an external call, or several steps**.

**Ticketmaster:** you pick A15 and it's held for 10 minutes while you enter payment details. `FOR UPDATE` can't do that: it would pin a connection for 10 minutes, and other stateless servers can't see it.

**Fix:** hold the lock **as data**, a **lease** (who holds it + when it expires) that any server can read and that outlives any single transaction.

| Option | How | Pros | Cons |
|---|---|---|---|
| **Redis with TTL** | `SET key val NX EX 600`. **NX is critical**, without it a second caller overwrites the lock | Fast, simple, auto-expires, no cleanup job | Not airtight: if the holder stalls past the TTL (GC pause, slow network), two clients briefly hold it. Fine for soft holds, not when a double-grant corrupts data. Redis is a SPOF |
| **Database columns** | `reserved_by` + `reserved_until` claimed with a conditional write | No new infra; same consistency as the rest of your data | Slower than a cache; the lock row becomes a hot spot under load |
| **ZooKeeper / etcd** | Ephemeral nodes / leases backed by consensus (ZAB / Raft) | Strong consistency through partitions and leader failures; auto-cleanup when a client dies | Operational cost of running a coordination cluster |

DB-column lease:

```sql
UPDATE seats
SET reserved_by = 'user123', reserved_until = NOW() + INTERVAL '10 minutes'
WHERE seat_id = 'A15'
  AND (reserved_until IS NULL OR reserved_until < NOW());
-- 1 row = you got the hold; 0 = someone else has it
-- expired holds count as free, so no cleanup job needed
```

**UX win too:** the fight shrinks from the whole checkout to the instant of selection, so nobody fills out payment only to lose the seat.

See also: [Redis](../technologies/2_redis.md), [ZooKeeper](../technologies/8_zookeeper.md).

## Same technique, different stores

| Technique | In SQL | Elsewhere |
|---|---|---|
| Conditional write | `WHERE` predicate on the write | DynamoDB `ConditionExpression`, Redis `SET NX`, Cassandra LWT, HTTP `If-Match` |
| Optimistic concurrency | `version` column + `WHERE version = ...` | HTTP ETags, etcd revision, DynamoDB version attribute |
| Pessimistic locking | `SELECT ... FOR UPDATE` | Mutex or distributed lock held while you decide |
| Serializable isolation | `ISOLATION LEVEL SERIALIZABLE` | Mostly relational only; elsewhere fold the invariant onto one cell |
| Distributed lock | Reservation row with a TTL | Redis `SET NX EX`, ZooKeeper / etcd lease |

### Keep it in one authoritative store

Every technique depends on the contended resource having **one home**. If you need strong consistency under contention, keep the data in a single database. Nine times out of ten that's possible. Two cases fall outside this pattern:

- **One operation spans services/shards** (transfer between sharded accounts) → distributed transaction, see Multi-step Processes.
- **Same record writable in multiple places** (multi-leader / leaderless) → conflict resolution: last-write-wins, vector clocks, CRDTs.

## Choosing the right approach

Walk down the list and take the **first** one that fits:

1. **Check is a predicate on the row you're writing** → **Conditional write.** Gate follow-up work on the affected row count.
2. **Read, decide in app code, then write** → **Pessimistic locking** (`FOR UPDATE`). Good default under high contention.
3. **Same, but collisions are rare** → **Optimistic concurrency.** Version column + retry.
4. **Invariant spans rows that never collide (write skew)** → **SERIALIZABLE**, or materialize onto one lockable row.
5. **Hold must outlive one transaction** (wait, external call, multi-step) → **Distributed lock / reservation.**

| Approach | Use when | Avoid when | Latency | Complexity |
|---|---|---|---|---|
| Conditional write | Check is a predicate on the row (counter, status, claim) | Decision needs app logic or spans rows | Low | Low |
| Pessimistic locking | Read-decide-write; high contention | Low contention, or a conditional write covers it | Low per op, but others wait | Low |
| Optimistic concurrency | Read-decide-write; rare collisions; read-heavy | High contention (retries pile up) | Low; retry cost on conflict | Medium |
| SERIALIZABLE | Write skew / cross-row invariant | Hot, high-contention paths | Medium | Medium |
| Distributed lock | Exclusivity spans a wait, external call, or steps | A single-row guard in one txn already works | Low | Medium |

> **When in doubt:** keep it in one database, reach for the simplest tool that fits, tighten later.

## In interviews

**Call it out before you're asked.** It usually surfaces when non-functional requirements say **strong consistency**.

### Recognition signals

- Many users competing for **limited resources**: tickets, auction bids, flash-sale stock, drivers.
- Preventing **double-booking / double-charging**: payments, seat reservations, meeting rooms.
- **Consistency under high concurrency**: balances, inventory, collaborative editing.
- The **same operation can run simultaneously on multiple servers** and the outcome depends on order.

### Common scenarios

| System | Approach |
|---|---|
| **Online auction** | OCC using the **current high bid** as the version (bids only go up, so no ABA) |
| **Ticketmaster** | **Seat reservation with a 10-min TTL** (distributed lock). The bigger win than pessimistic locking, mostly for UX |
| **Banking / payments** | Pessimistic locking or OCC if in one DB. Across services/shards → distributed transaction |
| **Ride-sharing dispatch** | Set driver to `pending_request` with a ~10s expiry (cache TTL or expiry column) so one driver gets one request at a time |
| **Flash sale / inventory** | OCC with a version column on inventory + TTL **cart holds** at checkout |
| **Yelp / reviews** | OCC with a dedicated version column when updating a business's average rating |

Sample lines:

- *"Multiple bidders compete for items, so I'll use optimistic concurrency with the current high bid as my version check."*
- *"I don't want users losing seats after entering payment info, so I'll add seat reservations with a 10-minute timeout."*

### Don't overcomplicate

- **Common mistake:** reaching for Redis/distributed locks when a DB transaction with row locking or OCC is enough. New components = new failure modes.
- **Low contention** (admins editing product descriptions) → basic OCC + retry.
- **Single-user data** (todo lists, preferences) → no coordination needed.
- **Read-heavy** with occasional writes → simple OCC.

## Common deep dives

### "How do you prevent deadlocks with pessimistic locking?"

Alice → Bob $100 while Bob → Alice $50:

```
Txn A: lock Alice ──> wants Bob   (blocked)
Txn B: lock Bob   ──> wants Alice (blocked)
                 ↑ circular wait = deadlock
```

- **Ordered locking:** sort every resource by a deterministic key (user ID / primary key) and **always** lock in that order.
- Sort by the **same global key**, not "lock the initiator first." If Alice (456) pays Bob (123), lock 123 first. If Bob pays Alice, still lock 123 first.
- **Still handle deadlocks:** DBs run automatic deadlock detection, abort one txn, and let the other proceed. Catch that error and retry.
- **Lock-wait timeout** is a coarser backstop for a lock that's just held too long (not a true cycle).

### "How do you handle the ABA problem with OCC?"

Using `review_count` as the version: read 100 → a review is deleted (99) → a new one lands (100). Your check sees 100 and clobbers the change in between.

- **Fix:** a dedicated `version` column that increments on **every** update.

```sql
UPDATE restaurants
SET avg_rating = 4.1, review_count = review_count + 1, version = version + 1
WHERE restaurant_id = 'pizza_palace' AND version = 42;
```

- **Fallback** if you can't add a column: put **every field you read** in the `WHERE` clause. It's clunky but catches any change.
- Some DBs expose a built-in row version, e.g. **Postgres `xmin`**.

### "What about performance when everyone wants the same resource?"

The **hot partition / celebrity problem**: a celebrity joins and millions follow, a rare drop on eBay, a surprise Taylor Swift show.

Normal scaling doesn't help, because everyone wants the **same row**:

| Strategy | Why it fails here |
|---|---|
| Sharding | Splits load across rows, but there's only one row |
| Load balancing | Spreads requests across servers that then queue on the same row |
| Read replicas | Offload reads, but the fight is over writes |

**1. Change the problem first.**

- 10 identical items? Run 10 separate auctions.
- Does it need strong consistency? Make likes/follows **eventually consistent**. Nobody notices a follower count that lags a few seconds.

**2. Queue-based serialization** (when you truly need strong consistency on a hot resource):

```
Client ──> Server ──> Message Queue ──> single Worker ──> DB
                      (writes needing ordering go to
                       the same partition)
```

- All requests for that resource go through one queue → one worker processes them **sequentially**. No contention.
- The queue absorbs spikes; the worker drains at a sustainable rate.
- **Tradeoff:** caps **throughput** for that resource, and the worker is a SPOF (back it with a standby). Often still better than the whole system grinding to a halt.

## Cheat sheet

| Need | Pick |
|---|---|
| Check fits in a `WHERE` (counter, status flip, claim) | **Conditional write** + check affected rows |
| Read → decide in app → write, high contention | **`SELECT ... FOR UPDATE`** |
| Read → decide in app → write, rare conflicts | **OCC** with a dedicated version column |
| Invariant across rows (write skew) | **SERIALIZABLE**, or materialize onto one row |
| Hold across a wait / external call / multi-step | **Distributed lock** (Redis `SET NX EX`, DB lease, ZK/etcd) |
| Deadlocks | **Ordered locking** + retry on deadlock error |
| ABA | **Dedicated, ever-increasing version** |
| Hot resource | Change the problem → **queue-based serialization** |
| Spans services/shards | Not contention, it's a **distributed transaction** |

**Key lines to remember:**

- Every fix is **compare-and-set**: make the write conditional on nothing having changed.
- **0 rows updated is not an error.** Always check the affected row count.
- **Guard the resource actually being contended** (the seat, not the counter).
- **Pessimistic when collisions are common, optimistic when they're rare.**
- **Keep the contended thing in one authoritative store.** Don't add Redis locks by default.
