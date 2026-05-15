# Vector Search — Successful Query Baseline (HTTP 200 / OK)

---

## Overview

Baseline for a **successful vector or hybrid search** request: the client receives **expected HTTP 200** (REST) or **OK** status from SDK, **non-empty** hits when the corpus contains matches, and **latency** within SLO for the configured **top-k**, **filter**, and **hybrid** parameters (vector + BM25).

### What “success” includes for RAG

- Retrieved chunks are **relevant** enough for downstream LLM (quality bar, not only HTTP 200).
- **Scores** (cosine, `@search.score`, `distance`) within expected ranges for golden queries.

---

## Representative success patterns

**Pure vector (pseudo-JSON)**

```json
{
  "@odata.count": 1240,
  "value": [
    { "id": "chunk-aa991", "@search.score": 0.812, "content": "..." }
  ]
}
```

**Qdrant-style**

```
status=200 points_returned=8 time_ms=9
```

---

## Healthy latency decomposition

| Phase | Notes |
|-------|--------|
| Embed query | If done in AKS, not always visible in search logs |
| ANN / HNSW search | Dominates for large indexes |
| Post-filter / hybrid BM25 | Extra CPU; can spike with complex OData |

---

## Troubleshooting usage (performance-only)

If **200** but **RAG answers** degrade:

1. Compare **embedding model version** vs index build version.
2. Check **filters** accidentally narrowing results.
3. Plot **p95** search duration from **App Insights** dependency tracking on `Search` calls.

**Kusto (App Insights example)**

```kusto
dependencies
| where TimeGenerated > ago(24h)
| where type == "Azure Search" or target contains "search"
| extend d = duration
| summarize p95=percentile(d,95) by bin(TimeGenerated, 1h), name
| render timechart
```

---

## Prevention

- **Golden** query suite in CI/CD after index rebuilds.

---

## Related files

- `vector_search_empty_or_zero_results_recall_failure_incident.md`
- `vector_search_dimension_mismatch_embedding_vs_index_incident.md`

**Successful query baseline** for **vector search**.
