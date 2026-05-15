# Vector Search — Embedding Dimension Mismatch vs Index Incident

---

## Overview

A **dimension mismatch** between **query embeddings** and **stored vectors** produces **HTTP 400** errors from Azure AI Search, client errors from Qdrant, or silent **degraded** behavior if errors are swallowed. This is one of the highest-frequency incidents after **model upgrades** or **parallel** experiments on shared environments.

---

## Symptoms

- **400** with explicit “expected N dimensions, got M” in error body.
- **Indexing** pipeline fails on first document after embedding service change.

---

## Troubleshooting steps

1. Print **len(embedding)** in ingestion worker logs (integer only).

2. **Portal** — index vector field `dimensions` property.

3. **Diff** embedding deployment name between **indexer** job and **online** query path.

4. **Reindex** plan: full rebuild vs on-the-fly migration strategy.

---

## Resolution actions

### Short-term

- Roll back embedding endpoint config OR **drop** and **recreate** index with correct dimension (with backup).

### Long-term

- **CI** assertion on dimension; **blue/green** index aliases for migrations.

---

## Related files

- `vector_search_index_schema_and_embedding_dimension_healthy_baseline.md`
- `vector_search_400_bad_request_malformed_vector_or_filter_incident.md`

**Dimension mismatch** incident for **vector search**.
