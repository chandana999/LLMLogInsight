# Azure OpenAI Service — HTTP 401 Unauthorized Incident

---

## Overview

**HTTP 401 Unauthorized** from **Azure OpenAI** means authentication failed: missing or invalid **`api-key`** header, wrong **Microsoft Entra ID** bearer token, expired credential, incorrect **audience** or **tenant**, or an intermediary (**APIM**) stripping credentials before the request reaches `*.openai.azure.com`.

### 401 vs 403

- **401**: identity not established or not accepted.
- **403**: identity accepted but not permitted (RBAC, network, or policy).

---

## Symptoms

- **Cliff** in success rate after key rotation, secret sync failure, or certificate expiry.
- **Subset** of pods failing (different mounted secrets or versions).
- **APIM** test succeeds but AKS fails (header forwarding).

---

## Log samples

```
2026-05-20T11:00:00.000Z [AzureOpenAI][RequestResponse] operation=ChatCompletions_Create result=401 error_message="Access denied due to invalid subscription key or wrong token" request_id=aoai-auth-01
```

```
2026-05-20T11:00:00.100Z [ns=prod][pod=chat-api][ERROR] OpenAI 401 — invalid api-key (host=aoai-prod.openai.azure.com)
```

---

## Root cause analysis

### Primary causes

1. **Rotated key** not propagated to Key Vault, APIM Named Value, or AKS Secret.
2. **Managed identity** token acquisition misconfigured (wrong scope for `https://cognitiveservices.azure.com/.default` or product-specific scope).
3. **APIM** policy not forwarding `api-key` or `Authorization`.
4. **Clock skew** on nodes affecting JWT `exp`/`nbf`.

### Common scenarios

- Rolling restart missing after CSI secret update.
- Wrong **subscription** key used for `api-key` (Key1 vs Key2 confusion).

---

## Troubleshooting steps

### Immediate actions

1. **curl** from secure jump host (never log raw key):

   ```bash
   curl -sS -D - -o /dev/null \
     -H "api-key: $AOAI_KEY" \
     -H "Content-Type: application/json" \
     "https://<resource>.openai.azure.com/openai/deployments/<deployment>/chat/completions?api-version=2024-02-15-preview" \
     -d "{\"messages\":[{\"role\":\"user\",\"content\":\"ping\"}],\"max_tokens\":5}"
   ```

2. If curl works, inspect **APIM** trace and AKS env injection.

3. **Key Vault**

   ```bash
   az keyvault secret show --vault-name <vault> --name <secret> --query "id" -o tsv
   ```

4. **RBAC for token auth**

   ```bash
   az role assignment list --assignee <principal-id> --scope <resource-id> -o table
   ```

5. **Log Analytics**

   ```kusto
   ContainerLog
   | where TimeGenerated > ago(3h)
   | where LogEntry contains "401" and LogEntry contains "openai.azure.com"
   | project TimeGenerated, PodName, LogEntry
   ```

---

## Resolution actions

### Short-term

- Restore known-good key or fix Named Value; **rolling restart** AKS deployments.
- Fix APIM policy to inject credentials.

### Long-term

- Prefer **managed identity** + RBAC over long-lived keys.
- Automated rotation with validation and controlled rollout.

---

## Prevention

- Synthetic auth test every N minutes from AKS namespace.
- Alert on sustained 401 rate.

---

## Incident response checklist

- [ ] Confirm 401 vs TLS/DNS misroutes.
- [ ] Identify rotation or release events.
- [ ] Validate curl path; then APIM; then pod.

---

## Related files

- `azure_openai_403_forbidden_incident.md`
- `azure_openai_healthy_service_baseline.md`

Detailed **HTTP 401** guidance for **Azure OpenAI**.
