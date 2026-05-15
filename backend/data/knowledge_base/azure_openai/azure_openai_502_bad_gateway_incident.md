# Azure OpenAI Service — HTTP 502 Bad Gateway Incident

---

## Overview

**HTTP 502 Bad Gateway** when calling **Azure OpenAI** suggests the edge/gateway received an **invalid** or **empty** response from an **upstream inference host**, or could not complete routing. Differentiate from **500** (declared internal error) and **503** (temporarily unavailable) using diagnostics and **request-id**.

---

## Symptoms

- **502** without prior **429** spike; may track **regional** health issues.
- After **new deployment** rollout or **network** architecture change.

---

## Log samples

```
2026-05-20T15:40:00.000Z [AzureOpenAI][RequestResponse] result=502 error_message="Bad gateway" request_id=aoai-502-01
```

---

## Root cause analysis

### Primary causes

1. **Platform** routing or upstream fault.
2. **Deployment** not fully registered to serving path.
3. **Enterprise** TLS inspection issues (validate in controlled tests).

---

## Troubleshooting steps

1. **Azure Service Health** for region.

2. **Metrics** — 502 rate vs total calls.

   ```bash
   az monitor metrics list \
     --resource "<resource-id>" \
     --metric "TotalCalls" \
     --start-time <t0> --end-time <t1> --interval PT1M
   ```

3. **Retry** with backoff from isolated client; escalate with **request_id** if persistent.

4. **Log Analytics**

   ```kusto
   AzureDiagnostics
   | where TimeGenerated > ago(3h)
   | where statusCode_s == "502" or ResultCode == 502
   | summarize count() by bin(TimeGenerated, 1m)
   ```

---

## Resolution actions

### Short-term

- Failover region/deployment if available; rollback traffic to stable deployment name.

### Long-term

- Health-gated rollouts; multi-region design.

---

## Related files

- `azure_openai_500_internal_server_error_incident.md`
- `azure_openai_deployment_provisioning_failed_incident.md`

**HTTP 502** for **Azure OpenAI**.
