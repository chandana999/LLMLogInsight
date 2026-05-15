# AKS — ImagePullBackOff or Registry Authentication Incident

---

## Overview

**ImagePullBackOff** / **ErrImagePull** means the kubelet cannot **pull** the container image: wrong **tag**, **ACR** firewall / **private endpoint** routing, **expired** token, missing **imagePullSecrets**, or **RBAC** on registry. Deployments stall; **rollouts** never complete.

---

## Purpose

- Restore **image pull** path quickly.
- Document **identity** pattern (ACR attached to AKS vs **SP** secret vs **workload identity**).

---

## When to use this runbook

- `kubectl get pods` shows **ImagePullBackOff** or **ErrImagePull**.
- Events mention `Failed to pull image`, `401 Unauthorized`, `manifest unknown`.

---

## Symptoms

- **New** pods after image bump never become **Ready**; old pods keep running (if rolling strategy allows).
- **CI** pushed image to wrong **registry** or **repository** name.

---

## Log samples

### `kubectl get pods` (ImagePullBackOff / ErrImagePull)

```
NAME                            READY   STATUS             RESTARTS   AGE
rag-gateway-7d9f8c6b4-badimg   0/1     ImagePullBackOff   0          6m
```

### Kubernetes Events

```
LAST SEEN   TYPE      REASON      OBJECT                          MESSAGE
5m          Warning   Failed      pod/rag-gateway-7d9f8c6b4-badimg  Failed to pull image "myregistry.azurecr.io/rag-gateway:1.5.99": rpc error: code = NotFound desc = failed to pull and unpack image ... not found
```

```
LAST SEEN   TYPE      REASON      OBJECT                          MESSAGE
2m          Warning   Failed      pod/rag-gateway-7d9f8c6b4-badimg  Failed to pull image "myregistry.azurecr.io/rag-gateway:1.5.0": failed to pull and unpack image ... 401 Unauthorized
```

### `kubectl describe pod` (Events tail — ACR auth)

```
Events:
  Type     Reason     Age   From               Message
  ----     ------     ----  ----               -------
  Warning  Failed     2m    kubelet            Failed to pull image "myregistry.azurecr.io/rag-gateway:1.5.0": failed to authorize: failed to fetch oauth token: unexpected status: 401 Unauthorized
```

### kubelet / cri (registry response — illustrative)

```
E0515 14:22:10.123456    8821 remote_image.go:xxx] PullImage "myregistry.azurecr.io/rag-gateway:1.5.0" failed: rpc error: code = Unknown desc = Error response from daemon: manifest for myregistry.azurecr.io/rag-gateway:1.5.0 not found: manifest unknown
```

---

## Root cause analysis

### Primary causes

1. **Typo** in image name or **tag** not pushed.
2. **ACR** requires auth; kubelet has no **AcrPull** on managed identity or no **dockerconfigjson** secret.
3. **Network**: private ACR without **DNS** / **Private Endpoint** routing from node subnet.
4. **Geo-replication** lag (less common for same-tag overwrite policies).

### Secondary causes

1. **ImagePullPolicy** `Never` mis-set.
2. **Rate limit** from public Docker Hub for unauthenticated pulls.

---

## Troubleshooting steps

1. **Describe pod** for exact pull error:

   ```bash
   kubectl describe pod POD -n llm
   ```

2. **Verify** image exists (from jump host or pipeline):

   ```bash
   az acr repository show-tags --name myregistry --repository rag-gateway -o table
   ```

3. **Attach ACR** to cluster (Azure pattern):

   ```bash
   az aks update -n CLUSTER -g RG --attach-acr ACR_RESOURCE_ID
   ```

4. Check **imagePullSecrets** on **ServiceAccount** vs **Pod** spec.

5. For **private** ACR: validate **private link**, **DNS zone**, and **subnet** delegation if used.

---

## Resolution actions

### Short-term

- **Push** correct tag; fix **ACR** auth; add **AcrPull** role to kubelet identity; fix **firewall** / **Private Endpoint**.

### Long-term

- **OIDC workload identity** or **attached ACR** as standard; **no** long-lived docker secrets in Git.

---

## Prevention

- **Immutable** image tags per release; CI verifies **digest** exists before deploy.
- **Alert** on `ErrImagePull` in **KubeEvents**.

---

## Operational checklist (post-incident)

- [ ] **Registry** path documented in service catalog.
- [ ] **Break-glass** pull secret procedure if identity provider down.

---

## Related knowledge base files

- `aks_rbac_serviceaccount_workload_identity_or_federated_credential_incident.md`
- `aks_pod_crashloopbackoff_or_container_exit_incident.md`
- `aks_successful_deployment_rollout_and_pod_lifecycle_baseline.md`

**Image pull / registry auth** incident for **AKS**.
