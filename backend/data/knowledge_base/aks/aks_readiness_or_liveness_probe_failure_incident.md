# AKS — Readiness or Liveness Probe Failure Incident

---

## Overview

**Readiness** probes control whether a pod receives **Service** endpoints traffic. **Liveness** probes restart containers believed **dead**. Misconfigured probes cause **flapping**, **503** during rollouts, or **CrashLoop** when liveness kills a **slow-starting** LLM service that is still loading models or warming caches.

---

## Purpose

- Restore **traffic** to healthy replicas.
- Align probes with **real** application readiness (dependencies, model handles).

---

## When to use this runbook

- Pods **Running** but **not Ready** (`0/1`) sustained.
- **Events** show `Readiness probe failed` or `Liveness probe failed`.
- **Rollouts** never complete with **Available** stuck below desired.

---

## Symptoms

- **Ingress** health checks pass but **application** readiness fails (split-brain routing if misaligned).
- **Intermittent** restarts every **N** seconds matching **periodSeconds**.

---

## Log samples

### Kubernetes Events (readiness / liveness)

```
LAST SEEN   TYPE      REASON    OBJECT                          MESSAGE
30s         Warning   Unhealthy pod/rag-gateway-7d9f8c6b4-xk2jq Readiness probe failed: Get "http://10.244.2.18:8080/ready": context deadline exceeded (Client.Timeout exceeded while awaiting headers)
15s         Warning   Unhealthy pod/rag-gateway-7d9f8c6b4-xk2jq Liveness probe failed: HTTP probe failed with statuscode: 503
10s         Normal    Killing   pod/rag-gateway-7d9f8c6b4-xk2jq Container app failed liveness probe, will be restarted
```

### Application container (dependency timeout on ready handler)

```
2026-05-15T14:00:00.000Z level=WARN trace_id=7a1c2b3d probe=ready vector_search_host=my-search.search.windows.net err="context deadline exceeded" timeout_ms=2000
2026-05-15T14:00:02.500Z level=INFO trace_id=7a1c2b3d probe=live http_status=200
```

### `kubectl describe pod` (Conditions)

```
Conditions:
  Type                        Status
  PodReadyToStartContainers   True
  Initialized                 True
  Ready                       False
  ContainersReady             False
  PodScheduled                True
```

### Ingress / sidecar (optional — upstream health check failing)

```
2026/05/15 14:00:05 [error] 12#12: *8842 upstream timed out (110: Operation timed out) while connecting to upstream, client: 203.0.113.10, server: api.example.com, upstream: "10.244.2.18:8080"
```

---

## Root cause analysis

### Primary causes

1. **Probe path** wrong or returns **503** when optional dependency down (should readiness be **degraded** vs **hard fail**?).
2. **Timeout** too short for cold start (JVM, large model load).
3. **Probe** hits **HTTP** but app only listens **HTTPS** (or wrong port).
4. **Exec** probe too heavy (fork storm).

### Secondary causes

1. **NetworkPolicy** blocks kubelet to pod on probe port (less common; validate CNI).
2. **High** load causes **readiness** handler to time out—**circuit** needed in handler.

---

## Troubleshooting steps

1. **Exec** into pod (if allowed) or **port-forward** and **curl** probe URL:

   ```bash
   kubectl port-forward pod/POD 8080:8080 -n llm
   curl -sv http://127.0.0.1:8080/ready
   ```

2. **Compare** probe spec:

   ```bash
   kubectl get deploy rag-gateway -n llm -o yaml | sed -n '/livenessProbe:/,/readinessProbe:/p'
   ```

3. **Logs** around probe times for **timeout** or **dependency** errors.

4. **Temporarily** widen **timeoutSeconds** / **failureThreshold** in **staging** only—not a substitute for fixing **blocking** calls.

5. **Kusto** on app logs filtered by `readiness` / `probe` keywords.

---

## Resolution actions

### Short-term

- Fix **handler** to return **200** when minimally viable; move heavy checks to **startupProbe**.
- Add **startupProbe** with generous `failureThreshold` for LLM cold start; keep **liveness** conservative.

### Long-term

- **SLI** on readiness failures; **synthetic** internal checks separate from kube probe path if needed.

---

## Prevention

- **Contract** for `/health` vs `/ready` semantics documented per service.
- **Load test** deploys with probes enabled.

---

## Operational checklist (post-incident)

- [ ] **Probe** JSON reviewed in PR template for any new workload.
- [ ] **Dashboard** for readiness failures by deployment.

---

## Related knowledge base files

- `aks_pod_crashloopbackoff_or_container_exit_incident.md`
- `aks_successful_deployment_rollout_and_pod_lifecycle_baseline.md`
- `aks_dns_coredns_or_in_cluster_service_discovery_failure_incident.md`

**Probe failure** incident for **AKS**.
