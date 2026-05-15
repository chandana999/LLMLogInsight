# Azure OpenAI Service — HTTP 503 Service Unavailable Incident

---

## Overview

**HTTP 503 Service Unavailable** from **Azure OpenAI** means the service **temporarily cannot** serve requests: **overload**, **capacity not ready**, **maintenance**, or **no healthy backend**. Compare metrics with **429** (explicit throttle) — some user experiences overlap.

---

## Symptoms

- **503** with rising **pending** or **queue** indicators in diagnostics (if available).
- Immediately after pointing traffic to **new** deployment not yet ready.

---

## Log samples

```
2026-05-20T16:00:00.000Z [AzureOpenAI][RequestResponse] result=503 error_message="The service is temporarily unable to process requests" request_id=aoai-503-01
```

---

## Root cause analysis

### Primary causes

1. **Deployment provisioning** incomplete.
2. **Regional** capacity or maintenance.
3. **Severe overload** presenting as 503 instead of 429 in some cases — verify metrics.

---

## Troubleshooting steps

1. **Portal** deployment state.

2. **Reduce** traffic; pause batch jobs.

3. **Service health** advisories.

4. **Log Analytics**

   ```kusto
   AzureDiagnostics
   | where TimeGenerated > ago(2h)
   | where statusCode_s == "503" or ResultCode == 503
   | summarize count() by operationName_s, bin(TimeGenerated, 5m)
   ```

---

## Resolution actions

### Short-term

- Route to healthy deployment/region; wait for provisioning success before next cutover.

### Long-term

- Readiness gates; pre-warm; quota planning.

---

## Related files

- `azure_openai_429_rate_limit_quota_incident.md`
- `azure_openai_deployment_provisioning_failed_incident.md`

**HTTP 503** for **Azure OpenAI**.
