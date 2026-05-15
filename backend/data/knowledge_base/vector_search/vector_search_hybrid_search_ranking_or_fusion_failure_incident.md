# Vector Search — Hybrid Search Ranking or Fusion Failure Incident

---

## Overview

**Hybrid search** combines **vector** similarity with **BM25** lexical scoring (and optionally **semantic rankers**). Failures appear as **unexpected ranking**, **irrelevant** top results, or **latency** explosions when fusion parameters or **reranker** steps are misconfigured. HTTP may remain **200** while **RAG quality** collapses.

---

## Symptoms

- A **good** lexical match is ranked below a weak **vector** neighbor (or the reverse).
- **Latency** doubles after enabling **semantic** or **L2 rerank** features.
- **Golden** queries regress on **MRR** / **nDCG** in offline eval without code deploy (config-only change).

---

## Log samples

```
2026-05-22T11:00:00Z [rag-gateway] hybrid=true semantic=true top=50 rerank=true latency_ms=4200 hit_count=3 max_score=0.41
```

```
2026-05-22T11:00:01Z [rag-gateway] hybrid=true semantic=false top=12 rerank=false latency_ms=180 hit_count=3 max_score=0.78
```

---

## Root cause analysis

### Primary causes

1. **Wrong fusion** mode or weights for your corpus (code-heavy vs natural language-heavy).
2. **Analyzer** mismatch between query and indexed fields (stemming, language).
3. **Semantic configuration** not aligned with index **language** or **content type**.
4. **Over-fetch** (`top` very high) before rerank, causing **CPU** blowup on the service.
5. **Stale** lexical fields (title/body not updated) while vectors were refreshed.

---

## Troubleshooting steps

1. In staging, **A/B** disable the vector leg vs the lexical leg to isolate contribution.

2. Capture **raw scores** for the top 20 for failing queries (log **scores** and **ids** only, not PII).

3. Review **Azure AI Search** semantic / scoring profile documentation for your `api-version` and SKU.

4. Reduce **`top`** and apply **rerank** only on a shortlist (for example 20–50 candidates, not 500).

5. Validate **index schema**: searchable fields, vector field name, and **scoring profile** bindings.

---

## Resolution actions

### Short-term

- Tune fusion weights; fix analyzers; reduce `top`; temporarily disable semantic ranker under load.

### Long-term

- Maintain an **offline** evaluation set (nDCG, MRR) as a release gate; version scoring profiles in IaC.

---

## Related files

- `vector_search_empty_or_zero_results_recall_failure_incident.md`
- `vector_search_504_or_query_timeout_incident.md`
- `vector_search_quota_and_latency_healthy_baseline.md`

**Hybrid ranking / fusion** incidents for **vector search**.
