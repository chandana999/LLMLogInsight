# Vector Search — HTTP 429 or Throttling / Rate Limit Incident

---

## Overview

**Throttling** in vector search appears as **HTTP 429** (Azure AI Search REST), **resource exhausted** messages from SDKs, or **slow reject** patterns in self-hosted engines under **QPS** or **CPU** saturation. RAG systems amplify throttling when **each user message** triggers **multiple** sub-queries (hybrid + semantic + multi-collection fan-out).

---

## Symptoms

- **429** or `TooManyRequests` correlated with marketing launches or batch reindex + heavy query overlap.
- **p95 latency** climbs just before 429 spike.
- **AKS** logs show retry storms on search client without backoff.

---

## Log samples

```
2026-05-22T10:00:00Z [azure-search] index=kb-chunks operation=search http_status=429 message="You are sending too many requests"
```

```
2026-05-22T10:00:01Z [qdrant] collection=kb_chunks status=429 reason=rate_limited
```

---

## Root cause analysis

### Primary causes

1. **Insufficient** replicas/partitions or SKU for concurrent RAG load.
2. **Fan-out**: N internal searches per user turn without batching.
3. **Indexer** and **online queries** competing during full reindex.
4. **Retry amplification** without jitter.

### Azure AI Search specifics

- **Per-service** and **per-index** limits depend on SKU; check Microsoft documentation for your tier.
- **Semantic ranking** adds cost per query.

---

## Troubleshooting steps

1. **Confirm** 429 from search vs upstream (APIM may wrap codes).

2. **Metrics** — QPS, throttled search documents (if available), CPU on service.

3. **Azure CLI** — verify SKU, replicas, partitions.

4. **Kusto**

   ```kusto
   AzureDiagnostics
   | where TimeGenerated > ago(6h)
   | where ResourceProvider == "MICROSOFT.SEARCH"
   | where statusCode_s == "429"
   | summarize count() by bin(TimeGenerated, 1m)
   ```

5. **AKS** — count outbound search RPS per pod; add **client-side** semaphore.

---

## Resolution actions

### Short-term

- **Backoff** + cap concurrency; pause batch reindex; **scale out** replicas (Azure AI Search) or **pods** (Qdrant cluster).

### Long-term

- **Cache** frequent queries; reduce redundant sub-queries; **upgrade** SKU with capacity planning.

---

## Prevention

- **Alerts** on 429 rate and latency SLO; load tests with RAG concurrency model.

---

## Related files

- `vector_search_quota_and_latency_healthy_baseline.md`
- `vector_search_503_service_unavailable_incident.md`

**429 / throttling** incident for **vector search**.
