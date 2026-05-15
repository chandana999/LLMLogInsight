# Azure OpenAI Service — Successful Inference Baseline (HTTP 200)

---

## Overview

Baseline for **successful** chat/completions-style calls to **Azure OpenAI**: **HTTP 200**, expected **`usage`** token fields when returned, typical **`finish_reason`** values (`stop`, `length`, etc.), and stable latency for a given **deployment** and **`api-version`**. Use alongside `azure_openai_healthy_service_baseline.md` for per-request RCA when users report slowness without HTTP errors.

### Azure OpenAI specifics

- Host pattern: `https://<resource-name>.openai.azure.com/openai/deployments/<deployment-id>/chat/completions?api-version=...`
- **Deployment id** is the name you assigned in portal, not necessarily the public OpenAI.com model name string (though they are often aligned).

---

## Expected successful behavior

- HTTP **200** with `choices` populated; `finish_reason` commonly **`stop`** or **`length`** when `max_tokens` caps output by design.
- **`usage`**: `prompt_tokens`, `completion_tokens`, `total_tokens` when API configuration returns them.
- **Latency** within SLO for each prompt-size bucket you maintain internally.

---

## Representative log lines

```
2026-05-20T08:15:00.000Z [AzureOpenAI][ChatCompletions_Create] deployment=gpt-4o-mini result=200 latency_ms=588 tokens_prompt=420 tokens_completion=210 tokens_total=630 finish_reason=stop request_id=aoai-req-aa11
```

---

## Comparison during incidents

| Observation | Likely next step |
|-------------|------------------|
| 200 + high latency | Capacity, large prompts, regional pressure — see 429/503 playbooks |
| 200 + empty assistant text | Content filter or client handling — see content filter doc |
| 200 + truncation | `max_tokens` vs streaming — see streaming doc |
| Non-200 | Classify status — open specific incident KB |

---

## Troubleshooting (performance-only)

**Metrics**

```bash
az monitor metrics list \
  --resource "<resource-id>" \
  --metric "SuccessfulCalls" "TotalCalls" \
  --start-time <t0> --end-time <t1> --interval PT1M
```

**App Insights / custom logs**

```kusto
AppTraces
| where TimeGenerated > ago(24h)
| where Message == "aoai_chat_complete"
| extend ms = todouble(customDimensions.latency_ms)
| summarize p50=percentile(ms,50), p95=percentile(ms,95) by bin(TimeGenerated, 1h)
```

---

## Prevention

- Synthetic prompts in **small / medium / large** token classes per deployment.
- Regression tests when **prompt templates** or **RAG chunk count** change.

---

## Related files

- `azure_openai_content_filter_blocked_incident.md`
- `azure_openai_streaming_incomplete_or_reset_incident.md`
- `azure_openai_healthy_service_baseline.md`

Successful **inference baseline** for **Azure OpenAI**.
