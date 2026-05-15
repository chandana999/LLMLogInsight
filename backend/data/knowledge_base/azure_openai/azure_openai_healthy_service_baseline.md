# Azure OpenAI Service — Healthy Service Baseline

---

## Overview

This document describes a **healthy baseline** for workloads calling **Azure OpenAI** directly (REST/SDK against `https://<resource>.openai.azure.com/...`): stable **HTTP 2xx** on inference, **negligible 5xx**, **low sustained 429**, deployments in a **ready** state in the Azure portal, and coherent telemetry when traffic flows **APIM → AKS → Azure OpenAI**. Use it during incidents to determine **what changed** versus normal operation.

### Scope

- **Resource type**: Azure OpenAI as a Cognitive Services multi-service account (naming in portal/API may vary slightly by subscription features).
- **Typical paths**: `openai/deployments/{deployment-id}/chat/completions`, `.../embeddings`, and related APIs for your configured `api-version`.

### Purpose

- Anchor **SLOs** and alert thresholds.
- Onboard engineers on **which metrics and logs** to trust first.
- Support **RCA** when correlating AKS client errors with Azure-side diagnostics.

---

## Healthy service indicators

**Account and deployments**

- Production **model deployments** appear **Succeeded** (or equivalent) and accept traffic.
- **Keys** or **Entra-only** access model matches your security design; no surprise key disablement.

**Traffic quality**

- **5xx** rate from the OpenAI resource path is near zero over rolling windows you define (for example &lt; 0.1% over 15 minutes).
- **429** is rare outside known **batch** or **campaign** windows; no **retry amplification** visible in AKS logs.

**Latency and tokens**

- **p50/p95/p99** latency for reference prompts remains within your historical envelope.
- **Token usage** distribution stable; sudden jumps often indicate **RAG** or **prompt** regressions upstream of Azure OpenAI.

**Auth**

- **401/403** rates flat at expected low background (misconfigured test clients), not vertical cliffs.

---

## Representative healthy log lines

Synthetic shapes you may emit from AKS or see in diagnostics (field names vary by diagnostic setting):

```
2026-05-20T08:00:00.000Z [AzureOpenAI][resource:aoai-prod-eastus2] category=RequestResponse deployment=gpt-4o-mini result=200 latency_ms=505 tokens_total=640 operation=ChatCompletions_Create
2026-05-20T08:00:01.000Z [aoai][quota] deployment=gpt-4o-mini rpm_utilization=0.14 tpm_utilization=0.31 status=ok
```

---

## Metrics baseline (tune numerically to your org)

| Signal | Healthy pattern |
|--------|-----------------|
| Successful vs total calls | Ratio near 1.0 sustained |
| Server errors | ~0 sustained |
| Throttling (429) | Near zero outside known jobs |
| Latency p95 | Within historical band |
| TPM/RPM | Meaningful headroom below configured limits |

---

## Azure Monitor — discovery pattern

Metric names differ by resource provider version. Always discover:

```bash
az cognitiveservices account show -n <account> -g <rg> --query id -o tsv

az monitor metrics list-definitions \
  --resource "<resource-id>" \
  --query "[].{name:name.value, unit:unit}" -o table
```

Example snapshot (metric names illustrative only):

```bash
az monitor metrics list \
  --resource "<resource-id>" \
  --metric "SuccessfulCalls" "TotalCalls" \
  --start-time 2026-05-20T07:00:00Z \
  --end-time 2026-05-20T09:00:00Z \
  --interval PT5M
```

---

## Correlation fields to standardize in AKS

- `aoai_request_id` — from `x-request-id` or JSON `error` payloads when present.
- `deployment_id` — must match portal deployment name exactly.
- `api_version` — query string used for the call.
- `trace_id` — from APIM or internal correlation.

---

## Log Analytics — example slice

```kusto
AzureDiagnostics
| where TimeGenerated > ago(6h)
| where ResourceProvider == "MICROSOFT.COGNITIVESERVICES"
| where Resource == "aoai-prod-eastus2"
| where statusCode_s == "200" or ResultCode == 200
| summarize count() by bin(TimeGenerated, 5m), operationName_s
| render timechart
```

Adapt `Resource` / column names to your diagnostic export schema.

---

## Prevention strategies

1. **Synthetic canary** through the same **APIM + auth** path as production.
2. **Weekly** review of utilization vs limits; file **quota** changes before launches.
3. **Documentation** of allowed `api-version` values per environment.

---

## Operational checklist (non-incident)

### Weekly

- [ ] Review deployment states and capacity.
- [ ] Review 429 and 5xx trends.
- [ ] Confirm canary success rate.

### After infrastructure change

- [ ] Re-run smoke tests for chat and embeddings routes.
- [ ] Compare p95 latency 24h before vs after.

---

## Related knowledge base files

- `azure_openai_successful_inference_baseline.md`
- `azure_openai_quota_metrics_healthy_baseline.md`
- `azure_openai_429_rate_limit_quota_incident.md`

Detailed **healthy service baseline** for **Azure OpenAI**.
