# Azure AI Foundry — Deployment Provisioning or Lifecycle Failed Incident

---

## Overview

This incident class covers **failures to create, update, scale, or replace** a model **deployment** in Azure AI Foundry (or related management APIs), or deployments stuck in **Provisioning** / **Failed** states. Downstream symptoms include **404** (name not ready), **503** (not accepting traffic), **502** (routing to incomplete backend), or **500** during management operations. RCA must combine **Activity Log**, **deployment status** in portal, **quota/SKU availability**, and **RBAC** on resource provider actions.

### What is “provisioning failed”?

- A long-running **operation** returns **Failed** or times out.
- Portal shows deployment **Failed** with an error code such as capacity, SKU, policy attachment, or invalid configuration.
- Inference calls target a **new** deployment name before it reaches **Succeeded**.

---

## Symptoms and indicators

- **New model** rollout breaks production traffic when switching DNS or config to new deployment id.
- **Activity Log** shows `Deployments_Write` or similar with **Failure**.
- **ARM** or **Bicep** pipeline fails at deployment step with detailed inner error.
- **Intermittent** partial availability if some replicas behind deployment are unhealthy.

---

## Log samples

```
2026-05-15T15:00:00.000Z [AzureAIFoundry][management] operation=Deployments_Create status=Failed error_code=SkuNotAvailable message="The selected SKU is not available in region eastus2 for this subscription" correlation_id=arm-corr-4400
```

```
2026-05-15T15:00:10.000Z [foundry][deployment] name=gpt-4o-mini-v3 state=Failed last_error="Capacity request pending approval"
```

---

## Root cause analysis

### Primary causes

1. **Insufficient regional capacity** or SKU restriction for subscription offer type.
2. **Quota** not approved for requested TPM or deployment count.
3. **Invalid** combination of **model name**, **version**, and **capacity** settings.
4. **RBAC** missing for deployment write on the identity used by pipeline.
5. **Policy** or **resource lock** prevents update.
6. **Dependency** failure in background provisioning service (often needs Azure support).

### Common scenarios

1. **Blue/green** cutover to deployment that never left **Provisioning**.
2. **Terraform** apply succeeded at state file level but **async operation** failed (always read operation status).
3. **Cost** cap or **budget** automation blocking scale-out indirectly via policy.

---

## Troubleshooting steps

### Immediate actions

1. **Portal**

   - Open Foundry resource → **Deployments** (or equivalent blade).
   - Note **state**, **error message**, **last modified** time.

2. **Activity Log**

   - Filter **Write** operations and **Failure** on the resource and parent resource group.
   - Open JSON for inner `statusMessage`.

3. **Azure CLI**

   ```bash
   az cognitiveservices account deployment list \
     --name <account-name> \
     --resource-group <rg-name> \
     -o table
   ```

   Command names vary if you use newer `az cognitiveservices` or REST; align with your resource type (Foundry vs Cognitive Services multi-service account).

4. **ARM correlation**

   - Copy **correlation request id** from failed deployment operation for support.

5. **Log Analytics** (if management logs exported)

   ```kusto
   AzureActivity
   | where TimeGenerated > ago(7d)
   | where ResourceId contains "<foundry-resource-id-substring>"
   | where ActivityStatus == "Failed"
   | project TimeGenerated, OperationName, Caller, Properties
   | order by TimeGenerated desc
   ```

### Pipeline review

- [ ] **Wait** for async operation **Succeeded** before traffic switch.
- [ ] **Idempotent** retries for ARM operations with unique operation names where required.
- [ ] **Pre-check** SKU availability in target region for CI.

---

## Resolution actions

### Short-term fixes

1. **Roll back** traffic to last **Succeeded** deployment name in AKS and APIM configs.
2. **Retry** with different **region**, **SKU**, or reduced **capacity** per guidance from error message.
3. **Submit** quota or capacity request through Azure support or self-service portal flows.
4. **Fix** RBAC for deployment pipeline identity.

### Long-term solutions

1. **Automated** readiness gate: poll deployment status until **Succeeded** or timeout with rollback.
2. **IaC** modules that encapsulate **region/SKU** compatibility matrix.
3. **Multi-region** strategy for high availability.

---

## Prevention strategies

1. **Staging** environment mirrors production **SKU** and **region** constraints.
2. **Game days** for rollout including **forced failure** of provisioning.
3. **Alerting** on deployment state not equal to **Succeeded** for any production deployment.

---

## Incident response checklist

### 0 to 15 minutes

- [ ] Stop **traffic** to incomplete deployment name.
- [ ] Identify **error code** in portal or Activity Log.

### 15 to 60 minutes

- [ ] Execute rollback or re-provision with corrected parameters.
- [ ] Open **support** if platform-side failure suspected.

### 1 to 24 hours

- [ ] RCA for pipeline gap; improve gates and documentation.

---

## Advanced troubleshooting

### List recent failed write operations

```kusto
AzureActivity
| where TimeGenerated > ago(30d)
| where ActivityStatus == "Failed"
| where OperationNameValue has "deployment" or OperationNameValue has "Deployment"
| summarize count() by OperationNameValue, tostring(Properties.statusCode)
| order by count_ desc
```

---

## Related knowledge base files

- `azure_ai_foundry_404_not_found_incident.md`
- `azure_ai_foundry_503_service_unavailable_incident.md`
- `azure_ai_foundry_successful_management_operation_baseline.md`

This document supports detailed handling of **deployment provisioning and lifecycle failures** for **Azure AI Foundry**.
