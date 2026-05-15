# AKS — Node NotReady, Eviction, or Kubelet Pressure Incident

---

## Overview

**Nodes** transition to **NotReady** when **kubelet** stops posting status, **network** partition occurs, **disk** pressure triggers **eviction**, or **runtime** fails. **Pods** may be **evicted**, **rescheduled**, or **stuck Terminating**. LLM traffic may **fail** if **PDBs** block drain or **local** storage was used.

---

## Purpose

- Restore **schedulable capacity** and **stable** node pool.
- Protect **stateful** or **single-replica** critical paths during recovery.

---

## When to use this runbook

- `kubectl get nodes` shows **NotReady** or **SchedulingDisabled**.
- **KubeEvents** show `NodeNotReady`, `Evicted`, `FreeDiskSpaceFailed`.

---

## Symptoms

- **Sudden** pod **rescheduling** storm; **latency** spikes on **new** nodes during image pull.
- **DiskPressure** / **MemoryPressure** / **PIDPressure** in node conditions.

---

## Log samples

### `kubectl get nodes`

```
NAME                                STATUS     ROLES    AGE   VERSION
aks-nodepool1-12345678-vmss00000a   NotReady   <none>   45d   v1.29.7
```

### `kubectl describe node` (Conditions excerpt)

```
Conditions:
  Type             Status  Reason                       Message
  ----             ------  ------                       -------
  Ready            False   KubeletNotReady              container runtime is down
  MemoryPressure   False   KubeletHasSufficientMemory   kubelet has sufficient memory available
  DiskPressure     True    KubeletHasDiskPressure       kubelet has disk pressure
  PIDPressure      False   KubeletHasSufficientPID      kubelet has sufficient PID available
```

### Kubernetes Events (eviction)

```
LAST SEEN   TYPE      REASON   OBJECT                          MESSAGE
2m          Warning   Evicted  pod/batch-indexer-66b8c9d-klmnp The node was low on resource: ephemeral-storage. Threshold quantity: 250Mi, available: 120Mi.
```

### kubelet (disk / eviction — illustrative)

```
E0515 15:10:22.123456    5521 kubelet_volumes.go:xxx] Failed to create pod sandbox: rpc error: code = Unknown desc = failed to start sandbox container: failed to create containerd task: failed to start shim: mkdir /var/lib/... no space left on device
```

### Application container (SIGTERM during drain)

```
2026-05-15T15:12:00Z level=INFO event=shutdown reason=SIGTERM drain_timeout_s=30
2026-05-15T15:12:28Z level=WARN event=inflight_requests count=3
```

---

## Root cause analysis

### Primary causes

1. **Kubelet** / **container runtime** crash or version skew after upgrade.
2. **Disk** full on OS disk (**container logs**, **images**, **emptyDir** explosion).
3. **Network** failure between node and **API server**.
4. **Cloud** provider **maintenance** or **VM** fault.

### Secondary causes

1. **Too many** pods per node (capacity).
2. **Buggy** CNI plugin upgrade.

---

## Troubleshooting steps

1. **Node list and conditions**:

   ```bash
   kubectl get nodes -o wide
   kubectl describe node NODE
   ```

2. **Pods on bad node**:

   ```bash
   kubectl get pods -A -o wide --field-selector spec.nodeName=NODE
   ```

3. **Azure**: **VMSS** instance view, **serial console** (per org policy), **AKS** diagnostics.

4. **Cordon / drain** (if node is bad and replacement expected):

   ```bash
   kubectl cordon NODE
   kubectl drain NODE --ignore-daemonsets --delete-emptydir-data
   ```

5. **Kusto** (insights)

   ```kusto
   KubeNodeInventory
   | where TimeGenerated > ago(2h)
   | summarize arg_max(TimeGenerated, *) by Computer
   | project Computer, Status
   ```

---

## Resolution actions

### Short-term

- **Replace** faulty node (scale node pool, delete VMSS instance per Azure guidance); **free disk** (prune images, log rotation); **fix** network.

### Long-term

- **Separate** system vs workload pools; **ephemeral** OS tuning; **log** shipping off node; **alerts** on disk and **NotReady** duration.

---

## Prevention

- **PodDisruptionBudgets** for HA services; **multiple** zones if SLA requires.

---

## Operational checklist (post-incident)

- [ ] **RCA**: provider fault vs cluster misconfig.
- [ ] **Runbook** for **drain** order (dependencies first).

---

## Related knowledge base files

- `aks_pod_oomkilled_or_memory_cpu_pressure_incident.md`
- `aks_network_policy_or_cni_connectivity_incident.md`
- `aks_hpa_or_quota_scheduling_pressure_incident.md`

**Node / kubelet / eviction** incident for **AKS**.
