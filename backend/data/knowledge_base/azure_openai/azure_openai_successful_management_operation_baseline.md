# Azure OpenAI Service — Successful Management Operation Baseline

---

## Overview

Beyond inference, Azure OpenAI resources are managed through **Azure Resource Manager** (portal, Bicep/ARM, Terraform): **create/update model deployments**, **regenerate keys**, **network rules**, **private endpoints**, and **diagnostic settings**. Successful operations show as **Succeeded** provisioning states, **201/202/204** HTTP patterns on relevant REST calls, and coherent **Activity Log** entries.

### Purpose

- Avoid false alarms when pipelines emit **202** for long-running ARM operations.
- Provide checklist before switching **live traffic** to a new deployment name.

---

## Healthy patterns

**Deployment create/update**

- ARM operation ends **Succeeded**; deployment visible in portal with correct **model name**, **version**, and **capacity** (SKU / scale type per your configuration).

**Key rotation**

- **204** or success on regenerate; consumers updated before old key fully disabled (use overlap window per policy).

**Diagnostic settings**

- Logs flowing to Log Analytics or storage without throttling errors on the diagnostic resource itself.

---

## Representative Activity Log shapes (illustrative)

```
Operation: Microsoft.CognitiveServices/accounts/deployments/write
Status: Succeeded
Caller: pipeline-sp-1234
```

---

## Troubleshooting management path

```bash
az cognitiveservices account deployment list \
  -n <account> -g <rg> -o table
```

If deployment stuck **Provisioning** or **Failed**, pivot to `azure_openai_deployment_provisioning_failed_incident.md`.

**Activity Log query (conceptual)**

```kusto
AzureActivity
| where TimeGenerated > ago(7d)
| where ResourceGroup == "<rg>"
| where ResourceId contains "<account-name>"
| where ActivityStatus == "Failed"
| project TimeGenerated, OperationName, Caller, ActivityStatus, Properties
| order by TimeGenerated desc
```

---

## Prevention

- **Gate** traffic cutover on deployment **Succeeded** state from automation.
- **IaC** review for network and identity changes tied to OpenAI resource.

---

## Operational checklist

### After deployment change

- [ ] Portal shows deployment **Succeeded**.
- [ ] Smoke test **chat** and **embeddings** (if used) with production `api-version`.
- [ ] Secrets in Key Vault / APIM updated before deactivating old keys.

---

## Related files

- `azure_openai_deployment_provisioning_failed_incident.md`
- `azure_openai_404_not_found_incident.md`

Management operation **baseline** for **Azure OpenAI**.
