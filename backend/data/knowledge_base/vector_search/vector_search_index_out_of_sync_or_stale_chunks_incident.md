# Vector Search — Index Out of Sync or Stale Chunks Incident

---

## Overview

The **vector index** can diverge from the **source of truth** (blob storage, SQL, CMS) when **incremental indexing** fails, **delete** events are missed, **dual-write** bugs occur in the app, or **indexer** is paused. Users see **stale answers** or **missing** new documents even when search returns **200** with hits.

---

## Symptoms

- **New** documents never appear in RAG answers.
- **Deleted** sensitive content still retrievable (compliance incident).

---

## Root cause analysis

### Primary causes

1. **Indexer** failures or throttling; **change tracking** not configured on data source.
2. **Application** writes to DB but **forgets** to enqueue index update.
3. **Soft delete** flag not mapped into search filter.
4. **Wrong alias** still pointing to old index after rebuild.

---

## Troubleshooting steps

1. **Indexer status** (Azure AI Search) — last success, errors, item counts.

2. Compare **row count** / blob count vs **document count** in index (approximate).

3. **Kusto** on indexer logs if exported.

4. **Spot-check** known document ids via get-by-id APIs.

---

## Resolution actions

### Short-term

- **Reset** indexer with caution; replay from known watermark; fix bug in writer path.

### Long-term

- **Outbox** pattern for reliable indexing; **CDC** where appropriate; compliance audits.

---

## Related files

- `vector_search_empty_or_zero_results_recall_failure_incident.md`
- `vector_search_azure_ai_search_indexer_or_skillset_failure_incident.md`

**Index staleness / sync** incidents for **vector search**.
