# Azure AI Foundry — Quota and Metrics Healthy Baseline

---

## Overview

This document defines **healthy quota and utilization** patterns for Azure AI Foundry–backed workloads: **TPM/RPM headroom**, low sustained **429** rate, stable **queue** or **pending request** indicators (when exposed), and coherent cross-layer metrics (**APIM**, **AKS**, **Foundry**). Pair with `azure_ai_foundry_429_rate_limit_quota_incident.md` when limits are breached.

### Purpose

- Set **alert thresholds** with justification.
- Train on-call to read **leading indicators** (utilization rising before user pain).

---

## Healthy utilization patterns

**Tokens per minute (TPM)**

- Short spikes above 70% of limit may be acceptable during bursty traffic if **429** remains negligible.
- **Sustained** operation above ~80% of limit without headroom planning is a common precursor to incidents.

**Requests per minute (RPM)**

- Same logic as TPM; watch **parallel small requests** that burn RPM without huge TPM.

**429 rate**

- Near zero in steady state; known batch windows documented with different alert policy.

**Latency**

- **p95** stable; rapid increase while utilization high suggests approaching saturation.

---

## Representative diagnostic log lines

```
2026-05-15T09:45:00.000Z [AzureAIFoundry][metrics] deployment=gpt-4o-mini-prod tpm_current=42000 tpm_limit=120000 rpm_current=110 rpm_limit=600 status=within_limits
2026-05-15T09:45:01.000Z [foundry][quota] project=proj-llm-eastus headroom_tpm=0.65 headroom_rpm=0.82 health=ok
```

---

## Azure Monitor usage (examples)

**Discover metrics**

```bash
az monitor metrics list-definitions --resource "<resource-id>" -o table
```

**Plot a window**

```bash
az monitor metrics list \
  --resource "<resource-id>" \
  --metric "<TokenRelatedMetricName>" "<RequestRelatedMetricName>" \
  --start-time 2026-05-15T08:00:00Z \
  --end-time 2026-05-15T10:00:00Z \
  --interval PT5M
```

Metric names vary; always discover rather than assume.

---

## Log Analytics — example aggregation

```kusto
// If 429 appears in diagnostic logs with deployment dimension
AzureDiagnostics
| where TimeGenerated > ago(7d)
| where statusCode_s == "429"
| summarize count() by deploymentName_s, bin(TimeGenerated, 1h)
| render timechart
```

---

## Cross-layer correlation checklist

- [ ] APIM **backend duration** not exploding while Foundry TPM still low (could indicate different bottleneck).
- [ ] AKS **outbound concurrency** not stepped with replica count in a way that multiplies Foundry load unexpectedly.

---

## Prevention strategies

1. **Alert** on sustained high utilization with different severity than instantaneous 429 spike.
2. **Quarterly** capacity review with product roadmap.
3. **Embeddings** isolated from chat deployment where possible.

---

## Operational checklist

### Monthly capacity review

- [ ] Review growth trend for TPM/RPM.
- [ ] File quota requests before marketing events.

---

## Related knowledge base files

- `azure_ai_foundry_429_rate_limit_quota_incident.md`
- `azure_ai_foundry_healthy_service_baseline.md`

Detailed **quota and metrics baseline** for **Azure AI Foundry**.
