# AKS — RBAC, ServiceAccount, Workload Identity, or Federated Credential Incident

---

## Overview

Workloads need **identity** to reach **Azure Key Vault**, **ACR**, **Storage**, **Azure OpenAI**, or **Foundry** with **Microsoft Entra ID**. Failures include **wrong** `ServiceAccount` token mount, **missing** **federated identity credential**, **audience** mismatch, or **RBAC** denying **TokenRequest**. Logs often show **401**, **AADSTS** codes, or **DefaultAzureCredential** chain exhaustion.

---

## Purpose

- Restore **OIDC workload identity** or **legacy** secret-based auth without widening blast radius.

---

## When to use this runbook

- Pods log **`ChainedTokenCredential` failed**, **`ManagedIdentityCredential` authentication unavailable**, or **403** from Azure **ARM**/data plane with **AAD** message.
- **ImagePull** works but **runtime** Key Vault access fails (different from ACR pull).

---

## Symptoms

- **Sudden** failure after **AKS** OIDC issuer URL rotation or **Entra** app **credential** expiry.
- **Only** pods using a specific **ServiceAccount** fail.

---

## Log samples

### Application — Azure.Identity (.NET style)

```
Unhandled exception. Azure.Identity.AuthenticationFailedException: ManagedIdentityCredential authentication failed: 
{"error":"invalid_request","error_description":"Identity not found"}
```

### Application — DefaultAzureCredential (Python)

```
azure.core.exceptions.ClientAuthenticationError: DefaultAzureCredential failed to retrieve a token from the managed identity endpoint.
```

### Key Vault REST (application or sidecar log)

```
HTTP/1.1 403 Forbidden
Content-Type: application/json; charset=utf-8
{"error":{"code":"Forbidden","message":"Caller is not authorized to perform action on resource.\r\nIf role assignments were recently changed, please wait several minutes for role assignments to become effective."}}
```

### Microsoft Entra (AADSTS in client log)

```
AADSTS7000215: Invalid client secret is provided.
```

### Kubernetes Events (projected service account token / volume)

```
LAST SEEN   TYPE      REASON      OBJECT                          MESSAGE
3m          Warning   FailedMount pod/rag-gateway-7d9f8c6b4-xk2jq MountVolume.SetUp failed for volume "kube-api-access-xxx" : service account token volume projection failed: failed to fetch token: the server could not find the requested resource
```

### `kubectl describe sa` (workload identity annotations — excerpt)

```
Annotations:
  azure.workload.identity/client-id: 11111111-1111-1111-1111-111111111111
```

---

## Root cause analysis

### Primary causes

1. **Federated credential** `subject` does not match **namespace:serviceaccount:NAME**.
2. **User-assigned** identity not **federated** or not attached to **VMSS**/node pool as expected for **kubelet** identity patterns (validate your chosen pattern).
3. **Wrong** **tenant** / **client id** in environment variables.
4. **RBAC** on Azure resource (Key Vault access policy vs **RBAC** model confusion).

### Secondary causes

1. **Clock skew** (rare) causing token **nbf/ exp** validation issues.

---

## Troubleshooting steps

1. **ServiceAccount** annotations (Azure workload identity):

   ```bash
   kubectl get sa WORKLOAD_SA -n llm -o yaml
   ```

2. **Pod** spec: `serviceAccountName`, projected **service account token** volume (if custom).

3. **Azure**: verify **federated identity credentials** on the **App registration** / **UMI** per Microsoft docs for **AKS workload identity**.

4. **az role assignment list** for the identity against target resources.

5. **Decode** JWT **claims** (non-secret metadata only) in **staging** to verify **aud**, **iss**, **sub**.

---

## Resolution actions

### Short-term

- **Fix** federated credential **subject**; correct **client id**; grant **RBAC** role (e.g. **Key Vault Secrets User**) to the workload identity.

### Long-term

- **Eliminate** long-lived secrets in env; **GitOps** validation for required annotations; **break-glass** procedure documented.

---

## Prevention

- **Terraform/Bicep** modules that create **App + federated cred + role assignments** atomically.

---

## Operational checklist (post-incident)

- [ ] **Entra** app owners notified if credential rotation required.
- [ ] **Dashboard** on **401/403** from Azure dependencies by **client_id**.

---

## Related knowledge base files

- `aks_imagepullbackoff_or_registry_authentication_incident.md`
- `azure_openai_401_unauthorized_incident.md`
- `azure_ai_foundry_401_unauthorized_incident.md`

**RBAC / workload identity** incident for **AKS**.
