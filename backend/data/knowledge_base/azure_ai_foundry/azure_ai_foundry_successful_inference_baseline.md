# Azure AI Foundry — Successful Inference Baseline (HTTP 200)

---

## Overview

This baseline describes **successful chat/completions-style inference** against Azure AI Foundry: **HTTP 200**, expected **token accounting**, typical **`finish_reason`** values, and **latency** behavior. It complements `azure_ai_foundry_healthy_service_baseline.md` by focusing on the **per-request** happy path used for RCA when users report “slowness” but HTTP errors are absent.

### Purpose

- Distinguish **slow but successful** traffic from **errors** and **semantic** failures (e.g. content filter with HTTP 200).
- Anchor **token** and **latency** expectations for SLO discussions.

---

## Expected successful behavior

**HTTP and body**

- HTTP **200** with `choices[0].finish_reason` commonly **`stop`** (completed naturally) or **`length`** (stopped at `max_tokens` by design).
- **`usage`** object populated with `prompt_tokens`, `completion_tokens`, `total_tokens` when returned by API configuration.

**Latency**

- **Time to first token** (streaming) or **total time** (non-streaming) within your established SLO bands for given prompt size buckets.

**Logging**

- **request_id** present for correlation to Foundry diagnostics and support cases.

---

## Representative log samples

```
2026-05-15T09:15:00.000Z [AzureAIFoundry][inference] deployment=gpt-4o-mini-prod http_status=200 latency_ms=610 tokens_prompt=480 tokens_completion=220 tokens_total=700 finish_reason=stop request_id=fr-ok-1001 trace_id=corr-ui-2200
```

```
2026-05-15T09:15:01.000Z [foundry][chat.completions] model=gpt-4o-mini region=eastus2 outcome=success
```

---

## Comparison matrix during incidents

| Observation | Likely interpretation | Next doc |
|-------------|----------------------|----------|
| 200 + high latency | Capacity, large prompts, cold pool | 429 / 503 playbooks |
| 200 + empty content | Content filter or client bug | content_filter incident |
| 200 + truncation | max_tokens vs streaming | streaming incident |
| Non-200 | Classify code | specific HTTP incident doc |

---

## Troubleshooting steps (performance-only)

1. **Bucket** requests by approximate **prompt tokens** (estimate if needed) and plot latency p95 per bucket.

2. **Check** RAG size growth in same window (application metric).

3. **Metrics**

   ```bash
   az monitor metrics list \
     --resource "<resource-id>" \
     --metric "SuccessfulCalls" "TotalCalls" \
     --start-time <t0> --end-time <t1> --interval PT1M
   ```

4. **Log Analytics** — latency field if you log structured JSON from AKS wrapper:

   ```kusto
   AppTraces
   | where TimeGenerated > ago(24h)
   | where Message == "foundry_call_complete"
   | extend d = todouble(customDimensions.latency_ms)
   | summarize p50=percentile(d,50), p95=percentile(d,95) by bin(TimeGenerated, 1h)
   ```

---

## Prevention strategies

1. **Synthetic** prompts in small/medium/large size classes.
2. **Regression** tests on prompt templates after content team changes.
3. **Dashboards** split latency by **deployment** and **API version**.

---

## Operational checklist

### After model version change

- [ ] Re-run synthetic suite; compare token distributions.
- [ ] Update documented p95 expectations in this runbook appendix (internal wiki).

---

## Related knowledge base files

- `azure_ai_foundry_content_filter_blocked_incident.md`
- `azure_ai_foundry_streaming_incomplete_or_reset_incident.md`
- `azure_ai_foundry_healthy_service_baseline.md`

Detailed **successful inference baseline** for **Azure AI Foundry**.
