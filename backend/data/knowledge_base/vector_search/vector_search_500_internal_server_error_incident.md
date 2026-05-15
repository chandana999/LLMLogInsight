# Vector Search — HTTP 500 Internal Server Error Incident

---

## Overview

**HTTP 500** from managed vector search (Azure AI Search) indicates **unexpected service-side failure**. Self-hosted engines may return 500 on **internal errors**, **corrupt segments**, or **bug** paths. Always capture **request-id** / **activity id** if returned for support correlation.

---

## Symptoms

- Regional spike across **multiple** indexes.
- **Single** query reproducibly triggers 500 (escalate to support/vendor).

---

## Troubleshooting steps

1. **Azure Service Health** for Search.

2. **Kusto**

   ```kusto
   AzureDiagnostics
   | where TimeGenerated > ago(6h)
   | where ResourceProvider == "MICROSOFT.SEARCH"
   | where statusCode_s == "500"
   | summarize count() by bin(TimeGenerated, 5m)
   ```

3. **Retry** with exponential backoff for transient cases.

---

## Resolution actions

### Short-term

- Failover to **secondary** region index if you maintain HA copies.

### Long-term

- **Support** tickets with minimal repro; upgrade service if known defect fixed in newer API version.

---

## Related files

- `vector_search_503_service_unavailable_incident.md`

**HTTP 500** for **vector search**.
