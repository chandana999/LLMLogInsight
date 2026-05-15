# Azure AI Foundry — Successful Management Operation Baseline (HTTP 201 / 202 / 204)

---

## Overview

Management operations against Azure AI Foundry (and related Azure Resource Manager surfaces) include **creating deployments**, **rotating keys**, **submitting async jobs**, and **deleting** resources. Successful flows commonly return **201 Created**, **202 Accepted** (async), or **204 No Content**. This baseline helps engineers distinguish **normal long-running provisioning** from **stuck** or **failed** states covered in the deployment failure incident document.

### Purpose

- Reduce false incidents when monitoring sees **202** then polling continues.
- Standardize **what to log** from CI/CD pipelines for auditability.

---

## HTTP 201 Created — what “good” looks like

- Response includes resource identifiers; subsequent **GET** shows **Provisioning** then **Succeeded** within expected time window (environment-specific SLA).

```
2026-05-15T09:30:00.010Z [AzureAIFoundry][management] operation=Deployments_Create status=201 request_id=fr-mgmt-201aa arm_correlation_id=arm-7788
```

**Operational follow-up**

- Poll deployment status until **Succeeded** before shifting live traffic.

---

## HTTP 202 Accepted — async jobs

- **Location** or **Azure-AsyncOperation** style headers may be returned (exact headers depend on API).
- Polling should use **recommended interval**; backoff on errors.

```
2026-05-15T09:32:00.050Z [AzureAIFoundry][async] operation=BatchInference_Submit status=202 async_operation_id=op-aa9911
```

**Operational follow-up**

- Log **async_operation_id** in pipeline output for correlation to Activity Log.

---

## HTTP 204 No Content — deletes and similar

```
2026-05-15T09:35:00.200Z [AzureAIFoundry][management] operation=Keys_Regenerate status=204 request_id=fr-mgmt-204bb
```

**Operational follow-up**

- Invalidate caches and **restart** AKS consumers that cache keys, if applicable.

---

## Troubleshooting steps (management path)

1. **Activity Log** — filter resource; confirm **Success** entries for write operations.

2. **Azure CLI** — list deployments after apply:

   ```bash
   az deployment group list -g <rg> --query "[].{name:name, state:properties.provisioningState}" -o table
   ```

3. **If stuck in Provisioning** — pivot to `azure_ai_foundry_deployment_provisioning_failed_incident.md`.

---

## Prevention strategies

1. **Pipeline** gates: no traffic switch until **Succeeded**.
2. **Idempotent** ARM deployments with clear naming conventions.
3. **Audit** logs retained for management operations.

---

## Operational checklist

### After every production management change

- [ ] Verify deployment list matches expected names and SKUs.
- [ ] Run minimal inference smoke test.
- [ ] Confirm secrets rotation propagated to AKS if keys touched.

---

## Related knowledge base files

- `azure_ai_foundry_deployment_provisioning_failed_incident.md`
- `azure_ai_foundry_404_not_found_incident.md`

Detailed baseline for **successful management operations** on **Azure AI Foundry**.
