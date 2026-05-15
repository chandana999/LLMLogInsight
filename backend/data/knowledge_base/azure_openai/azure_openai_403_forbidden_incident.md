# Azure OpenAI Service — HTTP 403 Forbidden Incident

---

## Overview

**HTTP 403 Forbidden** from **Azure OpenAI** means the caller was **authenticated** but **not authorized** for the operation or **deployment**, or a **network / private endpoint** rule blocks the path. Typical causes: missing **Cognitive Services User** (or equivalent) role on the resource for a managed identity, **private link** only configuration while traffic uses public egress incorrectly, **custom subdomain** / **firewall** rules, or **Azure Policy** deny.

---

## Symptoms

- Works from **developer** VPN or portal test but fails from **AKS** egress IP.
- **All** calls 403 after **private endpoint** rollout until DNS and routing fixed.

---

## Log samples

```
2026-05-20T11:30:00.000Z [AzureOpenAI][RequestResponse] result=403 error_message="Caller is not authorized to access this resource" request_id=aoai-403-01
```

```
2026-05-20T11:30:00.100Z [ns=prod][pod=chat-api][ERROR] 403 from aoai-prod.openai.azure.com — check RBAC for user-assigned MI
```

---

## Root cause analysis

### Primary causes

1. **RBAC** not assigned to the correct **principal** at correct **scope** (resource or RG).
2. **Private endpoint** enabled without **private DNS** resolution from AKS VNet.
3. **Firewall** rules on the Cognitive Services account excluding AKS egress path.
4. **Policy** deny at subscription scope.

---

## Troubleshooting steps

1. **Portal**: Networking blade — public access, firewall rules, private endpoints.

2. **Role assignments**

   ```bash
   az role assignment list --assignee <principal-id> --all -o table
   ```

3. **DNS from AKS** (follow your security process):

   ```bash
   kubectl run -n nettools --rm -it nettools --image=mcr.microsoft.com/azure-cli -- bash
   # then nslookup <resource>.openai.azure.com or private link FQDN per design
   ```

4. **Activity Log** for deny / policy events.

5. **Log Analytics**

   ```kusto
   ContainerLog
   | where TimeGenerated > ago(6h)
   | where LogEntry contains "403" and LogEntry contains "openai"
   ```

---

## Resolution actions

### Short-term

- Add missing RBAC; wait for propagation.
- Fix **private DNS zone** links and UDR/NAT as designed.

### Long-term

- IaC for RBAC + private link; onboarding checklist for new clusters.

---

## Prevention

- Automated policy check: cluster identity must have role before prod deploy.

---

## Incident response checklist

- [ ] Classify 403 vs 401.
- [ ] Map network path public vs private.
- [ ] Verify RBAC and firewall in parallel.

---

## Related files

- `azure_openai_401_unauthorized_incident.md`
- `azure_openai_404_not_found_incident.md`

Detailed **HTTP 403** guidance for **Azure OpenAI**.
