# Azure AI Foundry — Healthy Service Baseline

---

## Overview

This document defines a **healthy baseline** for an Azure AI Foundry–backed LLM platform: inference succeeds at expected rates, **5xx** and **429** rates are negligible, deployments are in **Succeeded** state, and cross-service correlation (**APIM → AKS → Foundry**) shows consistent **trace** identifiers and stable latency distributions. Use it during incidents to answer: **what changed compared to normal?**

### Purpose

- **Baseline comparison** for metrics and logs during Sev investigations.
- **Onboarding** for engineers unfamiliar with Foundry observability fields.
- **SLO** anchor for error budgets and alerting thresholds.

### When to use this baseline

- First hour of an incident: compare current dashboards to this document’s ranges (adjust ranges to **your** historical data).
- After major releases: re-baseline p95 latency and token histograms.
- When designing **synthetic canaries**.

---

## Healthy service indicators

**Platform**

- All production **deployments** show **Succeeded** (or equivalent healthy state) in portal.
- **Regional** service health shows no active incident for dependent Azure services you rely on.

**Traffic and errors**

- **HTTP 5xx** rate from Foundry path near zero sustained (define numeric threshold per org, e.g. &lt; 0.1% of requests over 15 minutes).
- **HTTP 429** rare except during known batch windows; no unbounded retry storms.
- **401/403** stable at expected low background (misconfigured clients), not sudden cliffs.

**Latency and tokens**

- **p50/p95/p99** latency stable week-over-week for reference prompt set.
- **Tokens per request** distribution stable; sudden shift may indicate RAG or prompt regression, not only Foundry.

**Safety and policy**

- **Content filter** block rate matches governance expectations; no unexplained spike.

---

## Representative healthy log lines

```
2026-05-15T09:00:00.000Z [AzureAIFoundry][health] project=proj-llm-eastus status=ok deployments_ready=5 inference_endpoint=reachable control_plane=ok
2026-05-15T09:00:01.000Z [AzureAIFoundry][inference] deployment=gpt-4o-mini-prod http_status=200 latency_ms=540 tokens_total=612 outcome=success request_id=fr-base-001
2026-05-15T09:00:02.000Z [foundry][quota] utilization_tpm=0.35 utilization_rpm=0.18 health=ok
```

---

## Metrics baseline table (tune to your environment)

| Metric | Example healthy pattern |
|--------|-------------------------|
| Successful calls / Total calls | Ratio ~1.0 sustained |
| Server errors | ~0 sustained |
| Throttling (429) | Near zero outside known jobs |
| Latency p95 | Within historical band |
| TPM / RPM | Material headroom below limit |
| Empty completions (if tracked) | Stable; spikes trigger content-filter playbook |

---

## Troubleshooting usage (healthy vs not)

When metrics **deviate**:

1. Open **Foundry metrics** blade; add **latency**, **tokens**, **errors**, **throttling** series available for your resource type.
2. Overlay **AKS** CPU/memory and **APIM** request count if in same dashboard.
3. Slice by **deployment name** to isolate a bad model rollout.

**Azure CLI example (metric names may vary)**

```bash
az monitor metrics list-definitions \
  --resource "<foundry-resource-id>" \
  --query "[].{name:name.value, unit:unit}" -o table
```

---

## Correlation fields to standardize in AKS logs

- `foundry_request_id` — from response header or JSON when available.
- `trace_id` / `correlation_id` — propagated from APIM or user session.
- `deployment` — string exactly as in Foundry portal.
- `region` — Azure region of Foundry resource.

---

## Prevention strategies

1. **Weekly** review of baseline charts; annotate known events (launches).
2. **Synthetic** probe hitting Foundry via same APIM + auth path as production.
3. **Documentation** of which dashboards are authoritative for LLM health.

---

## Operational checklist (non-incident)

### Weekly hygiene

- [ ] Review deployment states and pending quota requests.
- [ ] Review 429 and 5xx trends.
- [ ] Confirm canary success rate.

### After change windows

- [ ] Re-run synthetic suite.
- [ ] Compare p95 latency 24h before vs after.

---

## Related knowledge base files

- `azure_ai_foundry_successful_inference_baseline.md`
- `azure_ai_foundry_quota_metrics_healthy_baseline.md`
- `azure_ai_foundry_429_rate_limit_quota_incident.md`

This document provides **detailed baseline** guidance for **healthy Azure AI Foundry** operation in production contexts.
