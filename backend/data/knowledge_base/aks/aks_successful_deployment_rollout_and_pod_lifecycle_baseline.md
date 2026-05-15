# AKS — Successful Deployment Rollout and Pod Lifecycle Baseline

---

## Overview

A **healthy rollout** on AKS means **ReplicaSets** progress cleanly, **pods** reach **Running** with passing **readiness**, **old** ReplicaSets scale down, and **traffic** shifts without a sustained **5xx** spike on **ingress** or **Service** probes. This baseline complements **`aks_healthy_cluster_and_application_logs_baseline.md`** by focusing on **workload lifecycle** signals rather than raw log volume.

---

## Purpose

- Recognize **normal** `kubectl rollout status` and event patterns during deploys.
- Distinguish **platform** scheduling issues from **application** startup bugs.
- Give **SRE** a checklist for “green” after Helm/Kustomize apply.

---

## When to use this baseline

- After **`kubectl apply`** / **GitOps** sync for LLM services.
- When investigating whether a spike in **latency** is a **new pod cold start** vs dependency regression.

---

## Healthy rollout indicators

- `kubectl rollout status deploy/NAME -n NAMESPACE` completes with **successfully rolled out**.
- **maxUnavailable** / **maxSurge** strategy respected; no long period with **available < 1** for single-replica critical paths (unless approved).
- **Readiness** gates traffic only when app is actually ready (not only when process listens).
- **PodDisruptionBudgets** (if defined) not violated during voluntary disruptions.

---

## Representative healthy `kubectl get pods` excerpt

```
NAME                             READY   STATUS    RESTARTS   AGE
rag-gateway-7d9f8c6b4-xk2jq      1/1     Running   0          3h
rag-gateway-7d9f8c6b4-mn4pl      1/1     Running   0          3h
embed-worker-5c9d7f8g-hjqw1      1/1     Running   0          1d
```

During a rolling update you may briefly see **extra** pods; **READY** should trend to **desired** without stuck **Terminating**.

---

## Log samples

### `kubectl rollout status` (CLI — success)

```
Waiting for deployment "rag-gateway" rollout to finish: 1 out of 2 new replicas have been updated...
Waiting for deployment "rag-gateway" rollout to finish: 1 old replicas are pending termination...
Waiting for deployment "rag-gateway" rollout to finish: 1 old replicas are pending termination...
deployment "rag-gateway" successfully rolled out
```

### Kubernetes Events — Deployment / ReplicaSet progression

```
LAST SEEN   TYPE     REASON              OBJECT                              MESSAGE
3m          Normal   ScalingReplicaSet   deployment/rag-gateway              Scaled up replica set rag-gateway-5f7b9c8d4 from 1 to 2
2m          Normal   SuccessfulCreate    replicaset/rag-gateway-5f7b9c8d4    Created pod: rag-gateway-5f7b9c8d4-abcde
90s         Normal   ScalingReplicaSet   deployment/rag-gateway              Scaled down replica set rag-gateway-7d9f8c6b4 from 2 to 1
60s         Normal   ScalingReplicaSet   deployment/rag-gateway              Scaled down replica set rag-gateway-7d9f8c6b4 from 1 to 0
```

### Application startup (readiness path)

```
2026-05-15T11:04:55Z level=INFO event=boot listen=:8080 version=1.4.3 commit=sha9f2a1c
2026-05-15T11:05:00Z level=INFO event=startup_complete listen=:8080 readiness=true cache_warm_ms=4200
2026-05-15T11:05:01Z level=INFO trace_id=- probe=ready http_status=200 dependency=vector_search ok=true
```

### GitOps (Argo CD — illustrative sync success)

```
time="2026-05-15T11:06:00Z" level=info msg="sync/apply complete" application=rag-gateway syncId=00001-xYz revision=sha9f2a1c phase=Succeeded
```

---

## Metrics baseline table

| Signal | Healthy pattern |
|--------|-------------------|
| Deployment generation | Single active change; no stuck generations |
| ReplicaSet count per deploy | Old RS scaled to 0 after success |
| Time to ready (new pod) | Within SLO (define per app, e.g. under 90s) |
| Readiness probe success rate | 100% once pod marked Ready |

---

## Troubleshooting usage (rollout-specific)

1. `kubectl rollout history deploy/NAME -n NS` — identify **bad** revision.
2. `kubectl get rs -n NS -l app=rag-gateway` — confirm **replica** counts.
3. `kubectl describe deploy/NAME -n NS` — **conditions**, **progressing**, **available**.

---

## Root cause analysis (when rollout deviates from baseline)

### Primary causes

1. **Readiness** too strict (waits for cache warm that never completes).
2. **Liveness** kills pod during slow cold start.
3. **Resource** requests too high → **Pending** pods.
4. **Image** tag typo or **pull** policy blocking start.

---

## Resolution actions (brief — see dedicated incidents)

### Short-term

- **Pause** rollout: `kubectl rollout pause deploy/NAME -n NS`; fix probe or image; **resume**.

### Long-term

- **Blue/green** or **canary** with **Gateway API** / **service mesh** for LLM routes.

---

## Prevention

- **Progress deadlines** on Deployments; automated **smoke** after sync.
- **PreStop** hooks for graceful drain of long-lived connections (streaming).

---

## Operational checklist

- [ ] **Rollback** command documented: `kubectl rollout undo deploy/NAME -n NS`.
- [ ] **Revision** annotations for build id in pod template.
- [ ] PDB reviewed before node maintenance.

---

## Related knowledge base files

- `aks_healthy_cluster_and_application_logs_baseline.md`
- `aks_readiness_or_liveness_probe_failure_incident.md`
- `aks_pod_crashloopbackoff_or_container_exit_incident.md`

**Successful rollout baseline** for **AKS**.
