# Vector Search — Empty or Zero Results (Recall Failure) Incident

---

## Overview

HTTP **200** with **empty** `@search.value` or zero hits is a **semantic incident**: wrong **embedding model**, **overly strict filter**, **wrong index/alias**, **empty index** after failed ingestion, or **vector query** returning no neighbors above threshold. Users experience “**no context**” in RAG even when the platform is “healthy.”

---

## Symptoms

- **Sudden** drop in **hit count** for golden queries.
- **After** embedding model change without reindex.
- **After** `tenant_id` filter change in AKS.

---

## Root cause analysis

### Primary causes

1. **Wrong index** or **alias** pointing to empty replica.
2. **Filter** excludes all documents (`tenant_id eq 'null'` bug).
3. **Embedding** space drift: query vectors not comparable to stored vectors.
4. **Minimum score** / **distance threshold** too aggressive in app layer.
5. **Language** mismatch (query language vs indexed content) hurting lexical hybrid leg.

---

## Troubleshooting steps

1. Run **count** query without vector clause to verify index not empty.

2. **Remove filters** incrementally in staging.

3. Compare **embedding version** in AKS config vs indexer pipeline.

4. **Sample** raw scores from engine; plot distribution vs historical baseline.

---

## Resolution actions

### Short-term

- Fix filter/alias; rollback embedding change; lower threshold temporarily with QA sign-off.

### Long-term

- **Golden** query monitoring; automatic alert on zero-hit rate anomaly.

---

## Related files

- `vector_search_index_out_of_sync_or_stale_chunks_incident.md`
- `vector_search_dimension_mismatch_embedding_vs_index_incident.md`
- `vector_search_successful_query_baseline.md`

**Empty / zero results** (recall) incidents for **vector search**.
