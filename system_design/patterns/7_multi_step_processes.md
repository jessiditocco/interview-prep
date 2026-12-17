# Multi-step Processes

Notes from Hello Interview — Part 2: The Patterns — Multi-step Processes.

> **Why it matters:** Real systems coordinate **many flaky services** over minutes, hours, or days: charge, reserve, ship, wait on a human, email. Any step can fail, time out, or be interrupted by a crash or deploy. Getting this right is a top source of oncall pain, so interviewers love it. AI system design leans on it even harder: agent pipelines are long chains of flaky, stateful steps.

Problems using this pattern: Uber, Payment System, Notification System.

## The problem

Running example, e-commerce order fulfillment:

```
Charge ──> Reserve ──> Create ──> Pick & ──> Send
Payment    Inventory   Label      Pack       Confirmation
   │           │          │          │           │
wait on     out of     label      could     email
gateway?    stock?     machine    take      failed?
refund?                down?      hours     keep trying?
```

- Each step calls a different service or waits on a human.
- Some steps call **external systems** (payment gateway) that answer later via **webhook**.
- Your server can crash or get deployed **mid-flow**.
- The business wants to **change the steps** over time.
- Patching each problem ad hoc **mixes system concerns** (crashes, retries) **with business concerns** (what if the item is missing?). Not a great design.

## The evolution of solutions

| Approach | Coordinator | Who remembers progress | Good for |
|---|---|---|---|
| Single server | One API server | Memory (lost on crash) | Nothing that needs reliability |
| Single server + state DB | Any API server | Hand-rolled DB checkpoints | Small flows, with lots of custom code |
| Event-driven choreography | None (workers react to events) | Durable log (Kafka) | Independent teams, mid-complexity flows |
| Workflow orchestration | Workflow engine | Engine's history / state | Complex, long-running flows |

## 1. Single server primitives

One server walks through every step, top to bottom:

```python
def fulfill_order(order: Order) -> OrderResult:
    try:
        charge_payment(order)
        reserve_inventory(order)
        # Server crashes here: customer charged, nothing reserved,
        # and on restart nobody remembers this order.
        create_shipping_label(order)
        send_confirmation_email(order)
        return OrderResult(success=True)
    except Exception as e:
        return OrderResult(success=False, error=str(e))
```

**Problems:**

- **Crashes:** progress lives in memory. Restart = amnesia.
- **Callback routing:** the payment gateway's webhook can land on a **different host** behind the load balancer, which has no idea which in-flight order it belongs to.

### Patch: persist state + pub/sub

```
Client ──> API Server ──> Payment / Inventory / Shipping / Email
               │  ▲
               ▼  │
         Order State DB        Webhook ──> Pub/Sub ──> any API server
```

- Save the order's state after each step, route callbacks through pub/sub so any server can load the order and continue.

**Still missing:**

- You're **hand-building a state machine** with careful checkpoints.
- The DB **remembers** progress but doesn't **act** on it. A stalled row just sits there. You need a **poller**, a **locking scheme** so two servers don't claim it, and **retry logic**, all hand-rolled.
- **No compensation** (undoing committed steps): inventory fails → refund payment; shipping fails → release inventory.
- Result: state management, error handling, and compensation **scattered** across app servers. Spaghetti.

## The saga pattern

> A **saga** is a sequence of local steps where **each step has a compensating action** that undoes it. Run steps one at a time; if a later step fails, walk **backwards** firing compensations.

| Step | Compensation |
|---|---|
| Charge payment | Refund payment |
| Reserve inventory | Release reservation |
| Create shipping label | Cancel label |

**Why not one big distributed transaction (2PC)?**

- Nobody can hold locks that long. 2PC locks every participant while the **slowest** decides.
- A stalled coordinator **stalls everyone**.
- External systems (payment gateway) **don't speak your transaction protocol**.
- Sagas trade "all or nothing" for "**whatever happened can be undone**".

**The cost:**

- A brief **window of inconsistency**. Customer is charged before the order ships → model it as a `PENDING` order.
- **Compensations can fail too.** A refund needs its own retries and idempotency, plus a **human escape hatch** for ones that still won't go through.

### Two ways to coordinate a saga

| | Choreography | Orchestration |
|---|---|---|
| Coordinator | None | One central coordinator |
| Where the flow lives | **Implicit**: emerges from who subscribes to what | **Explicit**: one piece of code / definition |
| Analogy | Dancers who each know their own steps | Conductor telling each player when to play |
| Best for | Independent services/teams, mid-complexity | Very complex flows needing control + visibility |

Either way, the coordination must **survive crashes**: after charging but before reserving, it must come back and know exactly where it left off. That bookkeeping is the hard part, and the part you don't want to build by hand.

## 2. Event-driven choreography

Instead of storing **current state**, store the **stream of events** that got you there, and let workers react to them.

```
Client ──> API Server ──write OrderPlaced──> Event Store (Kafka)
                                    topics: order, payment,
                                            inventory, shipping
                                              │   ▲
                          consume / emit      ▼   │
              Payment ── Inventory ── Shipping ── Email
              Workers    Workers      Workers     Workers
                 ▲
  Payment Service webhook
```

**The event flow:**

```
OrderPlaced ──> Payment worker ──> PaymentCharged | PaymentFailed
PaymentCharged ──> Inventory worker ──> InventoryReserved | InventoryFailed
InventoryFailed ──> Payment worker ──> refund ──> PaymentRefunded   (compensation)
```

- The API server is a **thin wrapper**: it just emits `OrderPlaced`.
- Services stop exposing APIs; they become **workers consuming events**.
- The event store does **double duty**: full history **and** driver of next steps.
- **Event sourcing** is a close cousin: it treats the log as the **source of truth** and derives state from it. Here the log is mainly used to **coordinate work**. Often together, not required.
- Durable log: **Kafka** (popular), **Redis Streams** in some cases.

**Benefits:**

| Benefit | How |
|---|---|
| Fault tolerance | Consumer groups commit offsets **after** processing. Worker dies → partitions reassigned → resume from last commit. Some events processed twice → workers must be **idempotent** |
| Scalability | Add workers, up to the topic's **partition count** |
| Observability | The log is a complete **audit trail** |
| Flexibility | **Adding** a new reaction is easy (new consumer). **Inserting** a step mid-chain is hard: neighbors' event contracts change |

**Drawbacks:**

- You're building a lot of infrastructure: event stores, queues, worker management. It becomes **its own distributed systems project**.
- Audit trail exists, but **making sense of it at scale** needs custom tooling ("Why did nobody pick up this `PaymentFailed`?" "What chain led to this `InventoryReserved`?").
- **No single place knows the whole flow.** Changing the sequence = changing event contracts across many workers.

**Verdict:** good for mid-complexity. The hairiest workflows want a central coordinator → orchestration.

## 3. Workflow orchestration

Describe a **workflow**: a reliable, long-running process that survives crashes and continues where it left off, **without hand-rolling the infrastructure**. You get the event-driven benefits **plus** a durable saga coordinator.

Two camps:

| | Durable execution engines | Managed workflow systems |
|---|---|---|
| Workflow defined as | **Code** (imperative) | **State machine / DAG** in JSON, YAML, or DSL (declarative) |
| Examples | Temporal, Cadence, DBOS, Hatchet | AWS Step Functions, Google Cloud Workflows, Azure Durable Functions |
| Recovery | **Replays your code** against recorded history | Engine tracks the state machine's **position server-side** and continues |
| Strength | Loops, branches, anything code can do | Visual diagrams, nothing to operate (serverless) |
| Weakness | You operate it (or pay for the cloud version) | Logic must fit the state machine model |

### Durable execution engines (Temporal)

Lineage: AWS Simple Workflow Service → **Cadence** (Uber) → **Temporal** (2019 fork). Mature, open source, widely used.

The workflow looks just like the single-server code. The difference is **how it runs**.

```python
# Temporal Python SDK (sketch)
@workflow.defn
class OrderWorkflow:
    @workflow.run
    async def run(self, order: Order) -> OrderResult:
        opts = dict(
            start_to_close_timeout=timedelta(minutes=5),
            retry_policy=RetryPolicy(maximum_attempts=3),
        )
        payment = await workflow.execute_activity(
            process_payment, order, **opts
        )
        if not payment.success:
            return OrderResult(success=False, error="Payment failed")

        inventory = await workflow.execute_activity(
            reserve_inventory, order, **opts
        )
        if not inventory.success:
            await workflow.execute_activity(refund_payment, order, **opts)
            return OrderResult(success=False, error="Inventory failed")

        await workflow.execute_activity(ship_order, order, **opts)
        await workflow.execute_activity(send_confirmation, order, **opts)
        return OrderResult(success=True)
```

#### Workflows vs activities

| | Workflow | Activity |
|---|---|---|
| What it is | The **recipe**: ordered steps + decisions | One **cooking action**: touches the outside world |
| Examples | `OrderWorkflow.run` | Charge card, call a service, send email |
| Must be | **Deterministic**: same inputs + history → same decisions | **Idempotent**: safe to run more than once |
| Why | Recovery works by **replay** | A crash can leave the engine unsure if it finished, so it **retries** |

- No network calls, DB reads, random numbers, or wall-clock time directly in workflow code. Those go in **activities** (the SDK sandboxes/replays timestamps and randomness for you).
- Temporal **won't** retry an activity that reported success. It only retries in the **gray zone** where it doesn't know.

#### How replay works

Every activity result is written to a **history database**. If a worker crashes, another worker **re-runs the workflow function from the top**; activities already in history return their **recorded result** instead of running again.

```
1. Workflow starts. process_payment runs  ──> result saved to history
2. reserve_inventory runs                 ──> result saved to history
3. 💥 Worker dies
4. New worker replays from the top:
     process_payment    → found in history, return recorded result
     reserve_inventory  → found in history, return recorded result
5. ship_order           → NOT in history → execute live from here
```

Customer charged **once**, inventory reserved **once**, business code never knew a crash happened.

#### Temporal deployment

```
Client ──> API Server ──start workflow──> ┌─────── Temporal Cluster ───────┐
                                          │ Temporal Server ── History DB  │
                                          └───────┬───────────────┬────────┘
                                                  ▼               ▼
                                          Workflow Workers   Activity Workers ──> External
                                          (decide next step) (do the actual call)  Services
```

| Component | Role |
|---|---|
| **Temporal Server** | The **bookkeeper**: hands out tasks, tracks timeouts, records progress. **Never runs your code** |
| **History DB** | Append-only log of workflow decisions + activity results |
| **Workflow workers** | Run the workflow function to **decide** what happens next |
| **Activity workers** | **Execute** activities (the real calls). Can share a process with workflow workers; often split for isolation |

**Division of labor (common confusion):** when the workflow hits `execute_activity(process_payment)`, the workflow worker does **not** call the payment service. It tells the server "schedule this", the server queues it for an **activity worker**, which makes the call and reports back. The workflow worker then resumes from where history ends.

**vs choreography:** the flow lives **explicitly in one piece of code**, not implicitly in who consumes which topic.

#### Signals: waiting on the outside world

- A workflow can **wait for a signal** (e.g. "warehouse worker picked the item").
- More efficient and lower latency than **polling**.
- While waiting it holds **no thread, no CPU, no worker memory**: state is persisted, worker freed, workflow **rehydrated** when the signal arrives.
- That's how a workflow can wait **30 days** for a signature for free.

### Managed workflow systems (Step Functions)

Same flow as an AWS Step Functions state machine:

```json
{
  "StartAt": "ProcessPayment",
  "States": {
    "ProcessPayment": {
      "Type": "Task",
      "Resource": "arn:aws:lambda:...:function:processPayment",
      "Next": "CheckPaymentResult",
      "Catch": [
        {"ErrorEquals": ["States.TaskFailed"], "Next": "PaymentFailed"}
      ]
    },
    "CheckPaymentResult": {
      "Type": "Choice",
      "Choices": [{
        "Variable": "$.paymentResult.success",
        "BooleanEquals": true,
        "Next": "ReserveInventory"
      }],
      "Default": "PaymentFailed"
    }
  }
}
```

- Ugly but functional. In practice AWS shops generate it from real code with **AWS CDK**.
- **Interview tip:** go easy on the "ugly JSON" complaint, especially at Amazon. The real limitation isn't syntax, it's that **logic must fit the state machine model**.
- Under the hood: same thing as durable execution. Orchestrate, call activities, record progress, resume after failure.
- **Code vs declarative** is mostly team preference and **rarely debated** in interviews.

### Implementations

| Tool | Notes |
|---|---|
| **Temporal** | Most powerful open-source option. Waits days/months, full history, workflows are code. You operate it (or buy Temporal Cloud) |
| **AWS Step Functions** | Managed, serverless, JSON state machines. Standard workflows cap at **1 year** duration and **256KB** payloads between states |
| **Azure Durable Functions / Google Cloud Workflows** | Cloud-native, easier to operate than Temporal, less flexible |
| **Apache Airflow** | **Scheduled batch / ETL** DAGs in Python. Not for event-driven, user-facing, long-running flows |
| **DBOS, Hatchet, Netflix Conductor** | Newer/niche. Fine to name-drop. DBOS = durable execution on Postgres; Conductor = JSON-defined |

**For interviews:** the specific pick matters less than you think. What gets you marked down is **not understanding how your pick works**. Pick one, know its **recovery model** and **limits**, say why it fits.

## When to use in interviews

Depth scales with level:

- **Mid-level:** spot that the problem needs a workflow engine and name one.
- **Senior/staff:** defend the choice, walk through **failure handling and compensation**, field the deep dives below.

**Use it when:**

- There's a **state machine / flow chart** in the design.
- **Payment systems** (and anything touching them, like e-commerce): lots of state, must handle failure gracefully. Don't charge for something never delivered.
- **Human-in-the-loop**: e.g. Uber ride matching:

```
Rider ──Request Ride──> Rider Service ──start──> Temporal ──> Matching Workers
                                                                  │
   loop:                                                          ▼
     find nearby drivers, propose ride to next one ──────> Driver Service ──> Driver
     driver accepts (signal)       → notify rider "ride found"
     driver rejects / times out    → try next driver
```

**Listen for:** "if step X fails, we need to undo step Y" or "all steps complete or none do". Clear signal.

**Don't use it for:**

| Case | Use instead |
|---|---|
| Simple async, single step (resize image, send one email) | A **message queue** |
| Synchronous / latency-sensitive (client waits on response) | Plain request/response |
| High-frequency, low-value ops (millions of tiny ops) | Something lighter. Every activity = engine round trips + history writes |

Show maturity: **start simple**, add workflows only when you hit partial failure, long-running steps, complex orchestration, or audit requirements.

## Common deep dives

### "What if the process running your saga crashes partway through?"

- Progress only in memory → after restart you **don't know** whether to push forward, retry, or compensate.
- **Fix: durable progress.** Record completed steps in a store that survives the crash. On restart, read it and **resume forward** or **fire compensations**.
- A recovering coordinator may re-run a step it isn't sure finished → steps **and compensations** must be **idempotent**.
- A workflow engine gives you this **for free**: every completed step is in history, the saga resumes on a new worker.

### "How will you handle updates to the workflow?"

> 10,000 running loan-approval workflows. Add a new compliance check without breaking them.

Workflows run for days/weeks. Deploying 6-step code to a workflow that started as 5 steps can break replay.

| Approach | How | Tradeoff |
|---|---|---|
| **Versioning** | Deploy new version separately. Old runs finish on old code, new runs use new code | Simplest. Doesn't work if the change must apply **immediately** |
| **Migrations** | Update the definition **in place** so running executions pick it up | More complex |

**Migrations by engine type:**

- **Step Functions:** running executions are **pinned** to the definition they started with. To apply a change: stop + restart them, or model the branch into the definition ahead of time. Less migration work, less control.
- **Temporal:** use a **patch** to decide the path deterministically:

```python
if workflow.patched("add-compliance-check"):
    # New executions, and in-flight ones reaching this point
    # for the first time.
    await workflow.execute_activity(new_behavior, ...)
else:
    # Executions whose history already went past here on old code.
    await workflow.execute_activity(legacy_behavior, ...)
```

One deploy serves both old and new workflows without breaking replay.

### "How do we keep workflow state size in check?"

Durable execution persists the **entire history** and replays it, so history can grow large fast.

1. **Small inputs/outputs.** Pass an **ID** that can be looked up, not a huge payload.
2. **Continue-as-New** (Temporal): snapshot the current state, start a **fresh run with empty history** seeded with that state. Picks up at the current position, not step 1. Standard fix for long loops, e.g. a per-user workflow processing events for months.

### "How do we deal with external events?"

> Wait for a customer to sign documents: 5 minutes or 5 days.

Use **signals** + **durable timers**:

```python
@workflow.defn
class DocumentSigningWorkflow:
    def __init__(self) -> None:
        self.signature: SignatureData | None = None

    @workflow.signal
    def document_signed(self, data: SignatureData) -> None:
        self.signature = data

    @workflow.run
    async def run(self, doc_id: str) -> None:
        signed = lambda: self.signature is not None
        await workflow.execute_activity(send_for_signature, doc_id, ...)

        try:
            # Wait up to 30 days for the signature
            await workflow.wait_condition(signed, timeout=timedelta(days=30))
        except asyncio.TimeoutError:
            await workflow.execute_activity(send_reminder, doc_id, ...)
            try:
                # One more week, then give up
                await workflow.wait_condition(
                    signed, timeout=timedelta(days=7)
                )
            except asyncio.TimeoutError:
                await workflow.execute_activity(cancel_document, doc_id, ...)
                return

        await workflow.execute_activity(
            process_signature, self.signature, ...
        )
```

- Signing service webhook → handler calls the engine API with the **workflow ID** → engine wakes the right execution.
- While waiting: **no thread, no worker memory**, just persisted state + a durable timer.
- Same pattern for human tasks, webhook callbacks, external integrations.

### "How can we ensure step X runs exactly once?"

- Engines guarantee "exactly once"... for a narrow definition. If the activity **succeeds but the success report is lost**, the engine **retries**. Bad for refunds or emails.
- **Fix: make the activity idempotent.** Store an **idempotency key** in a DB; check it before the irreversible action.
- **Gotcha:** check + action still aren't atomic. Crash after sending, before recording → duplicate. Shrink the window by recording **both sides**:

| Key state found on retry | Action |
|---|---|
| Nothing | Proceed (mark `IN_PROGRESS` first) |
| `IN_PROGRESS` | Rare and ambiguous. **Park for reconciliation** (ask the email provider what it received). Don't blindly re-fire |
| `COMPLETED` | Skip |

- Precise guarantee: **attempts are at-least-once; the effect is exactly-once** thanks to idempotency.
- True exactly-once **delivery** is impossible across a network.
- Side effects (charge a card, send an email) are **fine in activities**. Idempotency makes them safe to retry.

## Cheat sheet

| Need | Pick |
|---|---|
| Single async step (resize, one email) | **Message queue** |
| Multi-step, each step undoable | **Saga** (steps + compensations) |
| Independent teams, mid-complexity flow | **Choreography** over a durable log (Kafka) |
| Complex, long-running, needs visibility | **Orchestration**: Temporal / Step Functions |
| Survive crashes mid-flow | **Durable progress** (engine history) + idempotent steps |
| Wait on a human / webhook | **Signals** + durable timers, not polling |
| Change a running workflow | **Versioning**, or **patching** (Temporal) |
| Huge workflow history | Pass **IDs** not payloads, **Continue-as-New** |
| "Exactly once" side effect | **Idempotency key** with `IN_PROGRESS` / `COMPLETED` |
| Scheduled batch ETL | **Airflow** |

**Key lines to remember:**

- **Sagas guarantee undo, not atomicity.** 2PC can't hold locks across slow, external services.
- **Compensations fail too.** Give them retries, idempotency, and a human escape hatch.
- **Workflows must be deterministic, activities must be idempotent.**
- **Durable execution = replay against recorded history.** Completed activities aren't re-run.
- **Attempts are at-least-once; effects are exactly-once** via idempotency.
- **Start simple.** Reach for a workflow engine only when you're hand-building one.
