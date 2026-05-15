# AKS — Kubernetes API Server Errors, Throttling, or Client Misuse Incident

---

## Overview

Clients ( **`kubectl`**, **controllers**, **CI**, **operators** ) call the **Kubernetes API**. **429 Too Many Requests** indicates **API server priority and fairness** or **client burst** throttling. **5xx** or **timeouts** suggest **control plane** strain, **regional** incidents, or **network** to the **API server** endpoint. **Watches** that churn excessively can amplify load.

---

## Purpose

- Reduce **thundering herd** on API during incidents (when everyone runs `kubectl get pods --all-namespaces` in loops).
- Escalate to **Azure** when **control plane** health is suspect.

---

## When to use this runbook

- `kubectl` returns **429**, **504**, or **connection reset** talking to **API server** (not application).
- **Controllers** log **client rate limiter** messages; **Argo CD** / **Flux** flapping.

---

## Symptoms

- **GitOps** sync failures across **many** clusters simultaneously (regional).
- **Helm** upgrades **timeout** at **Kubernetes** resource apply stage.

---

## Log samples

### kubectl (429 Too Many Requests)

```
Error from server (TooManyRequests): the server has received too many requests and has asked us to try again later (get pods)
```

### kubectl (TLS / connection to API server)

```
Unable to connect to the server: dial tcp: lookup abcdef.hcp.eastus.azmk8s.io: no such host
Unable to connect to the server: net/http: TLS handshake timeout
```

### client-go / controller (client-side throttling)

```
I0515 21:00:00.123456       1 request.go:xxx] Waited for 1.202s due to client-side throttling, not priority and fairness, request: GET:https://10.0.0.1:443/api/v1/namespaces/llm/configmaps?labelSelector=...
```

### Argo CD application controller (sync failure — API pressure)

```
time="2026-05-15T21:05:00Z" level=error msg="failed to get resource: the server is currently unable to handle the request (get deployments.apps)" application=rag-gateway
```

### kube-apiserver audit (JSON — if exported to Log Analytics; redacted)

```json
{
  "level": "RequestResponse",
  "auditID": "12ab34cd-56ef-78-90ab-cdef12345678",
  "verb": "list",
  "user": {"username": "system:serviceaccount:argocd:argocd-application-controller"},
  "objectRef": {"resource": "pods", "namespace": "llm"},
  "responseStatus": {"code": 429}
}
```

### Log Analytics — `AzureDiagnostics` or audit table (illustrative)

```
TimeGenerated: 2026-05-15T21:04:30Z
Category: kube-audit-admin
OperationName: Microsoft.ContainerService/managedClusters/diagnosticLogs/Write
ResultDescription: ... "responseStatus":{"code":429} ...
```

---

## Root cause analysis

### Primary causes

1. **Runaway controller** or **watcher** bug listing resources in a tight loop.
2. **Many** operators upgraded same hour causing **LIST** storms.
3. **Azure** control plane incident (check **Azure Status** / **Service Health**).

### Secondary causes

1. **Admission webhooks** timing out causing **retries** that amplify traffic.

---

## Troubleshooting steps

1. **Identify** which **user agent** or **controller** spikes (audit logs if enabled to Log Analytics).

2. **Reduce** automation frequency; **fix** buggy scripts using `kubectl get` in **while true**.

3. **Azure CLI** for AKS diagnostics:

   ```bash
   az aks show -n CLUSTER -g RG -o table
   ```

4. **Kusto** on **kube-audit** (if exported) — aggregate by **userAgent**, **verb**, **responseStatus**.

5. **Priority and fairness** configuration (advanced) — involve platform team.

---

## Resolution actions

### Short-term

- **Pause** non-critical controllers; **backoff** CI; open **Azure** ticket if provider-side.

### Long-term

- **Inform** client defaults; **cache** listers in controllers; **shard** large **informers**.

---

## Prevention

- **Rate limits** in internal tools; **education** for on-call (avoid tight `watch` loops).

---

## Operational checklist (post-incident)

- [ ] **Top noisy** user agents from audit attached to ticket.
- [ ] **Runbook** for “API 429” in war room comms template.

---

## Related knowledge base files

- `aks_healthy_cluster_and_application_logs_baseline.md`
- `aks_node_notready_eviction_or_kubelet_incident.md`

**API server / throttling** incident for **AKS**.
