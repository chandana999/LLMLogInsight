# Vector Search — Quota and Latency Healthy Baseline

---

## Overview

**Quota** and **capacity** for vector search depend on the engine: **Azure AI Search** uses **SKU**, **partitions**, **replicas**, and service-level **limits** (QPS, document counts, vector index size). **Qdrant** self-hosted depends on **CPU**, **RAM**, **disk IOPS**, and **collection** configuration. **Healthy** means headroom on those limits and **stable p95 latency** under expected concurrent query load from **AKS**.

---

## Healthy patterns

| Signal | Interpretation |
|--------|----------------|
| Query latency p95 | Stable week-over-week for same k and filters |
| Throttling / 429 | Rare outside known batch reindex |
| CPU / memory (self-hosted) | Headroom; no OOM restarts |
| Index size growth | Predictable vs ingestion schedule |

---

## Azure AI Search — capacity concepts

- **Partitions** increase index size capacity; **replicas** increase QPS and HA.
- **Semantic ranker** and **vector compression** change CPU profile — re-baseline after enabling.

**CLI**

```bash
az search service show -g <rg> -n <name> --query "{sku:sku,partitionCount:partitionCount,replicaCount:replicaCount}" -o json
```

---

## Kusto — throttle preview (diagnostics dependent)

```kusto
AzureDiagnostics
| where TimeGenerated > ago(7d)
| where ResourceProvider == "MICROSOFT.SEARCH"
| where statusCode_s == "429" or ResultCode == 429
| summarize count() by bin(TimeGenerated, 1h)
| render timechart
```

---

## Prevention

- **Alerts** before hard limits (latency SLO breach, 429 rate, disk >80%).
- **Load tests** with concurrent RAG queries through AKS.

---

## Related files

- `vector_search_429_or_throttling_rate_limit_incident.md`
- `vector_search_disk_or_memory_pressure_incident.md`
- `vector_search_504_or_query_timeout_incident.md`

**Quota and latency baseline** for **vector search**.
