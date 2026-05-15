# AKS — Pod OOMKilled or Memory and CPU Pressure Incident

---

## Overview

**OOMKilled** (`Exit Code 137`, `Reason: OOMKilled`) occurs when a container exceeds its **memory limit** and the kernel **terminates** the cgroup. **CPU throttling** (hitting **CPU limit**) causes **latency** growth and **timeouts** without necessarily killing the pod. LLM workloads are sensitive: **large** contexts, **embedding** batches, and **JSON** buffering can spike **RSS** quickly.

---

## Purpose

- Restore **SLO** by right-sizing or relieving pressure.
- Separate **true OOM** from **CrashLoop** due to application logic.

---

## When to use this runbook

- `kubectl describe pod` shows **OOMKilled** in **Last State**.
- **p95** latency correlates with **CPUThrottlingPeriods** or memory **working set** near limit on **metrics** dashboards.

---

## Symptoms

- Pods **restart** on predictable traffic (large prompts, batch embed jobs).
- **Node** memory pressure leading to **eviction** of **BestEffort** pods (different failure mode—also investigate).

---

## Log samples

### `kubectl describe pod` (OOMKilled)

```
Containers:
  app:
    Limits:
      memory:  1536Mi
    Last State:     Terminated
      Reason:       OOMKilled
      Exit Code:    137
      Started:      Mon, 15 May 2026 13:09:50 +0000
      Finished:     Mon, 15 May 2026 13:10:02 +0000
```

### Kubernetes Events

```
LAST SEEN   TYPE      REASON      OBJECT                          MESSAGE
3m          Warning   OOMKilling  node/aks-nodepool1-...-vmss0000a Memory cgroup out of memory: Kill process 88234 (java) score 999 or sacrifice child
1m          Normal    Killing     pod/embed-worker-5c9d7f8g-zzzzz Stopping container app
```

### Application container (pre-OOM warnings)

```
2026-05-15T13:09:55Z WARN  heap_used_mb=1720 memory_limit_mb=1536 gc=young duration_ms=890
2026-05-15T13:10:00Z WARN  embedding_batch size=512 rss_mb=1480
```

### Application container (Node.js / V8 style)

```
FATAL ERROR: Reached heap limit Allocation failed - JavaScript heap out of memory
```

### `kubectl top pod` (illustrative)

```
NAME                          CPU(cores)   MEMORY(bytes)
rag-gateway-7d9f8c6b4-xk2jq   850m         1488Mi
```

### Log Analytics — `ContainerLogV2` (OOM-adjacent)

```
TimeGenerated: 2026-05-15T13:09:59Z
PodName: embed-worker-5c9d7f8g-zzzzz
LogMessage: java.lang.OutOfMemoryError: Java heap space
LogLevel: error
```

---

## Root cause analysis

### Primary causes

1. **Memory limit** set below **peak RSS** for worst-case request (RAG with many chunks).
2. **Memory leak** or **unbounded** cache growth in gateway.
3. **Batch** workers processing **too large** a batch per pod.
4. **CPU limit** too low → throttling → request piles up → memory grows (coupled failure).

### Secondary causes

1. **JVM** / runtime heap not aligned with cgroup-aware settings.
2. **Sidecar** memory not accounted for in **pod** total limits.

---

## Troubleshooting steps

1. **Confirm** OOM vs other kills:

   ```bash
   kubectl describe pod POD -n llm | sed -n '/Containers:/,/Conditions:/p'
   ```

2. **Metrics**: container **memory working set** vs **limit**; **throttling** if CPU limited.

3. **Top** / profiling (approved process): heap dump or **continuous profiler** for leak evidence.

4. **Node** pressure:

   ```bash
   kubectl describe node NODE | sed -n '/Conditions:/,/Addresses:/p'
   ```

5. **Kusto** (Container Insights examples)

   ```kusto
   Perf
   | where TimeGenerated > ago(6h)
   | where ObjectName == "K8SContainer"
   | where InstanceName contains "rag-gateway"
   | summarize avg(CounterValue) by bin(TimeGenerated, 5m), CounterName
   ```

6. **HPA**: if scaling on **CPU** only, memory-bound workloads may **never** scale appropriately—consider **custom** or **memory** metrics if supported.

---

## Resolution actions

### Short-term

- **Raise** memory limit (with capacity check); **reduce** batch size / max RAG chunks; **scale out** replicas to spread load.

### Long-term

- **Load test** with production-shaped payloads; **streaming** responses to avoid buffering full completions; **right-size** requests/limits via historical **p99**.

---

## Prevention

- **Alerts** on **restart count**, **OOM** events, and **memory** % of limit.
- **ResourceQuota** / **LimitRange** tuned to catch **missing** limits in non-prod first.

---

## Operational checklist (post-incident)

- [ ] **Grafana** / Azure workbooks updated with limit lines.
- [ ] **Runbook** for “large context” abuse or misconfigured client.
- [ ] **Change** ticket for limit adjustments linked to cost review.

---

## Related knowledge base files

- `aks_pod_crashloopbackoff_or_container_exit_incident.md`
- `aks_hpa_or_quota_scheduling_pressure_incident.md`
- `aks_node_notready_eviction_or_kubelet_incident.md`
- `vector_search_disk_or_memory_pressure_incident.md`

**OOM / CPU pressure** incident for **AKS**.
