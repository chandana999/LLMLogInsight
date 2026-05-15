# Azure AI Foundry — HTTP 503 Service Unavailable Incident

---

## Overview

**HTTP 503 Service Unavailable** means Foundry or its gateway is **temporarily unable** to serve requests: **overload shedding**, **deployment not ready**, **maintenance**, or **no healthy backend capacity**. It can overlap with **429** in user experience (both are “try again later”) but **diagnostics and remediation** differ—503 often ties to **capacity not yet provisioned**, **cold start**, or **platform maintenance**, whereas 429 ties to **explicit rate limits**.

---

## Symptoms

- **503** alongside rising **pending requests** or **unhealthy** deployment state in portal.
- **Spike** immediately after pointing traffic to **new** deployment.
- **Regional** advisory during Azure incident.

---

## Log samples

```
2026-05-15T18:00:00.000Z [AzureAIFoundry][inference] http_status=503 error_message="The service is temporarily unable to receive requests" deployment=gpt-4o-mini-prod request_id=fr-503-01
```

```
2026-05-15T18:00:00.050Z [foundry][capacity] pending_requests=9200 outcome=shed_load region=eastus2
```

---

## Root cause analysis

### Primary causes

1. **Deployment** still **Provisioning** or in **Failed** partial state.
2. **Saturated** capacity without throttle yet classified as 429 (verify metrics).
3. **Maintenance** or **platform** incident.
4. **Autoscale** lag for inference pool behind gateway.

---

## Troubleshooting steps

1. **Portal**: deployment **state** and **activity** timeline.

2. **Metrics**: queue depth, 503 rate, successful calls, latency.

3. **Reduce** traffic: feature flags, queue user requests, pause batch.

4. **Log Analytics**

   ```kusto
   AzureDiagnostics
   | where TimeGenerated > ago(2h)
   | where statusCode_s == "503" or ResultCode == 503
   | summarize count() by operationName_s, bin(TimeGenerated, 5m)
   ```

5. **Compare** with `azure_ai_foundry_429_rate_limit_quota_incident.md` playbooks if metrics show TPM pegged.

---

## Resolution actions

### Short-term

- **Route** to healthy deployment or region.
- **Wait** for provisioning completion before traffic switch next time.

### Long-term

- **Pre-warm**; **HPA** on AKS does not fix Foundry capacity—coordinate Azure quota and deployment design.

---

## Prevention

- **Readiness** gates; **SLO** alerts on 503; game days.

---

## Incident response checklist

- [ ] Confirm deployment **Succeeded** in portal.
- [ ] Check service health; communicate ETA.

---

## Related files

- `azure_ai_foundry_429_rate_limit_quota_incident.md`
- `azure_ai_foundry_deployment_provisioning_failed_incident.md`

Detailed guidance for **HTTP 503** on **Azure AI Foundry**.
