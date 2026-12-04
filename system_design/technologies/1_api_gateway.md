# API Gateway

Notes from Hello Interview — Key Technologies — API Gateway.

> **Why it matters:** In a microservices architecture, an API Gateway is the **single entry point** for all client requests. It **routes** each request to the right backend service and handles shared middleware (auth, rate limiting, etc.) in one place. Think of a hotel front desk: guests don't need to know where housekeeping or maintenance is; they just ask the front desk.

> **Interview tip:** Many candidates add a gateway, list all the middleware it does, and **never mention the main reason it's there: request routing.** Say: *"I'll add an API Gateway to handle routing and basic middleware"* and move on. Spending too long on it is a bigger risk than spending too little.

| ✅ Is | ❌ Isn't |
|---|---|
| A thin, simple, (usually) **stateless** front door | The interesting part of your design |
| The place for **routing** and **cross-cutting concerns** | Business logic |
| Essential with **microservices** | Needed for a simple client → monolith setup |

## Why it exists

As monoliths were split into microservices, clients would otherwise have to know about and call many services directly.

| Without a gateway | With a gateway |
|---|---|
| Client knows every service's address | Client knows one URL |
| Auth / rate limiting duplicated in each service | Done once, centrally |
| Internal changes break clients (tight coupling) | Internal structure hidden behind a stable external API |

## Request flow

```
                         ┌──────────────────────────────┐
  GET  /business/:id ──▶ │         API Gateway          │ ──▶ Business Service
  POST /review       ──▶ │ 1. Validate request          │ ──▶ Review Service
  POST /message      ──▶ │ 2. Run middleware (auth, RL) │ ──▶ Messaging Service
        Client           │ 3. Route to correct service  │
                         │ 4. Transform response        │
                         │ 5. (Optional) cache response │
                         └──────────────────────────────┘
```

| # | Step | What happens |
|---|---|---|
| 1 | **Validate** | Check URL, required headers, body format. Reject bad requests early so backends don't waste work. |
| 2 | **Middleware** | Auth, rate limiting, IP allow/deny lists, etc. |
| 3 | **Route** | Look up the backend service in the routing table and forward. |
| 4 | **Backend call** | Service handles the request (possibly over a different protocol, e.g. gRPC). |
| 5 | **Transform response** | Convert to the format the client expects (e.g. gRPC → JSON). |
| 6 | **Cache** (optional) | Store the response for future identical requests. |

### 1) Request validation

- Is the URL valid? Are required headers (e.g. API key) present? Does the body match the expected schema?
- Example: a mobile app sends malformed JSON → the gateway rejects it with a helpful error, and no backend is touched.

### 2) Middleware

Possible middleware:

| | | |
|---|---|---|
| **Authentication (JWT)** ⭐ | **Rate limiting** ⭐ | **IP allow/deny lists** ⭐ |
| SSL termination | Logging & monitoring | Response compression |
| CORS headers | Request size limits | Response timeouts |
| API versioning | Traffic throttling | Service discovery integration |

⭐ = the ones most worth mentioning in interviews. Only bring up middleware with a purpose, and don't dwell on it.

### 3) Routing

The gateway keeps a **routing table** mapping requests to services, based on:

- URL path (`/users/*` → user service)
- HTTP method (GET, POST, ...)
- Query parameters
- Request headers

```yaml
routes:
  - path: /users/*
    service: user-service
    port: 8080
  - path: /orders/*
    service: order-service
    port: 8081
  - path: /payments/*
    service: payment-service
    port: 8082
```

### 4) Backend communication & 5) Response transformation

Internal services can use whatever protocol is most efficient (e.g. gRPC). The gateway translates, so clients still see a clean HTTP/JSON API. (Protocol translation is relatively uncommon in practice.)

```
Client:   GET /users/123/profile                       (HTTP)
Gateway → userService.getProfile({ userId: "123" })    (gRPC)
Gateway → { "userId": "123", "name": "John Doe",       (JSON over HTTP)
            "email": "john@example.com" }
```

### 6) Caching

Cache when the same input always gives the same output and the data is **not user-specific** and changes rarely.

| Strategy | Description |
|---|---|
| Full response caching | Cache the whole response for hot endpoints |
| Partial caching | Cache only the parts that rarely change |
| Invalidation | TTL-based or event-based |

Store in memory on the gateway, or in a distributed cache like **Redis**.

## Scaling

### Horizontal scaling

Gateways are **stateless**, so just add more instances behind a load balancer.

| Load balancing layer | Who does it |
|---|---|
| **Client → Gateway** | A dedicated LB in front of the gateways (AWS ELB, NGINX) |
| **Gateway → Service** | The gateway itself, across backend service instances |

```
Clients ──▶ Load Balancer ──▶ [Gateway] [Gateway] [Gateway] ──▶ Services
```

> In an interview, one box labeled **"API Gateway + Load Balancer"** is usually enough. Don't get bogged down in entry points.

### Global distribution

For users around the world, deploy gateways close to them (like a CDN):

- **Regional deployments**: gateway instances in multiple regions
- **GeoDNS**: route each user to the nearest gateway
- **Config sync**: keep routing rules and policies consistent across regions

## Popular API Gateways

**Managed** (easiest, most expensive):

| Gateway | Highlights |
|---|---|
| **AWS API Gateway** | AWS integration, REST + WebSocket, throttling, API keys/usage plans, Lambda, CloudWatch |
| **Azure API Management** | Strong OAuth / OpenID Connect, policy-based config, developer portal |
| **Google Cloud Endpoints** | GCP integration, strong gRPC support, auto OpenAPI docs |

**Open source** (more control, on-prem):

| Gateway | Highlights |
|---|---|
| **Kong** | Built on NGINX, big plugin ecosystem, traditional + service mesh modes |
| **Tyk** | Native GraphQL, built-in analytics, multi-data-center |
| **Express Gateway** | Node.js, lightweight, good for Node microservices |

## When to propose one

| Use it ✅ | Skip it ❌ |
|---|---|
| Microservices architecture | Simple client ↔ monolith |
| Multiple backend services behind one external API | Single client type, single service |
| You want to decouple internal structure from the public API | It would only add complexity |

## Cheat sheet

| Topic | Key point |
|---|---|
| What | Single entry point for client requests |
| #1 job | **Request routing** (don't forget to say it!) |
| Middleware to name | Auth, rate limiting, IP allow/deny lists |
| Flow | Validate → middleware → route → backend → transform → (cache) |
| State | Stateless → scale horizontally behind an LB |
| Global | Regional deployments + GeoDNS + config sync |
| Caching | Only non-user-specific, rarely changing responses; in-memory or Redis |
| When | Microservices: yes. Simple monolith: no |
| Interview script | *"API Gateway handles routing and basic middleware."* Move on. |
