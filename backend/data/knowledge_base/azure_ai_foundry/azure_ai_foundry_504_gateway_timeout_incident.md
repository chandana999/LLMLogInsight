# Azure AI Foundry — HTTP 504 Gateway Timeout Incident

---

## Overview

**HTTP 504 Gateway Timeout** means a **gateway** (Foundry edge, APIM, or ingress) gave up waiting for a **complete response** from the upstream inference path. It is closely related to **408** (client stopped waiting) and **streaming idle** issues, but 504 emphasizes **server-side wait limit** exceeded while the backend may still have been computing.

---

## Symptoms

- **504** on **long** non-streaming requests; **streaming** reduces incidence.
- **APIM** logs show **backend** duration exceeding **forward-request** timeout.
- **Latency** metrics climb before 504 spike.

---

## Log samples

```
2026-05-15T18:30:00.000Z [AzureAIFoundry][gateway] http_status=504 error_message="Upstream inference timed out" gateway_timeout_ms=120000 upstream_latency_ms=125000 request_id=fr-504-01
```

```
2026-05-15T18:30:00.100Z [apim][forward-request] response_code=504 backend_response_code=504
```

---

## Root cause analysis

### Primary causes

1. **APIM** timeout shorter than model worst-case latency.
2. **Non-streaming** calls for very large `max_tokens`.
3. **Stuck** upstream (treat like platform incident if persistent; collect request_id).

---

## Troubleshooting steps

1. **Measure** p99 latency by **prompt token** buckets from metrics or app logs.

2. **APIM** — increase timeout where approved; enable **streaming** for chat UI.

3. **Reduce** `max_tokens` or split task into pipeline steps.

4. **Log Analytics**

   ```kusto
   ApiManagementGatewayLogs
   | where TimeGenerated > ago(6h)
   | where ResponseCode == 504
   | extend be = todouble(BackendTime)
   | summarize percentile(be, 95) by ApiId, OperationId
   ```

---

## Resolution actions

### Short-term

- Align **timeout ladder**; switch critical long answers to **streaming**.

### Long-term

- **Async** job pattern for very long generations; notify user on completion.

---

## Prevention

- **Load** tests with worst-case prompts; document max allowed duration per product surface.

---

## Related files

- `azure_ai_foundry_408_request_timeout_incident.md`
- `azure_ai_foundry_streaming_incomplete_or_reset_incident.md`

Detailed guidance for **HTTP 504** with **Azure AI Foundry** and **APIM**.
