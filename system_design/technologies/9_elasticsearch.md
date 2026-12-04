# Elasticsearch

Notes from Hello Interview — Key Technologies — Elasticsearch.

> **Why it matters:** Many designs need search: *"I have lots of things and want to find the right ones"*, with filtering, sorting, ranking and faceting. Postgres full-text search is often enough, but at scale or for richer search you reach for a purpose-built engine. Elasticsearch is the best-known one.

> **Two interview angles:**
> 1. **Using it**: product-style and startup interviews. Very few search problems are too complex for it.
> 2. **How it works**: infra-heavy roles (especially cloud companies). Some interviewers ask you to *pretend it doesn't exist* and explain the core ideas yourself.

| ✅ Is | ❌ Isn't |
|---|---|
| A distributed search engine built on **Apache Lucene** | Your primary database / source of truth |
| Great for **read-heavy** search, filtering, geo, ranking | Good for write-heavy or rapidly updating data |
| Usually fed via **CDC** from Postgres / DynamoDB | Strongly consistent (results can be stale) |

## Basic concepts

```
 Index: books            Mapping
 ┌──────────────────┐    ┌─────────────────┐
 │ Doc 1            │    │ title: text     │
 │  title: Gatsby   │    │ price: float    │
 │  price: 10.99    │    └─────────────────┘
 │ Doc 2            │
 │  title: 1984     │    ← title, price are fields
 │  price: 9.99     │
 └──────────────────┘
```

| Term | Meaning | SQL analogy |
|---|---|---|
| **Document** | One unit of data you search over, a JSON object | Row |
| **Index** | Collection of documents | Table |
| **Mapping** | Schema: fields, types, how each is analyzed/indexed | Schema |
| **Field** | A key-value pair in a document | Column |

> "Index" here means a collection of documents, not the general meaning (a helper data structure that speeds up lookups).

### Mappings matter

```json
{
  "properties": {
    "id":        { "type": "keyword" },
    "title":     { "type": "text" },
    "price":     { "type": "float" },
    "createdAt": { "type": "date" }
  }
}
```

| Type | Behavior | Think |
|---|---|---|
| `keyword` | Whole value, not tokenized. Exact match, sorting | Hash table |
| `text` | Tokenized for full-text search ("contains word X") | Inverted index |
| Others | `nested`, `geo_point`, `geo_shape`, custom analyzers, embeddings (semantic search) | |

- **Only map fields you actually search.** Every mapped field adds memory overhead. If a User has 10 fields but you search on 2, mapping all 10 wastes memory and money.
- Much of your control over query performance comes from the mapping and cluster settings.

## Basic use (REST API)

| Operation | Request |
|---|---|
| Create index | `PUT /books` with `number_of_shards`, `number_of_replicas` (default dynamic mapping) |
| Set mapping | `PUT /books/_mapping` |
| Add doc | `POST /books/_doc` → returns `_id`, `_version` |
| Replace doc | `PUT /books/_doc/<id>` (whole document) |
| Safe replace | `PUT /books/_doc/<id>?version=1` (fails if the version changed) |
| Partial update | `POST /books/_update/<id>` with `{"doc": {"price": 14.99}}` |
| Search | `GET /books/_search` with a JSON query body |

### Nested vs separate index

```json
"reviews": {
  "type": "nested",
  "properties": {
    "user":    { "type": "keyword" },
    "rating":  { "type": "integer" },
    "comment": { "type": "text" }
  }
}
```

This is the **denormalize vs normalize** tradeoff, and picky interviewers may ask about it:

| Nest reviews inside books | Separate `reviews` index |
|---|---|
| Reviews rarely updated, often queried with the book | Reviews updated often or queried on their own |

### Concurrency: optimistic concurrency control

- Every write returns a `_version`.
- A full `PUT` can overwrite someone else's concurrent change.
- `?version=N` → only write if the version still matches, otherwise error → client retries.
- `_update` makes partial-update semantics explicit. This matters because ES is **distributed and async**, and requests can arrive out of order.

> These API choices are good material for API design questions.

## Search

Queries are JSON. A `GET` with a body works; behind strict proxies use `POST` or the query string instead.

```json
// "Great" in title AND price <= 15
{
  "query": {
    "bool": {
      "must": [
        { "match": { "title": "Great" } },
        { "range": { "price": { "lte": 15 } } }
      ]
    }
  }
}
```

```json
// Books with an "excellent" review rated >= 4
{
  "query": {
    "nested": {
      "path": "reviews",
      "query": {
        "bool": {
          "must": [
            { "match": { "reviews.comment": "excellent" } },
            { "range": { "reviews.rating": { "gte": 4 } } }
          ]
        }
      }
    }
  }
}
```

The response has `hits` with each doc's `_id`, relevance `_score`, and `_source` (the original JSON, unless you turn it off).

### Geospatial search

Very relevant for Yelp / Uber / location-based designs. ES handles this much better than a relational DB.

| Type | Stores | Use for |
|---|---|---|
| `geo_point` | One lat/lon | Restaurant locations, check-ins, addresses |
| `geo_shape` | Polygons, lines, circles, boxes | Delivery zones, city boundaries, coverage areas |

```json
// Within 5km of a point
{
  "query": {
    "geo_distance": {
      "distance": "5km",
      "location": { "lat": 40.7128, "lon": -74.0060 }
    }
  }
}
```

- Combine with other filters in a `bool` query, e.g. "Italian restaurants within 2 miles, sorted by rating".
- Under the hood: **BKD trees** (k-d trees optimized for block storage) index `geo_point`, so ES narrows the search in **2D at once**. A B-tree on lat and lon separately can't do that. ES also uses geohashes and R-tree-like structures.

## Sorting

| Kind | Example |
|---|---|
| Basic | `"sort": [{ "price": "asc" }]` |
| Multi-field | `[{ "price": "asc" }, { "publish_date": "desc" }]` |
| Script (Painless) | `"_script": { "source": "doc['price'].value * 0.9" }`, sort by a computed value |
| Nested | `"reviews.rating": { "order": "desc", "mode": "max", "nested": { "path": "reviews" } }` |
| **Relevance (default)** | No sort → by `_score`, which is closely related to **TF-IDF** |

> **TF-IDF** (term frequency × inverse document frequency) is worth 10 minutes to learn. It's useful in many contexts.

## Pagination

| Method | How | Pros | Cons |
|---|---|---|---|
| **from / size** | `"from": 0, "size": 10` | Simple, can jump to any page | Deep pages (>10k) are expensive: every request re-sorts all earlier docs |
| **search_after** | Pass the last hit's sort values as a bookmark | Efficient deep paging | Forward only, client stores the bookmark, results can shift (missed or duplicate docs) |
| **PIT + search_after** (cursor) | Open a point in time, page through with `search_after` | **Consistent snapshot** even while the index changes | Stateful, more overhead, must close the PIT |

```json
// search_after: sort must include a unique tiebreaker (_id)
{
  "size": 10,
  "query": { "match": { "title": "elasticsearch" } },
  "sort": [{ "date": "desc" }, { "_id": "desc" }],
  "search_after": [1463538857, "654323"]
}
```

PIT flow:

```
POST /my_index/_pit?keep_alive=1m        → returns pit id
GET  /_search  { "pit": {id, keep_alive}, "sort": [...] }              page 1
GET  /_search  { "pit": {...}, "sort": [...], "search_after": [...] }  page 2+
DELETE /_pit   { "id": "..." }                                         close
```

> `search_after` values are a bookmark in the sorted results, not a position on disk. The query is re-run for every page.

## How it works

**Elasticsearch = distributed orchestration on top of Lucene.**

| Elasticsearch handles | Lucene handles |
|---|---|
| Cluster coordination, APIs, aggregations, real-time, distribution | The actual search: indexing and querying on one machine |

### Node types

| Node | Role | Analogy |
|---|---|---|
| **Master** | Cluster-level ops: add/remove nodes, create/delete indices | Admin |
| **Data** | Stores the data and runs search on its shards (many of these) | Storage + search |
| **Coordinating** | Receives client requests, fans out to shards, merges results | Frontend |
| **Ingest** | Transforms documents before indexing (pipelines) | ETL |
| **Machine Learning** | ML tasks | |

- One instance can have several roles (e.g. master-eligible + coordinating). Large deployments use dedicated hosts: ingest is CPU-heavy, data needs disk I/O and memory.
- Data nodes can be **hot / warm / cold / frozen** depending on how recent the data is and how often it's queried.
- On startup, the **seed nodes** (master-eligible) run **leader election**. One active master, the others on standby.

```
Write:  Client → Ingest (pipeline) → Data Node 1 (primary) → Data Node 2 (replica) → ack
Search: Client → Coordinating → query relevant shards on Data 1 & 2 in parallel
                              ← partial results ← merge & sort → Client
```

### Data nodes: the "Russian dolls"

```
Index
 ├── Shard 1 (primary A, replica B)
 │     └── Lucene index
 │           ├── Segment 1
 │           ├── Segment 2
 │           └── Segment 3
 └── Shard 2 (primary A, replica B)
       └── Lucene index → Segments...
```

| Layer | Purpose |
|---|---|
| **Shard** | Splits the docs (and their index structures) across hosts. Searched **in parallel**, merged by the coordinating node |
| **Replica** | Exact copy of a shard. Gives **high availability** and **more read throughput** (X TPS per copy × Y copies ≈ X·Y TPS). The coordinator load-balances across copies |
| **Lucene index** | **1:1 with a shard**. Shard ops (merge, split, refresh, search) are really Lucene ops |
| **Segment** | **Immutable** base unit of indexed data |

Data nodes keep the raw `_source` separate from the Lucene search structures. Queries run in two phases:

1. **Query phase**: find matching doc IDs using the index structures.
2. **Fetch phase**: (optionally) pull the source documents.

> The best queries never touch `_source`. Pull the fields you need into the index.

Oversimplified: **ES = availability + scalability on top of a big bag of Lucene indexes.**

### Lucene segments: CRUD on immutable data

| Op | How it works |
|---|---|
| **Insert** | Buffer writes into a batch, build a new segment, flush it to disk |
| **Merge** | Too many segments → build one new segment from several, drop the old ones |
| **Delete** | Each segment keeps a set of deleted IDs and hides those docs. The data stays until a merge cleans it up |
| **Update** | Soft-delete the old doc + insert a new one. **Slower than insert** because of the bookkeeping. This is why ES is bad for rapidly changing data |

Benefits of immutability:

- **Fast writes**: append new segments, never modify old ones
- **Easy caching**: no invalidation worries
- **Simple concurrency**: reads never see data change mid-query
- **Easy recovery**: segment state is always known and consistent
- **Better compression**, and **faster search** with optimized structures

Costs: periodic merges, and temporary extra storage until cleanup.

### Segment data structures

**Inverted index** (the heart of Lucene): map each token → the docs that contain it.

```
Docs                          Inverted index
12: "lazy dog"                lazy → [12, 53]
53: "lazy days are best days" dog  → [12]
                              days → [53]
                              best → [53]  ...
```

Two ways to make finding things fast: (1) organize the data by how you'll retrieve it (scan O(n) → sorted O(log n) → hash O(1)), or (2) **copy it** and organize the copy that way. The inverted index does both and turns an O(n) scan into an O(1) lookup.

**Doc values**: a **columnar** store of one field for every doc in the segment.

- Problem: to sort matches by `price`, a row store reads whole documents just to get one field.
- Solution: store `price` contiguously, like Spark or Redshift do.
- **Inverted index → which docs match. Doc values → sort / aggregate them.**

### Coordinating nodes & query planning

The coordinating node parses the query, picks which shards/nodes to hit, merges the results, and runs the **query planner**.

Example: searching `"bill nye"`. "bill" matches millions of docs, "nye" only hundreds.

| Plan | Cost |
|---|---|
| Hash set of "nye" docs, scan "bill" docs for intersection, then phrase check | Cheaper |
| Hash set of "bill" docs, scan "nye" docs | Expensive |
| Load all "nye" docs and string-search | Cheap-ish |
| Load all "bill" docs and string-search | Very expensive |

The planner keeps **statistics** (field types, term popularity, doc lengths) and picks the fastest plan. Plans can differ by orders of magnitude. Adapting to the data is why databases are so powerful.

## In your interview

```
 Writes → Postgres / DynamoDB ──CDC──▶ Elasticsearch ◀── search queries
          (source of truth)
```

| Guideline | Why |
|---|---|
| **Don't use it as your database** | Search engine first. History of consistency and durability issues. Persist data elsewhere |
| **Read-heavy only** | Updates are expensive (soft delete + reinsert). Don't store like counts or impressions. Use a write buffer if needed |
| **Eventually consistent** | Results can be stale, sometimes very stale |
| **Denormalize** | Not relational. Aim for results in 1–2 queries. Do the transformation on the write side |
| **Might be overkill** | < 100k docs or rarely changing data → try your primary DB first |
| **Keep it in sync** | Sync failures cause drift, a common source of bugs. Use CDC |

> Be ready to **justify** choosing ES over alternatives and to discuss its limitations.

## Lessons to reuse elsewhere

| Lesson | From ES |
|---|---|
| **Immutability** at the right layer enables caching, compression and simpler concurrency | Immutable segments |
| **Separate query execution from storage** so each can be optimized independently | Coordinating vs data nodes |
| **Index for your access patterns** | Inverted index (search) + doc values (sort/aggregate) |
| **Distribution adds complexity** | Consistency, partitions, CAP tradeoffs |
| **Tailored data structures** win | Skip lists, finite state transducers, BKD trees |

## Cheat sheet

| Topic | Key point |
|---|---|
| What | Distributed search engine on Lucene |
| Concepts | Document ≈ row, index ≈ table, mapping ≈ schema |
| `keyword` vs `text` | Exact match/sort vs tokenized full-text |
| Mapping | Only map searchable fields (memory) |
| Concurrency | `_version` → optimistic concurrency control |
| Geo | `geo_point` / `geo_shape`, `geo_distance`, BKD trees |
| Default ranking | `_score` ≈ TF-IDF |
| Pagination | from/size (shallow), search_after (deep), PIT + search_after (consistent) |
| Hierarchy | Index → shards (+replicas) → Lucene index → immutable segments |
| Updates | Soft delete + reinsert, cleaned up on merge |
| Structures | Inverted index (find) + doc values (sort/aggregate) |
| Query phases | Query (IDs) → fetch (`_source`) |
| Nodes | Master, data, coordinating, ingest, ML |
| Interview use | Attach via CDC to the source-of-truth DB. Read-heavy, eventually consistent, denormalized |
