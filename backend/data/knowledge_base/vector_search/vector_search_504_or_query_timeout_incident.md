# Vector Search — HTTP 504 or Query Timeout Incident

---

## Overview

**HTTP 504** or **client-side timeouts** occur when a **search query** exceeds gateway or client **read timeout**, often under **heavy hybrid** workloads, **large** `top`, expensive **facets**, or **cold** index after scale events. Streaming responses are uncommon for search; usually a single JSON response must complete within the timeout window.

---

## Symptoms

- Timeouts only for **complex** queries with big `top` or many **vector subqueries**.
- **Intermittent** after adding **semantic ranker**.

---

## Troubleshooting steps

1. Reduce **top**, simplify **filter**, disable optional features to bisect.

2. Increase **HttpClient** timeout in AKS if safe after load test.

3. **Kusto** — dependency duration for search calls from App Insights.

4. **Azure AI Search** — check **query log** for slow operations if enabled.

---

## Resolution actions

### Short-term

- Tune query; scale **replicas**; add **caching** for hot queries.

### Long-term

- **Two-tier** retrieval (cheap recall + rerank) to cut latency.

---

## Related files

- `vector_search_quota_and_latency_healthy_baseline.md`

**504 / timeout** incidents for **vector search**.
