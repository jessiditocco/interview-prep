# API Design

Notes from [Hello Interview — System Design: API Design](https://www.hellointerview.com/learn/courses/system-design/lesson/foundations/api-design).

> **How deep to go:** The API step gets about **5 minutes** in the delivery framework. Interviewers mostly want a reasonable API so you can move on to the harder parts. Frontend, product, and junior roles may weigh it more.

## 1. Picking an API type

| Type | Core idea | Best fit | When to bring it up |
|---|---|---|---|
| **REST** | Resources at URLs + HTTP methods | CRUD web/mobile apps | **Default choice** |
| **GraphQL** | One endpoint, client picks the response shape | Many clients needing different data | Over-fetching / under-fetching comes up |
| **RPC (gRPC)** | Call remote functions; protobuf over HTTP/2 | Internal service-to-service, high performance | Microservices, internal APIs |

- Real-time features (chat, notifications, live updates) need persistent connections: **WebSockets** or **Server-Sent Events** (see the Real-time Updates pattern).
- Common combo: **REST for public APIs, RPC internally.**

## 2. REST

### Model resources, not actions

- Resources are your core entities: events, venues, tickets, bookings.
- Use **plural nouns**. No verbs in the path.

```
GET    /events                    list events
GET    /events/{id}               one event
GET    /venues/{id}               one venue
GET    /events/{id}/tickets       tickets for an event
POST   /events/{id}/bookings      book tickets
GET    /bookings/{id}             one booking
```

| Use | When | Example |
|---|---|---|
| **Nesting (path)** | The relationship is required | `/events/{id}/tickets` |
| **Query params** | Optional filters | `/tickets?event_id=123&section=VIP` |

### HTTP methods

| Method | Purpose | Idempotent? | Example |
|---|---|---|---|
| GET | Read, no side effects | Yes | `GET /events/{id}` |
| POST | Create | **No** | `POST /events/{id}/bookings` |
| PUT | Replace whole resource (or create) | Yes | `PUT /users/{id}` with full object |
| PATCH | Partial update | Not guaranteed | `PATCH /users/{id}` with just `email` |
| DELETE | Remove | Yes | `DELETE /bookings/{id}` |

**Idempotent** = doing it twice has the same effect as doing it once. This matters because clients retry after network failures, and a retried POST could double-book.

### Passing data in

| Where | What it's for | Example |
|---|---|---|
| **Path params** | Which resource | `/events/123` |
| **Query params** | Filter, sort, paginate | `?city=NYC&page=2&limit=20` |
| **Request body** | Payload for create/update | Booking details as JSON |

```
POST /events/123/bookings?notify=true
{
  "tickets": [{ "section": "VIP", "quantity": 2 }],
  "payment_method": "pm_abc123"
}
```

### Returning data

Response = **status code** + **body** (usually JSON).

| Code | Meaning |
|---|---|
| 200 | OK |
| 201 | Created |
| 400 | Bad request |
| 401 | Not authenticated |
| 404 | Not found |
| 429 | Too many requests (rate limited) |
| 500 | Server error |

What interviewers care about: **4xx = client's fault, 5xx = server's fault.** Writing `4XX` is usually fine.

## 3. GraphQL

- Built at Facebook (2012) because mobile and web needed different data from the same REST endpoints.
- Solves two problems:
  - **Endpoint sprawl:** one endpoint per screen/client.
  - **Over-fetching:** endpoints return more than the client needs.
- One endpoint. The client asks for exactly the fields and nested data it wants:

```graphql
query {
  event(id: "123") {
    name
    date
    venue { name city }
    availableTickets
  }
}
```

- **Schema:** define types (`Event`, `Venue`), their relationships, and a `Query` type with fields like `event(id)` and a paginated `events` list.

**Pitfalls**

| Problem | What happens | Fix |
|---|---|---|
| **N+1 queries** | 100 events + their venues = 1 + 100 DB queries | Batching / DataLoader |
| **Authorization** | Must be checked per **field**, not per endpoint | Field-level auth rules |

**Interview tip:** Mention it if over-fetching or many different clients come up. Don't default to it.

## 4. RPC (gRPC)

- Call server functions as if they were local: `getEvent(eventId)`, `createBooking(...)`.
- **gRPC** = Protocol Buffers (binary) + HTTP/2. Faster than JSON over HTTP.
- **Apache Thrift** = similar framework, also from Facebook.
- A `.proto` file defines services and messages. Code is generated for each language, so you get type safety at compile time.

```proto
service BookingService {
  rpc CreateBooking(CreateBookingRequest) returns (Booking);
}
```

**Use it when:**
- Performance matters
- Type safety matters
- Service-to-service calls inside your system
- You need streaming (including both directions)

**Interview tip:** Don't write out internal APIs in the API step unless asked. Just say "services talk over gRPC" during high-level design.

## 5. Nine design principles

| # | Principle | In practice |
|---|---|---|
| 1 | **Resources, not actions** | `/users/{id}/bookings`, not `/getUserBookings` |
| 2 | **Be consistent** | Same naming, params, and response shapes everywhere |
| 3 | **Least surprise** | GET doesn't change data. 200 means success (no `"success": false` in a 200) |
| 4 | **Stateless** | Each request carries everything (token, params, body), so any server can handle it. JWTs help |
| 5 | **Safe retries** | Idempotent methods + idempotency keys on important POSTs |
| 6 | **Paginate anything that grows** | And cap the page size |
| 7 | **Secure by default** | Auth required unless opted out, check ownership, rate limit |
| 8 | **Evolve without breaking** | Adding fields is safe. Renaming/removing/changing meaning needs a new version |
| 9 | **Actionable errors** | Right status class + machine-readable code + human message |

**Interview tip:** Use the principles to justify choices out loud. "I'll add an idempotency key so a retry can't double-book the seat" beats reciting the list.

## 6. Common patterns

### Pagination

| | Offset-based | Cursor-based |
|---|---|---|
| Example | `/events?offset=20&limit=10` | `/events?cursor=abc&limit=10` → returns `next_cursor` |
| Pros | Simple, can jump to page 5 | Stable when rows are added or removed |
| Cons | Duplicates or gaps if data shifts while paging | No easy "jump to page N" |

Offset is usually fine in interviews. Mostly they want to see that you paginated.

### Filtering and sorting

```
GET /events?city=NYC&status=upcoming&sort=-date
```

- Filters are query params.
- `sort=date` is ascending, `sort=-date` is descending.
- Use the same param names everywhere (`status`, not `status` here and `state` there).
- In an interview, show one filtered endpoint and say the rest follow the same rules.

### Idempotency keys

```
Client                                 Server
  │  POST /bookings                       │
  │  Idempotency-Key: 7f3a...  ────────>  │  store key + result
  │  (times out)                          │
  │                                       │
  │  POST /bookings (retry)               │
  │  Idempotency-Key: 7f3a...  ────────>  │  key seen → return stored result
  │  <──────────────── same booking       │  (no double charge)
```

- The client makes one unique key per logical action and reuses it on retries.
- Stripe does this for payments.
- **Bring it up for payments, bookings, and orders.**

### Consistent error responses

```json
{
  "error": {
    "code": "SEAT_UNAVAILABLE",
    "message": "That seat was just booked by someone else."
  }
}
```

- `code`: stable and machine-readable. Clients branch on it.
- `message`: for humans. Can change without breaking clients.
- Same shape on every endpoint. One sentence is enough in an interview.

### Versioning

| | URL versioning | Header versioning |
|---|---|---|
| Example | `/v1/events` | `Accept-Version: v2` |
| Pros | Obvious, easy to route | Cleaner URLs |
| Cons | Version in every URL | Hidden, harder to test in a browser |

Use URL versioning in interviews, though interviewers rarely ask about it.

## 7. Security

### Authentication vs. authorization

| | Question it answers | Example |
|---|---|---|
| **Authentication** | Who are you? | John logs in |
| **Authorization** | Are you allowed to do this? | John can cancel only **his own** bookings |

### API keys vs. JWTs

| | API keys | JWTs |
|---|---|---|
| What | Long random string that identifies an app | Signed token with user info + expiry |
| Stored | In a server DB (with permissions, rate limits) | Nowhere: stateless, verified by signature |
| Best for | Server-to-server, third-party developers | User sessions in web/mobile apps |

```
Authorization: Bearer <token>

JWT payload: { "user_id": 42, "email": "...", "role": "customer", "exp": 1735689600 }
```

JWTs fit distributed systems because any service with the key can verify them without a DB lookup.

**Interview tip:** Say which endpoints need auth and that you'd use JWTs or sessions. It's rarely the focus.

### Role-based access control (RBAC)

Roles bundle permissions:

| Role | Can do |
|---|---|
| `customer` | Book tickets, view own bookings |
| `venue_manager` | Create events, view venue sales |
| `admin` | Everything |

Check both on every request. For `GET /bookings/{id}`: valid token **and** (user owns the booking **or** is an admin).

### Rate limiting

- **Per user:** e.g. N requests per hour.
- **Per IP:** for requests without a login.
- **Per endpoint:** e.g. limit booking attempts per minute to slow down scalpers.
- Do it at the **API gateway** or in middleware. Return **429 Too Many Requests**.
- A short mention is usually enough.

## 8. Cheat sheet

- **Default to REST.** If unsure, say "REST" and move on.
- Spend **about 5 minutes** on the API step. Over-designing it is a more common mistake than under-designing it.
- Focus on **user-facing** APIs. Mention internal gRPC in passing.
- Plural-noun resources, correct HTTP methods, IDs in the path, filters in the query.
- Show judgment: **idempotency keys** on payments/bookings, **pagination** on lists, **auth** on endpoints that need it.
- Skip status code trivia, versioning details, and auth algorithms unless asked.
- When stuck, fall back on: **consistent, predictable, stateless, safe to retry.**
