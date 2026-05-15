# Vector Search — HTTP 401 Unauthorized or Invalid API Key Incident

---

## Overview

**HTTP 401** from **Azure AI Search** (or equivalent auth failure in Qdrant with API key / JWT) means the caller did not present valid **admin** or **query** keys, **Azure RBAC** token was invalid, or **SAS**/connection string was wrong. In **AKS**, common causes are **stale Key Vault** secret, wrong **search service URL** region pair, or **APIM** stripping `api-key` headers.

---

## Symptoms

- **401** cliff after secret rotation without pod restart.
- Works from **developer** machine with local `.env` but fails in **prod** namespace.

---

## Log samples

```
2026-05-22T10:30:00Z [azure-search] operation=search http_status=401 detail="Invalid API key"
```

---

## Troubleshooting steps

1. **curl** search API with `api-key` header and minimal query (redact keys in shell history settings).

2. **Key Vault** secret version vs what AKS CSI mounted.

3. **RBAC** — if using **Azure AD** auth to search, verify roles and token audience.

4. **Kusto**

   ```kusto
   AzureDiagnostics
   | where TimeGenerated > ago(3h)
   | where ResourceProvider == "MICROSOFT.SEARCH"
   | where statusCode_s == "401"
   | summarize count() by bin(TimeGenerated, 5m)
   ```

---

## Resolution actions

### Short-term

- Fix key / RBAC; rolling restart pods; fix APIM header policy.

### Long-term

- **Managed identity** + RBAC where supported; automated rotation with validation.

---

## Related files

- `vector_search_403_forbidden_rbac_or_network_incident.md`

**HTTP 401** for **vector search** auth.
