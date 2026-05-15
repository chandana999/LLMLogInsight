# Azure AI Foundry — HTTP 401 Unauthorized Incident

---

## Overview

**HTTP 401 Unauthorized** from Azure AI Foundry means the service **did not accept the caller’s credentials**: API key missing or wrong, Microsoft Entra ID (Azure AD) token invalid or expired, wrong **audience** or **tenant**, or a gateway stripped the credential before the request reached Foundry. In **APIM → AKS → Foundry** chains, 401 is often caused by **misconfigured APIM policy**, **stale secrets in Key Vault**, or **workload identity** not granted on the Foundry resource.

### What does 401 mean in practice?

- The request reached an endpoint that **requires authentication**, but the **Authorization** header, **api-key** header, or bearer token was absent, malformed, or not trusted.
- Unlike **403**, the caller is not yet established as an authenticated principal for authorization decisions.

### Typical Foundry-related behavior

- Responses include error bodies such as `invalid_api_key`, `Unauthorized`, or token validation messages (exact strings vary by API surface).
- **Intermittent** 401 after secret rotation is a strong hint of **stale pod env** or **cached secret**.

---

## Symptoms and indicators

- **Sudden** 401 for all traffic after a deployment or key rotation.
- **Subset** of pods or namespaces fail while others succeed (different secret mounts or versions).
- **APIM** test console works but AKS fails (header forwarding difference).
- **Spike** at token **lifetime** boundary (e.g. every 60–90 minutes) for MSI-based flows if refresh is broken.

---

## Log samples

### Foundry / gateway (representative)

```
2026-05-15T12:00:00.000Z [AzureAIFoundry][auth] http_status=401 error_code=unauthorized error_message="Access denied due to invalid subscription key or wrong token" request_id=fr-auth-001
2026-05-15T12:00:00.100Z [foundry][inference] deployment=gpt-4o-mini-prod outcome=denied reason=missing_api_key caller_ip=10.20.4.18
```

### AKS application

```
2026-05-15T12:00:00.200Z [ns=prod][pod=chat-api-66d7f][ERROR] Foundry request failed: 401 Unauthorized — response: {"error":{"code":"401","message":"Access denied due to invalid subscription key or wrong token"}}
2026-05-15T12:00:00.250Z [ns=prod][pod=chat-api-66d7f][WARN] KeyVault secret version=cached_v3 current_v5=true
```

### APIM (if diagnostic logs enabled)

```
2026-05-15T12:00:00.300Z [ApiManagement][request] api_id=llm-api operation_id=inference-backend response_code=401 backend_response_code=401
```

---

## Root cause analysis

### Primary causes

1. **Wrong or rotated API key** not propagated to AKS `Secret`, `ConfigMap`, or CSI driver sync lag.
2. **Entra token** acquisition failure: wrong **scope**, wrong **client id**, expired **federated credential** for workload identity.
3. **APIM** policy not forwarding `api-key` or `Authorization` to backend; **Named Value** pointing to old secret.
4. **Clock skew** on nodes causing `nbf` / `exp` validation failures (rarer but real in broken NTP environments).
5. **Wrong host**: key valid for one resource but request sent to another **project endpoint**.

### Common scenarios

1. **Friday key rotation** without rolling restart of deployments.
2. **New cluster** with correct MSI but **no role assignment** on Foundry (sometimes surfaces as 401 vs 403 depending on path; verify both).
3. **Multi-tenant** SaaS using per-tenant keys; one tenant table entry corrupt.

---

## Troubleshooting steps

### Immediate actions

1. **Reproduce with minimal curl** from a jump host (replace placeholders; never commit real keys).

   ```bash
   curl -sS -D - -o /dev/null \
     -H "api-key: $FOUNDRY_KEY" \
     -H "Content-Type: application/json" \
     "https://<your-foundry-host>/openai/deployments/<deployment>/chat/completions?api-version=2024-02-15-preview" \
     -d '{"messages":[{"role":"user","content":"ping"}],"max_tokens":5}'
   ```

2. **Compare** curl success vs AKS failure: if curl works, focus on **APIM** and **pod env**.

3. **Azure CLI — verify role assignments** (when using RBAC + Entra)

   ```bash
   az role assignment list \
     --assignee <principal-id-of-aks-mi-or-sp> \
     --scope <foundry-resource-id> \
     -o table
   ```

4. **Key Vault**

   ```bash
   az keyvault secret show --vault-name <vault> --name <secret-name> --query "id" -o tsv
   ```

   Confirm **version** matches what AKS CSI or sync expects.

5. **Log Analytics**

   ```kusto
   let t0 = ago(2h);
   ContainerLog
   | where TimeGenerated > t0
   | where LogEntry contains "401" and LogEntry contains "Foundry"
   | project TimeGenerated, PodName, LogEntry
   | order by TimeGenerated desc
   | take 200
   ```

6. **APIM** — enable **tracing** for one failing subscription; verify outbound headers on the **backend** request.

### Code analysis checklist

- [ ] Centralize Foundry client construction; log **hash of key** (not value) or **secret version id** at startup.
- [ ] Confirm **msi** / **DefaultAzureCredential** chain order in code matches intended production path.
- [ ] Search for **hardcoded** keys in wrong config layer.

---

## Resolution actions

### Short-term fixes

1. **Restore** last known good secret value or roll back rotation in Key Vault (per policy).
2. **Rolling restart** of affected Deployments / StatefulSets to pick up new secret version.
3. **Fix APIM policy** to inject correct `api-key` or bearer token from Named Value or OAuth flow.
4. **Emergency read-only** mode: route traffic to healthy region or deployment if available.

### Long-term solutions

1. **Workload identity** + **managed identity** with least-privilege RBAC; no long-lived keys in env.
2. **Automated** post-rotation job: update Named Value + **validate** synthetic call + **roll** pods.
3. **Separate** keys per environment; deny production keys in non-prod namespaces via policy.
4. **Dashboard**: 401 rate by **cluster**, **namespace**, **deployment name**.

---

## Prevention strategies

1. **Synthetic canary** every N minutes from AKS (or Azure Function) hitting Foundry with same auth path as prod.
2. **Alert** on 401 rate threshold; page for sustained 401 on inference path.
3. **Documentation** of exact headers required for each route (chat vs embeddings vs management).

---

## Incident response checklist

### 0 to 15 minutes

- [ ] Confirm 401 vs 403 (different playbooks).
- [ ] Identify first failing time and any **rotation** or **release** events.
- [ ] Capture **request_id** from Foundry if present.
- [ ] Test minimal curl with known-good key from secure location.

### 15 to 60 minutes

- [ ] Fix forwarding or secret sync; rolling restart.
- [ ] Validate APIM trace for missing headers.
- [ ] Update stakeholders.

### 1 to 24 hours

- [ ] RCA: why rotation or config drift was not safe.
- [ ] Implement automation and tests.

---

## Advanced troubleshooting

### Token lifetime correlation

```kusto
// If you emit token acquisition logs with expiry
ContainerLog
| where TimeGenerated > ago(6h)
| where LogEntry contains "token" and LogEntry contains "401"
| extend tid = extract("trace_id=([^\\s]+)", 1, LogEntry)
| summarize count() by bin(TimeGenerated, 5m)
| render timechart
```

---

## Related knowledge base files

- `azure_ai_foundry_403_forbidden_incident.md`
- `azure_ai_foundry_healthy_service_baseline.md`

This document supports detailed incident handling for **HTTP 401** on **Azure AI Foundry** in typical **APIM and AKS** environments.
