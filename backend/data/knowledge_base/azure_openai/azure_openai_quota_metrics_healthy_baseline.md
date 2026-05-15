# Azure OpenAI Service — Quota and Metrics Healthy Baseline

---

## Overview

Healthy **quota** posture for Azure OpenAI means **TPM/RPM** (and any **PTU** or capacity metric your SKU exposes) retain headroom under steady and bursty load, **429** remains rare outside approved windows, and latency stays within baseline. This document complements `azure_openai_429_rate_limit_quota_incident.md`.

### Why Azure OpenAI quota differs from “generic HTTP”

- Limits are enforced per **deployment**, **region**, **subscription offer**, and sometimes **model family**.
- **Embeddings** and **chat** on the same deployment compete for the same token budget unless split.

---

## Healthy utilization patterns

| Signal | Interpretation |
|--------|----------------|
| TPM utilization | Sustained well below limit; brief spikes may be OK if 429 stays negligible |
| RPM utilization | Watch many small calls burning RPM without huge TPM |
| 429 rate | Baseline near zero outside known batch jobs |
| Latency p95 | Stable; climb may precede throttling |

---

## Representative diagnostic lines

```
2026-05-20T08:45:00.000Z [AzureOpenAI][diagnostics] deployment=gpt-4o-mini tpm_current=38000 tpm_limit=120000 rpm_current=95 rpm_limit=600 status=within_limits
```

---

## Azure Monitor

Discover valid metric names for your account:

```bash
az monitor metrics list-definitions --resource "<resource-id>" -o table
```

Plot a window:

```bash
az monitor metrics list \
  --resource "<resource-id>" \
  --metric "<TokenMetric>" "<RequestMetric>" \
  --start-time 2026-05-20T07:00:00Z \
  --end-time 2026-05-20T10:00:00Z \
  --interval PT5M
```

---

## Log Analytics — throttling preview pattern

```kusto
AzureDiagnostics
| where TimeGenerated > ago(7d)
| where ResourceProvider == "MICROSOFT.COGNITIVESERVICES"
| where statusCode_s == "429"
| summarize count() by bin(TimeGenerated, 1h), deploymentName_s
| render timechart
```

Column names (`deploymentName_s`, etc.) depend on diagnostic configuration.

---

## Cross-layer checks

- [ ] APIM **backend duration** vs OpenAI latency: if APIM high but OpenAI low, bottleneck is not TPM.
- [ ] AKS **replica count** increased without lowering **per-pod concurrency** to Foundry/OpenAI.

---

## Prevention

- Alert at **70–80%** sustained utilization with playbook link.
- **Separate deployments** for embeddings vs chat when possible.

---

## Related files

- `azure_openai_429_rate_limit_quota_incident.md`
- `azure_openai_healthy_service_baseline.md`

**Quota metrics baseline** for **Azure OpenAI**.
