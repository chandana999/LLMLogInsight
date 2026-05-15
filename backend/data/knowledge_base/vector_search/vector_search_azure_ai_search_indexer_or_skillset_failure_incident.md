# Vector Search — Azure AI Search Indexer or Skillset Failure Incident

---

## Overview

**Indexers** pull or push documents from **data sources** (Blob, SQL, Cosmos DB, and others) into an Azure AI Search **index**. **Skillsets** enrich documents (OCR, entity recognition, **Azure OpenAI** / embedding skills, custom Web API skills). When an indexer or skill fails, the **online** search API may still return **200**, but **documents are missing**, **vectors are null**, or **fields** are empty—breaking RAG without a traditional “outage.”

---

## Symptoms

- Indexer **last result** = `transientFailure` or `persistentFailure` in the portal or REST `status`.
- **Document count** flatlines during expected ingestion windows.
- **Skill** errors referencing Key Vault, **429** from embedding endpoint, or **timeout** from custom skill HTTP.
- Search returns hits with **empty** `content_vector` or missing `chunk_text` after a pipeline change.

---

## Log samples

```
2026-05-22T08:00:00Z [azure-search-indexer] indexer=kb-indexer status=failed errors=12 message="Could not execute skill because Web Api skill response"
```

```
2026-05-22T08:00:05Z [azure-search-indexer] skill=embedding-skill http_status=429 detail="Too many requests"
```

---

## Root cause analysis

### Primary causes

1. **Data source** credentials expired (SAS, SQL login, managed identity not granted on storage).
2. **Skillset** misconfiguration: wrong **URL**, **batch size**, or **timeout** for custom skills.
3. **Embedding skill** or external enricher returns **429** / **5xx** under load.
4. **Index field** mapping mismatch after schema change (skill output not mapped to index field).
5. **Blob** path / container change; indexer **query** returns zero objects.
6. **PII / content filter** or **payload size** on skill responses causing failures (see 413 runbook).

---

## Troubleshooting steps

1. **Azure portal** → Search service → **Indexers** → open failing indexer → **Execution history** and error messages.

2. **REST** `GET .../indexers/{name}/status` for detailed `lastResult` and per-item errors.

3. **Validate** data source connectivity with the same identity the indexer uses (managed identity preferred).

4. For **embedding / Web API** skills: test the endpoint with **curl** using the same auth path and payload shape.

5. **Kusto** (if diagnostic logs are exported to Log Analytics)

   ```kusto
   AzureDiagnostics
   | where TimeGenerated > ago(24h)
   | where ResourceProvider == "MICROSOFT.SEARCH"
   | where OperationName has "Indexer"
   | project TimeGenerated, OperationName, statusCode_s, message_s
   | order by TimeGenerated desc
   ```

6. After fixing root cause, run a **full** or **incremental** indexer run and verify **document count** and **sample vectors**.

---

## Resolution actions

### Short-term

- Fix credentials / RBAC; increase skill **timeout**; reduce **batch size**; pause conflicting bulk jobs causing **429** on embedding.

### Long-term

- **Separate** indexer capacity from peak query traffic (schedule windows); **alert** on indexer failure and **zero-doc** ingest; **version** skillsets and index schemas in IaC.

---

## Related files

- `vector_search_index_out_of_sync_or_stale_chunks_incident.md`
- `vector_search_413_or_payload_size_limit_incident.md`
- `vector_search_dimension_mismatch_embedding_vs_index_incident.md`
- `vector_search_429_or_throttling_rate_limit_incident.md`

**Indexer / skillset** incidents for **Azure AI Search** (vector search pipelines).
