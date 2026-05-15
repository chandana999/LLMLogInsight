# Azure AI Foundry — HTTP 404 Not Found Incident

---

## Overview

**HTTP 404 Not Found** when calling Azure AI Foundry almost always reflects an incorrect **URL**, **deployment name**, **project host**, or **api path segment**—or a deployment that was **deleted** or **never finished provisioning**. Less commonly, a **routing** or **DNS** issue sends traffic to a host that does not expose the intended resource. This document supports deep triage alongside **AKS configuration** and **APIM backend** templates.

### 404 vs 403

- **403**: authenticated and denied.
- **404**: resource path not found (including “deployment id string wrong” cases).

---

## Symptoms and indicators

- Failure **only** after config or Helm chart promotion.
- **Intermittent** 404 if traffic split between **old** and **new** gateway configs.
- **curl** from laptop works with one host; AKS uses different **base URL** env var.

---

## Log samples

```
2026-05-15T16:20:00.000Z [AzureAIFoundry][routing] http_status=404 error_message="Deployment 'gpt-4o-mini-prod-old' not found" request_id=fr-404-01
```

```
2026-05-15T16:20:00.100Z [ns=prod][pod=chat-api][ERROR] POST .../deployments/gpt-4o-mini-prod-old/chat/completions returned 404
```

---

## Root cause analysis

### Primary causes

1. **Typo** in deployment name between environments.
2. **Case sensitivity** or hidden whitespace in env vars.
3. **Deleted** deployment still referenced in **ConfigMap**.
4. **Wrong region** host copied into secret.
5. **APIM** `backend-id` or `rewrite-uri` points to obsolete path.

### Common scenarios

1. **Blue/green**: green deployment never promoted but traffic switched.
2. **Terraform** output consumed wrong attribute for deployment name.

---

## Troubleshooting steps

### Immediate actions

1. **Portal**: list deployments and **exact** deployment id string.

2. **String compare** in AKS:

   ```bash
   kubectl -n prod get configmap llm-config -o yaml
   ```

3. **curl** from jump host with **exact** URL AKS uses (from env dump).

4. **APIM** — export backend URL template; diff vs known-good.

5. **Log Analytics**

   ```kusto
   ContainerLog
   | where TimeGenerated > ago(6h)
   | where LogEntry contains "404" and LogEntry contains "deployments/"
   | parse LogEntry with * "deployments/" deployment "/" *
   | summarize count() by deployment
   | order by count_ desc
   ```

---

## Resolution actions

### Short-term fixes

1. **Correct** deployment string; rolling restart pods.
2. **Fix** APIM backend URL; invalidate cache if any.

### Long-term solutions

1. **Deploy-time assertion** that deployment exists via management API read.
2. **Single source of truth** for base URL and deployment in Key Vault + reference from IaC.

---

## Prevention strategies

1. **Smoke test** after every infra apply touching LLM endpoints.
2. **Alert** on 404 ratio spike for Foundry host only.

---

## Incident response checklist

### 0 to 15 minutes

- [ ] Verify deployment exists in portal.
- [ ] Compare AKS and APIM URL strings byte-for-byte if needed.

### 15 to 60 minutes

- [ ] Deploy fix; validate traffic.

### 1 to 24 hours

- [ ] RCA for config drift prevention.

---

## Related knowledge base files

- `azure_ai_foundry_deployment_provisioning_failed_incident.md`
- `azure_ai_foundry_403_forbidden_incident.md`

Detailed guidance for **HTTP 404** on **Azure AI Foundry**.
