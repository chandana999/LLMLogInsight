# Vector Search — HTTP 404 Index or Collection Not Found Incident

---

## Overview

**HTTP 404** (Azure AI Search) or **not found** errors from Qdrant clients mean the **index**, **collection**, or **alias** name in the request URL does not exist in the target service, was **deleted**, or the request hit the **wrong** search service / region. RAG pipelines often encode index name in **config**; a typo across environments is a frequent root cause.

---

## Symptoms

- **404** immediately after **Helm** values change or **blue/green** config swap.
- **One** environment broken while others work (wrong `SEARCH_INDEX_NAME`).

---

## Troubleshooting steps

1. **Portal** — list indexes / aliases in the correct **subscription** and **resource**.

2. **Azure CLI**

   ```bash
   az search index list --service-name <svc> --resource-group <rg> -o table
   ```

3. **kubectl** — dump ConfigMap / Secret references for index name.

4. **Kusto**

   ```kusto
   AzureDiagnostics
   | where TimeGenerated > ago(24h)
   | where statusCode_s == "404"
   | summarize count() by operationName_s
   ```

---

## Resolution actions

### Short-term

- Fix name; redeploy; restore deleted index from backup if mistaken delete.

### Long-term

- **Deploy-time** existence check in pipeline.

---

## Related files

- `vector_search_azure_ai_search_indexer_or_skillset_failure_incident.md`

**HTTP 404** for **vector search** naming and routing.
