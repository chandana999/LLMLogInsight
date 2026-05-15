# Azure AI Foundry — HTTP 429 Rate Limit and Quota Incident

---

## Overview

An **HTTP 429 Too Many Requests** response from Azure AI Foundry indicates that a **rate limit or quota** boundary was exceeded for the target **deployment**, **project**, or **subscription** capacity. Unlike a generic client error, 429 is a **control-plane signal**: the service is asking callers to **slow down** or **redistribute** load. In architectures where **APIM fronts AKS** and AKS calls Foundry, 429 storms often appear when **retries lack exponential backoff**, when **many replicas** each open high **concurrency** to the same deployment, or when **batch and online** traffic share one deployment.

### What does HTTP 429 mean on Foundry?

429 on inference or gateway paths typically means one or more of:

- **Tokens per minute (TPM)** or **requests per minute (RPM)** for the deployment or SKU has been exceeded.
- **Concurrent request** or **queue** limits are saturated (exact behavior depends on product configuration and region).
- **Burst** traffic exceeds short-window limits even if average TPM looks acceptable.
- **Retry amplification**: clients or APIM retry policies re-send immediately, converting a short spike into sustained throttling.

### Foundry and client behavior

When 429 is returned:

- Response may include **Retry-After** (seconds or HTTP date) or an equivalent JSON field; callers should honor it.
- **Idempotent** read-like operations may be retried with backoff; **non-idempotent** writes to side channels should be designed carefully.
- **Metrics** in Azure Monitor often show TPM/RPM pegged or **429 rate** rising before user-visible latency spikes.

---

## Symptoms and indicators

**Observability**

- Sudden increase in **429** percentage on Foundry or APIM backend metrics.
- **AKS** logs show `429`, `RateLimitError`, or `Too Many Requests` with repeating `trace_id` or `request_id` in tight windows.
- **p95 latency** may rise just before 429 spikes as queues build.
- **Campaign, batch job, or feature launch** timestamps align with the start of the incident.

**User impact**

- Partial failures in UI, timeouts, or degraded quality when clients fall back to smaller models.
- **Retry storms** can flatten recovery: error rate stays high after the original burst ends.

---

## Log samples

### Inference path (representative)

```
2026-05-15T11:40:00.000Z [AzureAIFoundry][inference] deployment=gpt-4o-mini-prod project=proj-llm-eastus http_status=429 error_code=rate_limit_exceeded message="Rate limit is exceeded. Try again in 3 seconds." retry_after_ms=3000 request_id=fr-req-9a8b7c tpm_current=119850 tpm_limit=120000 rpm_current=598 rpm_limit=600
2026-05-15T11:40:00.050Z [AzureAIFoundry][inference] deployment=gpt-4o-mini-prod http_status=429 error_code=rate_limit_exceeded request_id=fr-req-9a8b7d trace_id=corr-llm-4411
2026-05-15T11:40:00.120Z [foundry][quota] outcome=throttled deployment=gpt-4o-mini-prod pending_requests_estimate=48
```

### AKS client (downstream of Foundry)

```
2026-05-15T11:40:00.200Z [ns=prod][pod=chat-api-7c8d9][ERROR] OpenAI-compatible client: 429 from base_url=https://<project>.services.ai.azure.com/models deployment=gpt-4o-mini-prod retry_attempt=1 backoff_ms=0
2026-05-15T11:40:00.250Z [ns=prod][pod=chat-api-7c8d9][WARN] retry_without_jitter trace_id=corr-llm-4411
```

### Example JSON error body (shape varies by API version)

```json
{
  "error": {
    "code": "429",
    "message": "Requests to the ChatCompletions_Create operation have exceeded call rate limit for your deployment.",
    "innererror": {
      "code": "RateLimitExceeded",
      "content_filter": null
    }
  }
}
```

---

## Root cause analysis

### Primary causes

1. **Insufficient quota or deployment capacity** for actual traffic mix (large prompts, high completion tokens, many parallel streams).
2. **Retry amplification**: default HTTP client or APIM **retry** fires too fast; each 429 generates multiple new requests.
3. **Fan-out from many AKS pods** with per-pod **high max concurrency** and no global limiter.
4. **Shared deployment** used for **embeddings and chat**, or batch and interactive traffic without isolation.
5. **Sudden traffic shift** (blue/green, cache miss, new feature) without gradual ramp.

### Common scenarios

1. **Marketing launch** or **viral event** doubles RPS within minutes.
2. **Nightly batch** embeddings job overlaps peak interactive hours on the same deployment name.
3. **Bug** in client sets `max_connections` per pod too high after autoscale adds replicas.
4. **APIM** policy retries **429** from backend toward Foundry (should be disabled or heavily throttled for 429).

---

## Troubleshooting steps

### Immediate actions (first 15 minutes)

1. **Confirm scope**

   - Identify **deployment name**, **project / resource id**, **region**, and **time window UTC**.
   - Capture a sample **request_id** from Foundry response headers or JSON for support correlation.

2. **Plot metrics (Azure portal)**

   - Open the Foundry / Cognitive Services resource, then **Metrics**.
   - Add series for **token usage**, **request count**, **HTTP 429** (if available), and **latency** for the failing deployment.
   - Overlay **AKS pod count** and **APIM request count** if you have dashboards.

3. **Azure CLI (illustrative patterns)**

   Adjust resource names and metric names to match your environment and available namespaces.

   ```bash
   az account show --query "{subscriptionId:id}" -o tsv

   az monitor metrics list \
     --resource "<Foundry-or-Cognitive-Services-resource-id>" \
     --metric "SuccessfulCalls" "TotalCalls" \
     --start-time 2026-05-15T11:35:00Z \
     --end-time 2026-05-15T11:45:00Z \
     --interval PT1M
   ```

4. **Log Analytics (Kusto-style queries)**

   Replace table names and columns with those used by your diagnostic settings (e.g. `AzureDiagnostics`, `ApiManagementGatewayLogs`, `ContainerLog`).

   ```kusto
   // Example: count 429 by deployment in a time bin (shape depends on your columns)
   let t0 = datetime(2026-05-15 11:35);
   let t1 = datetime(2026-05-15 11:45);
   AzureDiagnostics
   | where TimeGenerated between (t0 .. t1)
   | where ResultCode == 429 or statusCode_s == "429"
   | summarize count() by bin(TimeGenerated, 1m), deploymentName_s
   | order by TimeGenerated asc
   ```

   ```kusto
   // Example: correlate AKS pod errors with same window
   ContainerLog
   | where TimeGenerated between (t0 .. t1)
   | where LogEntry contains "429" or LogEntry contains "RateLimit"
   | project TimeGenerated, PodName, LogEntry
   | order by TimeGenerated asc
   ```

5. **Check APIM**

   - **Trace** a failing subscription or product; verify **retry** policy on server errors and whether **429** is retried aggressively.
   - Confirm **rate-limit-by-key** or **quota** policies are not stacking with Foundry limits in an unexpected way.

6. **Check AKS**

   - `kubectl top pods` and HPA status for sudden replica growth.
   - Application **concurrency** settings and **HTTP connection pooling** toward Foundry.

### Code and configuration analysis

1. Search codebase for **max_retries**, **retry on 429**, **parallelism**, **SemaphoreSlim**, **async gather** patterns.
2. Verify **environment-specific** deployment names (staging vs production).
3. Confirm **streaming** is used where it reduces time-to-first-byte pressure on gateways.

---

## Resolution actions

### Short-term fixes

1. **Enable exponential backoff with jitter** on all Foundry clients; cap max retries.
2. **Reduce concurrency** per pod (global limiter in app or sidecar if needed).
3. **Pause or throttle** batch jobs; shift traffic to a **second deployment** if one exists and is licensed.
4. **Request quota increase** or **additional deployment** capacity through your Azure governance process.
5. **Tune APIM**: disable blind retry on 429; return 429 to caller with **Retry-After** passthrough when appropriate.

### Long-term solutions

1. **Separate deployments** for embeddings vs chat, or batch vs interactive.
2. **Autoscale AKS** with **client-side** admission control so total outbound Foundry RPS has an upper bound.
3. **SLO-based alerting** on TPM/RPM utilization and 429 rate with paging thresholds.
4. **Capacity tests** before major launches; game-day drills for 429 behavior.
5. **Caching** for embeddings of stable corpora to cut TPM.

---

## Prevention strategies

1. Dashboards: **429 rate**, **TPM/RPM headroom**, **p95 latency**, **queue depth** (if exposed), **APIM 429** vs **Foundry 429**.
2. **Alert at 70 to 80 percent** sustained utilization with different severity than absolute breach.
3. **Client libraries** configured with sane defaults; code review for unbounded parallelism.
4. **Runbooks** linked from this document for on-call (backoff parameters, who approves quota).

---

## Incident response checklist

### Immediate response (0 to 15 minutes)

- [ ] Acknowledge incident and assign incident commander.
- [ ] Confirm region, project, deployment, and UTC window.
- [ ] Pull sample **request_id** and **trace_id** from logs.
- [ ] Open metrics dashboard; verify 429 and TPM/RPM correlation.
- [ ] Identify batch jobs or launches in the same window.
- [ ] Communicate initial status to stakeholders.

### Short-term response (15 to 60 minutes)

- [ ] Enable or tighten **backoff** in clients; reduce **max in-flight** requests.
- [ ] Pause or reschedule **non-critical** workloads.
- [ ] Adjust **APIM** retry behavior if contributing.
- [ ] Open **quota / capacity** request if root cause is limit-bound.
- [ ] Document mitigations and remaining risk.

### Long-term response (1 to 24 hours)

- [ ] Full **RCA**: traffic mix, code paths, configuration drift.
- [ ] Implement **capacity** or **architecture** changes (split deployments, caching).
- [ ] Update **tests** and **launch checklists**.
- [ ] Tune **alerts** and on-call runbooks.

---

## Advanced troubleshooting

### Detect retry storms

```kusto
// Same trace_id or correlation id appearing many times per minute
ContainerLog
| where TimeGenerated > ago(30m)
| where LogEntry contains "trace_id=corr-"
| extend tid = extract("trace_id=([^\\s]+)", 1, LogEntry)
| summarize c=count() by tid, bin(TimeGenerated, 1m)
| where c > 30
| order by c desc
```

### Compare APIM vs Foundry 429

```kusto
// Requires both streams ingested to same workspace; adapt table names
union
  (ApiManagementGatewayLogs | where ResponseCode == 429 | extend source="apim"),
  (AzureDiagnostics | where ResultCode == 429 | extend source="foundry")
| where TimeGenerated > ago(1h)
| summarize count() by source, bin(TimeGenerated, 5m)
| render timechart
```

---

## Related knowledge base files

- `azure_ai_foundry_quota_metrics_healthy_baseline.md`
- `azure_ai_foundry_503_service_unavailable_incident.md` (differentiate overload vs hard throttle)
- `azure_ai_foundry_504_gateway_timeout_incident.md` (timeouts can follow sustained pressure)

This document is intended for detailed incident response for **HTTP 429** scenarios on **Azure AI Foundry** and its typical **APIM plus AKS** callers.
