# Azure AI Foundry — HTTP 502 Bad Gateway Incident

---

## Overview

**HTTP 502 Bad Gateway** indicates an intermediary or edge component received an **invalid or empty response** from an **upstream** inference host, or could not establish a valid connection to complete the request. For Foundry, this often correlates with **routing changes**, **incomplete deployment registration**, **transient upstream faults**, or **TLS/proxy** issues in rare enterprise setups. Differentiate from **500** (server declared internal error) and **503** (service unavailable / overload) using response bodies and **metrics**.

---

## Symptoms

- **502** without preceding **429** spike; may be regional.
- **Correlates** with new deployment rollout or platform incident advisory.
- **Intermittent** single-cell impact pattern (if visible in your telemetry).

---

## Log samples

```
2026-05-15T17:40:00.000Z [AzureAIFoundry][gateway] http_status=502 error_message="Bad gateway while contacting model inference backend" request_id=fr-502-01 region=eastus2
```

```
2026-05-15T17:40:00.100Z [ns=prod][pod=chat-api][ERROR] Upstream 502 from Foundry host=<host> deployment=gpt-4o-mini-prod
```

---

## Root cause analysis

### Primary causes

1. **Upstream** model host unreachable or returned malformed gateway response.
2. **Provisioning** incomplete: routing references backend not yet healthy.
3. **Platform** fault during rollout (watch service health).
4. **Enterprise** SSL inspection breaking TLS (validate with controlled test).

---

## Troubleshooting steps

1. **Service health** and **status.azure.com** for region.

2. **Metrics**: 502 rate vs total calls; correlate with deployment operations in Activity Log.

3. **Retry** with exponential backoff from isolated client; if persistent, escalate with **request_id**.

4. **Azure CLI**

   ```bash
   az monitor activity-log list \
     --resource-id "<foundry-resource-id>" \
     --start-time 2026-05-15T17:30:00Z \
     --end-time 2026-05-15T17:50:00Z \
     --query "[?status.value=='Failed']"
   ```

5. **Log Analytics**

   ```kusto
   AzureDiagnostics
   | where TimeGenerated > ago(3h)
   | where statusCode_s == "502" or ResultCode == 502
   | summarize count() by bin(TimeGenerated, 1m)
   ```

---

## Resolution actions

### Short-term

- **Failover** region or deployment if available.
- **Rollback** client traffic to last known good deployment name.

### Long-term

- **Health-gated** rollouts; synthetic canaries per region.

---

## Prevention

- **Multi-region** design; circuit breaker on 502 bursts.

---

## Incident response checklist

- [ ] Confirm 502 not generated locally by misconfigured reverse proxy in AKS.
- [ ] Collect request_id; open Azure support if platform-wide.

---

## Related files

- `azure_ai_foundry_500_internal_server_error_incident.md`
- `azure_ai_foundry_503_service_unavailable_incident.md`
- `azure_ai_foundry_deployment_provisioning_failed_incident.md`

Detailed guidance for **HTTP 502** on **Azure AI Foundry**.
