# Vector Search — HTTP 403 Forbidden (RBAC, IP Rules, or Private Link) Incident

---

## Overview

**HTTP 403** from **Azure AI Search** indicates authenticated caller is **not allowed**: **RBAC** missing role, **network** rules (firewall / private endpoint) block the caller’s path, or **index-level** access control (if used). **Self-hosted Qdrant** may return 403 with TLS or API key scopes depending on configuration.

---

## Symptoms

- **403** from **AKS** but success from **VPN**-attached developer (IP allowlist).
- After **private link** enablement without **DNS** update for AKS egress.

---

## Troubleshooting steps

1. **Portal** — Networking / **Firewall** / **Private endpoint** for search service.

2. **Role assignments** for managed identity used by AKS.

3. **DNS** resolution from pod to **private** vs **public** hostname.

4. **Kusto**

   ```kusto
   AzureDiagnostics
   | where TimeGenerated > ago(6h)
   | where statusCode_s == "403"
   | summarize count() by CallerIPAddress_s
   ```

---

## Resolution actions

### Short-term

- Add **IP rules** or fix **private DNS**; grant **Search Index Data Reader** (or appropriate) to MI.

### Long-term

- **IaC** for network + RBAC; onboarding checklist per cluster.

---

## Related files

- `vector_search_401_unauthorized_or_invalid_key_incident.md`
- `vector_search_connection_or_dns_failure_incident.md`

**HTTP 403** for **vector search**.
