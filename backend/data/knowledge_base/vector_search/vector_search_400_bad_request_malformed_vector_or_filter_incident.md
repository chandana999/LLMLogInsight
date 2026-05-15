# Vector Search — HTTP 400 Bad Request (Malformed Vector, OData, or JSON) Incident

---

## Overview

**HTTP 400** from vector search APIs typically means **malformed request body**: invalid **vector** length, wrong JSON shape for **vectorQueries**, invalid **OData** `$filter`, unsupported **hybrid** parameter combination, or **api-version** mismatch with the payload schema.

---

## Symptoms

- **400** after **embedding** pipeline upgrade without index rebuild.
- **400** only for certain **filters** (tenant id typo in OData).

---

## Log samples

```
[azure-search] http_status=400 detail="Invalid vector field 'contentVector': expected 1536 dimensions, got 3072"
```

---

## Root cause analysis

### Primary causes

1. **Dimension mismatch** (see dedicated doc).
2. **Invalid OData** syntax or unsupported field in filter.
3. **Wrong api-version** for vector query shape.
4. **Empty** vector array.

---

## Troubleshooting steps

1. Log **length** of embedding vector (integer only) in AKS before search call.

2. **curl** minimal valid search body against index.

3. **Portal** — Search explorer with same filter string.

4. **Kusto**

   ```kusto
   AzureDiagnostics
   | where TimeGenerated > ago(6h)
   | where statusCode_s == "400"
   | summarize count() by operationName_s
   ```

---

## Resolution actions

### Short-term

- Fix payload; fix filter; align api-version.

### Long-term

- **JSON schema** validation in AKS for outbound search requests.

---

## Related files

- `vector_search_dimension_mismatch_embedding_vs_index_incident.md`

**HTTP 400** for **vector search** requests.
