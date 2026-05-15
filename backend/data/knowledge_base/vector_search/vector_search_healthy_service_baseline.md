# Vector Search — Healthy Service Baseline

---

## Overview

This document defines a **healthy baseline** for **vector search** in LLM/RAG architectures: whether you use **Azure AI Search** (formerly Cognitive Search), **Qdrant**, **pgvector**, or another engine, operations should show **stable latency**, **low error rates**, **predictable recall** on golden queries, and **healthy index/collection** statistics (document count, vector count, storage). Use this file during incidents to answer **what changed** versus normal.

### Scope

- **Cloud managed**: Azure AI Search service health, replicas, partitions.
- **Self-hosted**: Qdrant cluster or container health, disk, memory.
- **Application layer**: embedding pipeline feeding the index stays in sync with schema.

---

## Healthy indicators

**Availability and errors**

- Search/query APIs return **2xx** consistently; **5xx** near zero over your chosen window.
- **429** or **throttling** signals rare outside known reindex bursts.

**Latency**

- **p50/p95/p99** query latency stable for fixed **golden** query set (same vectors, same top-k).
- Vectorization (if synchronous) within SLO.

**Data plane**

- **Document count** / vector count monotonically increases during ingestion, then plateaus between jobs.
- **No** sudden drop in index size without a planned purge.

**Security**

- **401/403** rates flat at expected background noise, not cliffs.

---

## Representative healthy log lines (generic)

```
2026-05-22T08:00:00Z [vector-search] service=search-prod operation=search index=kb-chunks-01 latency_ms=28 results=8 status=200
2026-05-22T08:00:01Z [qdrant] collection=kb_chunks points=1849202 status=green avg_query_ms=12
```

---

## Metrics baseline (adapt to your engine)

| Signal | Healthy pattern |
|--------|-----------------|
| Search latency p95 | Within historical band for same k and filter |
| Throttling / 429 | Near zero outside batch |
| Index size | Matches ingestion expectations |
| Indexer success rate (Azure AI Search) | ~100% between scheduled runs |

**Azure AI Search — CLI (illustrative)**

```bash
az search service show -g <rg> -n <service-name> --query "{status:status,partitionCount:partitionCount,replicaCount:replicaCount}" -o json
```

---

## Golden query checks

Maintain a **small suite** of stored queries with expected **minimum recall** (e.g. known chunk id must appear in top 5). Run:

- After **embedding model** change.
- After **index schema** or **analyzer** change.
- After **region** failover drills.

---

## Log Analytics (Azure AI Search — illustrative)

```kusto
AzureDiagnostics
| where TimeGenerated > ago(24h)
| where ResourceProvider == "MICROSOFT.SEARCH"
| where statusCode_s == "200" or ResultCode == 200
| summarize count() by bin(TimeGenerated, 1h)
| render timechart
```

Table/column names depend on diagnostic settings.

---

## Prevention strategies

1. **Synthetic** search canary every N minutes.
2. **Dashboards** on latency, throttle, index size, indexer last success.
3. **Version pinning** for embedding models with documented upgrade path.

---

## Operational checklist (weekly)

- [ ] Review index/collection size vs disk budget.
- [ ] Review slow query log or Application Insights dependency duration.
- [ ] Confirm backup / export jobs succeeded (if used).

---

## Related knowledge base files

- `vector_search_successful_query_baseline.md`
- `vector_search_quota_and_latency_healthy_baseline.md`
- `vector_search_connection_dns_or_tls_failure_incident.md`
- `vector_search_azure_ai_search_indexer_or_skillset_failure_incident.md`
- `vector_search_disk_or_memory_pressure_incident.md`
- `vector_search_429_or_throttling_rate_limit_incident.md`

**Healthy vector search baseline** (multi-engine).
