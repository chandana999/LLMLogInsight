# Azure OpenAI Service — Deployment Provisioning or Lifecycle Failed Incident

---

## Overview

Failures creating, updating, or scaling **model deployments** on an Azure OpenAI resource surface as **ARM operation failures**, deployments stuck in **Provisioning**, or runtime errors (**404**, **503**, **502**) when traffic targets a **not-ready** deployment name. This playbook ties **portal state**, **Activity Log**, and **AKS configuration** together.

---

## Symptoms

- Pipeline reports success but **inference 404** for new deployment id.
- **Activity Log** shows `deployments/write` **Failed** with inner error codes such as capacity or SKU.
- **Quota** or **region capacity** messages in error JSON.

---

## Log samples

```
2026-05-20T13:30:00.000Z [AzureActivity] operation=Microsoft.CognitiveServices/accounts/deployments/write status=Failed error="The specified SKU is not available in this region"
```

```
2026-05-20T13:30:10.000Z [ns=prod][pod=chat-api][ERROR] 404 deployment=gpt-4o-mini-v4 not found — config rolled before deployment ready
```

---

## Root cause analysis

### Primary causes

1. **SKU / capacity** unavailable for subscription in region.
2. **Invalid** model + version + capacity combination.
3. **RBAC** missing for deployment pipeline identity.
4. **Automation** switched traffic before deployment **Succeeded**.

---

## Troubleshooting steps

1. **Portal** — Deployments list; state and error message.

2. **List deployments via CLI**

   ```bash
   az cognitiveservices account deployment list \
     -n <account> -g <rg> -o table
   ```

3. **Activity Log** filtered to resource id.

   ```kusto
   AzureActivity
   | where TimeGenerated > ago(7d)
   | where ResourceId contains "<account-resource-id-fragment>"
   | where ActivityStatus == "Failed"
   | project TimeGenerated, OperationName, Caller, Properties
   ```

4. **Compare** AKS `deployment` env string to portal **exact** name.

---

## Resolution actions

### Short-term

- Roll traffic to last **Succeeded** deployment.
- Retry with supported **SKU/region**; file support or quota as needed.

### Long-term

- Readiness gate in pipeline; IaC validation matrix for model deployments.

---

## Prevention

- Alert on deployment state != Succeeded for any prod-serving name.

---

## Related files

- `azure_openai_404_not_found_incident.md`
- `azure_openai_503_service_unavailable_incident.md`
- `azure_openai_successful_management_operation_baseline.md`

**Deployment lifecycle** failures for **Azure OpenAI**.
