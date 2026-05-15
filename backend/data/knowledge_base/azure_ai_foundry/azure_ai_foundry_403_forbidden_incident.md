# Azure AI Foundry — HTTP 403 Forbidden Incident

---

## Overview

**HTTP 403 Forbidden** means the caller was **authenticated** but **not authorized** to perform the operation or use the **deployment** under the configured **policies** and **network rules**. This is distinct from **401** (no valid identity). On Azure AI Foundry, 403 commonly involves **Azure RBAC**, **resource locks**, **private endpoint** restrictions, **conditional access**, or **project-level** access controls.

### When to suspect 403 vs 401

- **401**: missing or invalid credential.
- **403**: credential accepted, but policy or RBAC denies the action (wrong role, wrong subscription, blocked network path treated as forbidden, or explicit deny in policy).

---

## Symptoms and indicators

- **Works** from developer VPN or portal **Test** pane but **fails** from AKS egress IP.
- **Service principal** or **managed identity** can list resources but cannot **invoke** deployment.
- **Intermittent** 403 only from certain **clusters** or **node pools** (SNAT or outbound path differences).
- After **private link** rollout, all public-path traffic returns 403 or connection failure (sometimes surfaced differently).

---

## Log samples

```
2026-05-15T12:30:00.000Z [AzureAIFoundry][rbac] http_status=403 error_code=permission_denied message="The principal does not have permission to perform action Microsoft.CognitiveServices/accounts/FoundryAccounts/deployments/use/action" request_id=fr-rbac-002
2026-05-15T12:30:00.100Z [foundry][inference] deployment=gpt-4o-mini-prod outcome=denied reason=project_policy caller_oid=<guid>
```

```
2026-05-15T12:30:00.200Z [ns=prod][pod=chat-api][ERROR] Foundry 403: {"error":{"code":"403","message":"Caller is not authorized to access this resource"}}
```

---

## Root cause analysis

### Primary causes

1. **Missing RBAC** role for the identity calling Foundry (e.g. Cognitive Services User, or product-specific use action on deployment scope).
2. **Deny assignment** or **Azure Policy** blocking usage in subscription.
3. **Network**: request arrives from **disallowed** public IP; **private endpoint only** enabled but AKS uses public egress without proper UDR / NAT alignment.
4. **Conditional Access** or **tenant** restrictions for user-delegated flows.
5. **Wrong subscription or resource** in URL while token is valid for another tenant.

### Common scenarios

1. **New AKS workload identity** created but **role assignment** not applied to Foundry resource group.
2. **Hub-spoke** design: AKS spoke cannot resolve **private DNS zone** for Foundry; connection falls back or hits wrong endpoint.
3. **APIM** uses subscription key A but backend tries MSI without RBAC.

---

## Troubleshooting steps

### Immediate actions

1. **Identify principal**

   - For MSI: client id / object id of user-assigned identity or kubelet identity.
   - For SP: application id used by AKS or APIM.

2. **List role assignments at correct scope**

   ```bash
   az role assignment list --assignee <principal-id> --all -o table
   ```

   Confirm assignments on the **Foundry account** and, if required, **deployment** or **resource group** scope per your org standards.

3. **Network path**

   - From AKS: `kubectl run netcheck --rm -it --image=curlimages/curl -- curl -v https://<foundry-host>/...` (follow security policies).
   - Verify **private DNS** resolution and whether traffic goes **privately** or to public IP.

4. **Log Analytics**

   ```kusto
   ContainerLog
   | where TimeGenerated > ago(2h)
   | where LogEntry contains "403" and (LogEntry contains "Foundry" or LogEntry contains "services.ai.azure.com")
   | project TimeGenerated, PodName, LogEntry
   ```

5. **Activity Log** in Azure portal on the Foundry resource for **deny** or **policy** events in the incident window.

### Configuration review

- [ ] Private endpoint + **DNS zone link** to AKS VNet.
- [ ] **Outbound type** and **NAT** for AKS; stable egress if IP allowlisting is used anywhere.
- [ ] **APIM** policy: confirm which identity Foundry sees (APIM’s identity vs original caller via `forward-request`).

---

## Resolution actions

### Short-term fixes

1. **Grant** least-privilege role to the correct principal at the correct scope; wait for **propagation** (can be several minutes).
2. **Adjust** network rules: temporary controlled allow for validation (then tighten).
3. **Fix** DNS or UDR so AKS uses the intended **private** path.
4. **Rollback** policy change if recent deny assignment caused blast radius.

### Long-term solutions

1. **IaC** for all RBAC and private link associations; PR review checklist.
2. **Per-environment** service principals or user-assigned identities; no shared prod identity in dev.
3. **Documentation** of required roles per integration pattern (APIM-only vs AKS-direct).

---

## Prevention strategies

1. **Automated** policy checks in CI: principal must have required roles before prod deploy.
2. **Dashboards** on 403 rate by cluster and identity.
3. **Runbook** for “new cluster onboarding” including RBAC + DNS validation steps.

---

## Incident response checklist

### 0 to 15 minutes

- [ ] Confirm HTTP **403** (not 401, not TLS error).
- [ ] Collect **principal id** and **Foundry resource id**.
- [ ] Note any **network** or **private link** changes in last 48 hours.

### 15 to 60 minutes

- [ ] Apply missing RBAC or fix DNS / private link path.
- [ ] Re-test from AKS pod and from APIM trace.
- [ ] Communicate resolution or workaround.

### 1 to 24 hours

- [ ] RCA and harden IaC / guardrails.

---

## Advanced troubleshooting

### Correlate 403 with Activity Log

Use portal **Activity log** filtered to **Failure** on the Foundry resource and align timestamps with first client 403.

---

## Related knowledge base files

- `azure_ai_foundry_401_unauthorized_incident.md`
- `azure_ai_foundry_404_not_found_incident.md`

This document supports detailed handling of **HTTP 403 Forbidden** on **Azure AI Foundry**.
