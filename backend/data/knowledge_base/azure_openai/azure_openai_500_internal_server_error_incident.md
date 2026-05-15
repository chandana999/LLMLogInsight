# Azure OpenAI Service — HTTP 500 Internal Server Error Incident

---

## Overview

**HTTP 500 Internal Server Error** from **Azure OpenAI** indicates an **unexpected server-side failure** while processing a request that was accepted at the protocol layer. Causes range from **transient platform faults** to **rare input-triggered defects**. Collect **`request-id`** response header (or JSON equivalent) and **UTC timestamp** for Microsoft support. Apply **bounded exponential backoff** for retries where safe.

---

## Symptoms

- **Spike** in 5xx across multiple tenants/teams in same region (platform incident pattern).
- **Isolated** reproducible payload causing deterministic 500 (support-escalation pattern).

---

## Log samples

```
2026-05-20T12:00:00.000Z [AzureOpenAI][RequestResponse] operation=ChatCompletions_Create result=500 error_type=internal_error request_id=aoai-500-aa01 deployment=gpt-4o-mini
```

```json
{
  "error": {
    "code": "InternalServerError",
    "message": "The server had an error processing your request. Sorry about that! You can retry your request, or contact us through our help center at help.openai.com if the error persists."
  }
}
```

Message text varies; always capture **`request-id`**.

---

## Root cause analysis

### Primary causes

1. **Transient** regional fault.
2. **Dependency** degradation inside Azure data path.
3. **Rare** model or gateway bug for specific input shape.
4. **Misattribution**: your service wraps timeouts or parse errors as HTTP 500 — verify raw upstream.

---

## Troubleshooting steps

1. **Service Health** and **Resource health** in Azure portal.

2. **Metrics**: server errors vs total calls; latency.

   ```bash
   az monitor metrics list \
     --resource "<resource-id>" \
     --metric "ServerErrors" "TotalCalls" \
     --start-time 2026-05-20T11:50:00Z \
     --end-time 2026-05-20T12:20:00Z \
     --interval PT1M
   ```

3. **Retry** from isolated client with minimal payload; if persistent, open support with **request_id**.

4. **Log Analytics**

   ```kusto
   AzureDiagnostics
   | where TimeGenerated > ago(3h)
   | where ResourceProvider == "MICROSOFT.COGNITIVESERVICES"
   | where statusCode_s == "500" or ResultCode == 500
   | summarize count() by bin(TimeGenerated, 1m), operationName_s
   ```

---

## Resolution actions

### Short-term

- Backoff retries; failover region/deployment if architecture supports.
- Reduce traffic via feature flags during widespread platform issues.

### Long-term

- Multi-region patterns; circuit breakers; synthetic monitoring.

---

## Prevention

- SLO on 5xx separate from latency; paging thresholds.

---

## Incident response checklist

- [ ] Collect 3+ request_ids and exact api-version.
- [ ] Check Azure health advisories.
- [ ] Engage support if sustained unexplained 500.

---

## Related files

- `azure_openai_502_bad_gateway_incident.md`
- `azure_openai_503_service_unavailable_incident.md`
- `azure_openai_429_rate_limit_quota_incident.md`

Detailed **HTTP 500** guidance for **Azure OpenAI**.
