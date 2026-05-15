# AKS — HPA, ResourceQuota, or Scheduling Pressure Incident

---

## Overview

**HorizontalPodAutoscaler** scales replicas based on **metrics**. **ResourceQuota** and **LimitRange** cap namespace consumption. **Cluster** autoscaler adds nodes. Pressure appears as **Pending** pods, **HPA** unable to scale, **CPU** pegged at **HPA** target without adding replicas due to **quota**, or **latency** due to **insufficient** replicas.

---

## Purpose

- Restore **capacity** for LLM traffic spikes.
- Align **HPA metrics** with workload bottleneck (**CPU** vs **custom** RPS vs **memory**).

---

## When to use this runbook

- `kubectl get pods` shows many **Pending** with `Insufficient cpu` or `exceeded quota`.
- **HPA** shows **ScalingLimited** = true with message referencing **maxReplicas** or **quota**.

---

## Symptoms

- **Marketing** launch: **429** from upstream while **HPA** stuck.
- **Batch** job consumes entire namespace **quota**, starving **gateway**.

---

## Log samples

### Kubernetes Events (FailedScheduling — insufficient CPU)

```
LAST SEEN   TYPE      REASON             OBJECT                          MESSAGE
2m          Warning   FailedScheduling   pod/rag-gateway-7d9f8c6b4-new    0/12 nodes are available: 12 Insufficient cpu. preemption: 0/12 nodes are available: 12 No preemption victims found for incoming pod.
```

### Kubernetes Events (quota exceeded)

```
LAST SEEN   TYPE      REASON       OBJECT                              MESSAGE
1m          Warning   FailedCreate replicaset/rag-gateway-7d9f8c6b4    Error creating: pods "rag-gateway-7d9f8c6b4-zzzzz" is forbidden: exceeded quota: llm-compute, requested: limits.cpu=2, used: limits.cpu=60, limited: limits.cpu=60
```

### `kubectl describe hpa` (ScalingLimited)

```
Name:                                                    rag-gateway
Namespace:                                               llm
Metrics:                                                 ( current / target )
  resource cpu on pods  (as a percentage of request):    180% (900m) / 70%
Min replicas:                                            2
Max replicas:                                            8
Conditions:
  Type            Status  Reason            Message
  ----            ------  ------            -------
  AbleToScale     True    ReadyForNewScale  recommended size matches current size
  ScalingActive   True    ValidMetricFound  the HPA was able to successfully calculate a replica count from cpu resource utilization ...
  ScalingLimited  True    TooManyReplicas   the desired replica count is more than the maximum replica count
```

### Cluster autoscaler (max node pool — illustrative)

```
I0515 19:00:00.123456       1 static_autoscaler.go:xxx] Skipping node scale up: max node group size reached (max=10)
```

### Application (upstream 429 while underscaled)

```
2026-05-15T19:01:00Z level=WARN trace_id=mm1 pod=rag-gateway-7d9f8c6b4-xk2jq upstream=openai http_status=429 retry_after_s=2 in_flight=180
```

### Log Analytics — `KubeEvents` (FailedScheduling)

```
TimeGenerated: 2026-05-15T18:59:00Z
Namespace: llm
Type: Warning
Reason: FailedScheduling
Message: 0/12 nodes are available: 3 node(s) had taint {sku: batch}, 9 Insufficient memory.
```

---

## Root cause analysis

### Primary causes

1. **maxReplicas** too low for event.
2. **ResourceQuota** **limits.cpu** or **pods** maxed out.
3. **Cluster autoscaler** **max** node count reached or **SKU** unavailable.
4. **HPA** on **CPU** only while workload is **I/O** bound → no scale signal.

### Secondary causes

1. **PodDisruptionBudget** prevents **desired** availability during scale-up (combined with node loss).

---

## Troubleshooting steps

1. **Pending** pod reasons:

   ```bash
   kubectl describe pod POD -n llm
   ```

2. **HPA** status:

   ```bash
   kubectl get hpa -n llm
   kubectl describe hpa HPA_NAME -n llm
   ```

3. **Quota**:

   ```bash
   kubectl describe resourcequota -n llm
   ```

4. **Cluster autoscaler** logs (if enabled) in `kube-system`.

5. **Kusto** on **Container** CPU / memory if scaling decisions need validation.

---

## Resolution actions

### Short-term

- **Raise** **maxReplicas** / **quota** / **cluster max** (approved); **shift** traffic; **pause** non-critical batch jobs.

### Long-term

- **Custom metrics** (KEDA, Prometheus adapter) for **queue depth** or **RPS**; **multi** pool for **batch** vs **online**.

---

## Prevention

- **Load tests** with **quota** modeling; **forecast** events on calendar.

---

## Operational checklist (post-incident)

- [ ] **Capacity** report updated (headroom hours at peak).
- [ ] **Policy** for batch namespaces separate from **serving**.

---

## Related knowledge base files

- `aks_pod_oomkilled_or_memory_cpu_pressure_incident.md`
- `aks_node_notready_eviction_or_kubelet_incident.md`
- `aks_successful_deployment_rollout_and_pod_lifecycle_baseline.md`

**HPA / quota / scheduling** incident for **AKS**.
