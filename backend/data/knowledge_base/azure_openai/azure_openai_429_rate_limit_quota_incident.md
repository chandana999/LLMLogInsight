# Azure OpenAI Service — HTTP 429 Rate Limit and Quota Incident

---

## Overview

**HTTP 429 Too Many Requests** from **Azure OpenAI** means the service is **throttling** requests because **tokens per minute (TPM)**, **requests per minute (RPM)**, or related **capacity** limits for the **deployment** or **subscription** have been exceeded, or concurrency safety limits were hit. In architectures with **APIM → AKS → Azure OpenAI**, 429 is frequently worsened by **aggressive retries** without **exponential backoff and jitter**, or by **fan-out** when many pods each open large concurrent connection pools to the same deployment.

### What 429 means for operators

- The request was generally **understood and authorized** but **not executed** under current capacity rules.
- Responses often include **Retry-After** guidance (header or JSON); honoring it is critical to avoid **retry storms**.

### Azure OpenAI vs other gateways

- Direct calls hit `https://<resource>.openai.azure.com/...`.
- **APIM** may add its own **rate-limit** policies; distinguish **APIM-generated 429** from **Azure OpenAI 429** using gateway logs and response bodies.

---

## Symptoms and indicators

- **Spike** in 429 percentage aligned with launches, batch jobs, or autoscale adding replicas without reducing per-pod concurrency.
- **AKS** logs repeating the same `trace_id` or `x-request-id` with sub-second retries.
- **Metrics**: TPM or RPM pegged near limits; latency rising just before 429 surge.

---

## Log samples

### Azure OpenAI diagnostics (representative)

```
2026-05-20T10:00:00.000Z [AzureOpenAI][RequestResponse] deployment=gpt-4o-mini operation=ChatCompletions_Create result=429 reason=RPM_LIMIT tokens_in_flight=0 rpm_current=600 rpm_limit=600 request_id=aoai-429-aa01
2026-05-20T10:00:00.050Z [AzureOpenAI][RequestResponse] deployment=gpt-4o-mini result=429 reason=TPM_LIMIT tpm_current=119900 tpm_limit=120000 request_id=aoai-429-aa02
```

### AKS client

```
2026-05-20T10:00:00.200Z [ns=prod][pod=chat-api][ERROR] Azure OpenAI 429: RateLimitError — retry_after=3 deployment=gpt-4o-mini trace_id=corr-9900
```

### Example JSON error body (illustrative)

```json
{
  "error": {
    "code": "429",
    "message": "Requests to the ChatCompletions_Create operation under Azure OpenAI API version have exceeded call rate limit of your current OpenAI S0 pricing tier.",
    "param": null,
    "type": "tokens"
  }
}
```

Exact wording varies by SKU, region, and `api-version`.

---

## Root cause analysis

### Primary causes

1. **Traffic exceeds** configured TPM/RPM for deployment or subscription tier.
2. **Retry amplification** from AKS, APIM, or SDK defaults.
3. **Embeddings + chat** sharing one deployment without isolation.
4. **Many replicas** each configured with high **max concurrent** calls.
5. **Batch** traffic overlapping interactive peak.

### Common scenarios

1. **Black Friday** style event without pre-approved quota.
2. **Bug** causing duplicate submissions per user action.
3. **APIM** retry policy retries 429 aggressively toward backend.

---

## Troubleshooting steps

### Immediate actions (0–15 minutes)

1. **Confirm scope**: resource name, region, **deployment id**, UTC window, sample **request_id**.

2. **Metrics** in portal for the Cognitive Services / OpenAI resource: successful calls, total calls, throttles, latency — names depend on provider.

3. **Azure CLI**

   ```bash
   az monitor metrics list \
     --resource "<resource-id>" \
     --metric "TotalCalls" "SuccessfulCalls" \
     --start-time 2026-05-20T09:50:00Z \
     --end-time 2026-05-20T10:10:00Z \
     --interval PT1M
   ```

4. **Log Analytics**

   ```kusto
   let t0 = datetime(2026-05-20 09:50);
   let t1 = datetime(2026-05-20 10:10);
   AzureDiagnostics
   | where TimeGenerated between (t0 .. t1)
   | where ResourceProvider == "MICROSOFT.COGNITIVESERVICES"
   | where statusCode_s == "429" or ResultCode == 429
   | summarize count() by bin(TimeGenerated, 1m), deploymentName_s
   | order by TimeGenerated asc
   ```

5. **APIM** — trace a failing call; verify whether 429 is returned **to** APIM from Azure OpenAI and whether APIM retries it.

6. **AKS** — inspect HPA replica count and application concurrency settings.

### Code review checklist

- [ ] Backoff + jitter on 429; max retry cap.
- [ ] Global or distributed limiter if many pods.
- [ ] Separate code paths for batch vs interactive.

---

## Resolution actions

### Short-term

- Reduce **concurrency**; pause batch; shift to alternate deployment if licensed.
- Fix **APIM** retry behavior for 429.
- File **quota** / capacity increase per your Azure governance.

### Long-term

- Split **embeddings** vs **chat** deployments.
- Autoscale **AKS** without unbounded multiplication of outbound OpenAI RPS unless paired with client limits.
- Game-day exercises for 429 behavior.

---

## Prevention strategies

1. Dashboards: **429 rate**, **TPM/RPM utilization**, **p95 latency**.
2. Alerts at **70–80%** sustained utilization.
3. Synthetic canaries through **production-identical** auth path.

---

## Incident response checklist

### 0 to 15 minutes

- [ ] Acknowledge; identify deployment and window.
- [ ] Pull 3+ **request_id** samples.
- [ ] Confirm APIM vs OpenAI origin of 429.

### 15 to 60 minutes

- [ ] Apply backoff / concurrency reduction; pause batch.
- [ ] Open quota request if needed; communicate ETA.

### 1 to 24 hours

- [ ] RCA; update architecture or automation.

---

## Advanced troubleshooting

### Detect retry storms in AKS logs

```kusto
ContainerLog
| where TimeGenerated > ago(30m)
| where LogEntry contains "429" and LogEntry contains "openai.azure.com"
| extend tid = extract("trace_id=([^\\s]+)", 1, LogEntry)
| summarize c=count() by tid, bin(TimeGenerated, 1m)
| where c > 25
| order by c desc
```

---

## Related files

- `azure_openai_quota_metrics_healthy_baseline.md`
- `azure_openai_503_service_unavailable_incident.md`
- `azure_openai_401_unauthorized_incident.md`

Detailed **HTTP 429** incident response for **Azure OpenAI**.
