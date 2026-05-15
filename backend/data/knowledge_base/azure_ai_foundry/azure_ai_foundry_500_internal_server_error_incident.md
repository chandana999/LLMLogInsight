# Azure AI Foundry — HTTP 500 Internal Server Error Incident

---

## Overview

**HTTP 500 Internal Server Error** from Azure AI Foundry indicates an **unexpected failure inside the service** or its dependencies while processing a request that was accepted at the protocol layer. Unlike **400** (client payload) or **429** (throttle), 500 suggests **platform or transient fault**, a **rare defect** triggered by specific input, or a **dependency outage** in the region. Operations teams should collect **request_id**, **timestamp UTC**, and **region** for Microsoft support while applying **safe retry** and **fallback** patterns.

### What does 500 mean for operators?

- The client request may have been **syntactically valid** and **authorized**, but the server failed to complete normal processing.
- **Intermittent** 500 with low rate often warrants **retry with exponential backoff**.
- **Sustained** regional spikes across many customers often correlate with **Azure service health** advisories.

### Relationship to AKS and APIM

- **AKS** may log 500 as **upstream** error from Foundry; ensure you distinguish **your app’s own 500** vs **Foundry 500** using **URL host** and **response body** parsing.
- **APIM** may map upstream 500 to client; check **backend response** code in **Gateway logs**.

---

## Symptoms and indicators

- Error rate for **5xx** on Foundry metric blade rises while **429** is flat.
- **Same request_id** not repeatable (transient) vs **repeatable** on specific payload (possible bug path).
- **Correlated** spike across **multiple deployments** in same region (platform incident pattern).
- **Latency** increases before failures if dependency is degrading.

---

## Log samples

### Foundry inference (representative)

```
2026-05-15T13:00:00.000Z [AzureAIFoundry][inference] http_status=500 error_type=internal_error request_id=fr-req-500aa deployment=gpt-4o-mini-prod region=eastus2 correlation_id=plat-corr-9911
2026-05-15T13:00:00.050Z [AzureAIFoundry][inference] http_status=500 error_message="An unexpected error occurred. Please retry after some time." request_id=fr-req-500ab
```

### AKS client

```
2026-05-15T13:00:00.200Z [ns=prod][pod=chat-api][ERROR] Upstream Foundry returned 500 request_id=fr-req-500aa attempt=1/5 backoff_ms=250
```

### Example JSON error body (illustrative)

```json
{
  "error": {
    "code": "InternalServerError",
    "message": "An error occurred while processing your request. Please retry later.",
    "innererror": null
  }
}
```

---

## Root cause analysis

### Primary causes

1. **Transient platform fault** in region or cell (most common for short bursts).
2. **Dependency failure** (storage, identity, internal routing) affecting inference path.
3. **Rare input-triggered defect** (specific token pattern, tool schema, or multimodal payload).
4. **Overload** presenting as 500 instead of 429 in some edge cases (check metrics to distinguish).
5. **Client misclassification**: app wraps timeout or parse error as 500 (verify raw upstream status).

### Common scenarios

1. **Regional incident** during Azure maintenance or fault.
2. **Large batch** of first-of-a-kind requests after new model version rollout.
3. **Bug** in gateway version; fixed by platform rollback (external to your repo).

---

## Troubleshooting steps

### Immediate actions

1. **Capture identifiers**

   - `request_id`, **UTC time**, **region**, **deployment name**, **api-version**, approximate **payload size** (not content if sensitive).

2. **Check Azure Service Health**

   - Portal: **Service health** and **Resource health** for the Foundry / Cognitive Services resource.
   - Subscribe to **RSS** or **Action groups** for proactive notices.

3. **Metrics**

   - Plot **Server Errors** or equivalent 5xx series, **Total calls**, **Latency** for the deployment.
   - If available, split by **status code** or **operation name**.

4. **Azure CLI (metrics snapshot)**

   ```bash
   az monitor metrics list \
     --resource "<resource-id>" \
     --metric "ServerErrors" "SuccessfulCalls" "TotalCalls" \
     --start-time 2026-05-15T12:50:00Z \
     --end-time 2026-05-15T13:10:00Z \
     --interval PT1M
   ```

   Metric names vary by resource provider; use `az monitor metrics list-definitions` to discover valid names.

5. **Log Analytics**

   ```kusto
   let t0 = datetime(2026-05-15 12:50);
   let t1 = datetime(2026-05-15 13:10);
   AzureDiagnostics
   | where TimeGenerated between (t0 .. t1)
   | where statusCode_s == "500" or ResultCode == 500
   | summarize count() by bin(TimeGenerated, 1m), operationName_s
   | order by TimeGenerated asc
   ```

6. **Repro in isolation**

   - Minimal **non-production** request with same **api-version** and **deployment**.
   - If only production reproduces, check **feature flags**, **private** vs **public** endpoint, or **data** sensitivity rules.

7. **Support ticket**

   - Open with **request_id**, subscription id, resource id, and **HAR** or sanitized trace if available.

### Code and client review

- [ ] Verify **retry** only on **idempotent** operations or safe read paths.
- [ ] Ensure **timeouts** are not converting socket errors into generic 500 in your service layer.
- [ ] Log **raw status** and **response headers** from Foundry client library.

---

## Resolution actions

### Short-term fixes

1. **Retry** with exponential backoff and a **maximum** attempt count; honor **Retry-After** if present even on 500 when documented for the API.
2. **Failover** to **secondary region** or **backup deployment** if architecture supports it.
3. **Reduce** traffic via **feature flag** or **read-only** degradation mode.
4. **Rollback** recent **client** or **prompt** changes if reproducible.

### Long-term solutions

1. **Multi-region** active-passive or parallel inference with health checks.
2. **Circuit breaker** in AKS to stop hammering a sick upstream.
3. **Synthetic monitoring** per region and deployment.
4. **Post-incident** review with Azure support findings incorporated into runbooks.

---

## Prevention strategies

1. **SLO** on 5xx rate with paging thresholds separate from latency SLOs.
2. **Chaos** or fault injection tests for upstream failure handling in staging.
3. **Version pinning** for `api-version` with tested upgrade path quarterly.

---

## Incident response checklist

### 0 to 15 minutes

- [ ] Confirm **500 from Foundry** vs app-generated 500.
- [ ] Collect **request_id** samples (at least 3).
- [ ] Check **service health** for region.

### 15 to 60 minutes

- [ ] Decide on **retry-only** vs **failover** vs **degrade**.
- [ ] Engage Azure support if sustained and unexplained.
- [ ] Status comms to stakeholders.

### 1 to 24 hours

- [ ] RCA with timeline, metrics, and support incident number.
- [ ] Update **client** retry and **dashboard** thresholds if needed.

---

## Advanced troubleshooting

### Stacked 500 vs timeout

```kusto
// If you log both status and duration_ms from your HTTP client wrapper
AppTraces
| where TimeGenerated > ago(6h)
| where Message contains "foundry" and Message contains "500"
| extend dur = todouble(customDimensions.duration_ms)
| summarize avg(dur), percentile(dur, 95) by bin(TimeGenerated, 5m)
| render timechart
```

---

## Related knowledge base files

- `azure_ai_foundry_502_bad_gateway_incident.md`
- `azure_ai_foundry_503_service_unavailable_incident.md`
- `azure_ai_foundry_429_rate_limit_quota_incident.md`

This document supports detailed incident response for **HTTP 500** on **Azure AI Foundry**.
