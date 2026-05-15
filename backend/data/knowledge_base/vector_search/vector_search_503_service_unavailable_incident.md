# Vector Search — HTTP 503 Service Unavailable Incident

---

## Overview

**HTTP 503** indicates the search service is **temporarily unable** to serve requests: **platform maintenance**, **overload**, **replica** recovery after failure, or **index** temporarily unavailable during **rebuild**. Self-hosted Qdrant may return 503 when **cluster** is electing leader or **out of resources**.

---

## Symptoms

- **503** across all indexes on a service (platform).
- **503** during **blue/green** index swap or **long-running** merge operations (engine-specific).

---

## Troubleshooting steps

1. **Resource health** (Azure AI Search).

2. **Scale** replicas/partitions if overload (Azure).

3. **Kubernetes** for Qdrant: pod readiness, probes, resource limits.

4. **Kusto**

   ```kusto
   AzureDiagnostics
   | where TimeGenerated > ago(6h)
   | where statusCode_s == "503"
   | summarize count() by bin(TimeGenerated, 5m)
   ```

---

## Resolution actions

### Short-term

- Shed load; pause batch jobs; wait for maintenance window to end.

### Long-term

- HA topology; alerts on 503 rate.

---

## Related files

- `vector_search_429_or_throttling_rate_limit_incident.md`

**HTTP 503** for **vector search**.
