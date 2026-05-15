# AKS — PVC, PersistentVolume, or Volume Mount Failure Incident

---

## Overview

Stateful **RAG** components (vector DB files, **local** caches, **SQLite**, **HuggingFace** model cache on disk) may use **PersistentVolumeClaims**. Failures include **Pending** PVCs, **AttachVolume** timeouts, **wrong** **storage class**, **AZ** mismatch, or **read-only** root filesystem blocking **emptyDir** expectations.

---

## Purpose

- Restore **durable** storage for pods that require it.
- Avoid **silent** degradation when apps fall back to **ephemeral** paths.

---

## When to use this runbook

- Pods **ContainerCreating** long duration; events mention **FailedMount**, **volume attachment**.
- **StatefulSet** replicas **0/1** with PVC **Pending**.

---

## Symptoms

- **Intermittent** data loss on restart (if PVC not actually bound but app assumed it was).
- **Performance** cliff when **disk** tier wrong for random I/O.

---

## Log samples

### `kubectl get pvc` (Pending)

```
NAME           STATUS    VOLUME   CAPACITY   ACCESS MODES   STORAGECLASS   AGE
rag-data-pvc   Pending                                      managed-premium  25m
```

### Kubernetes Events (attach / mount failures)

```
LAST SEEN   TYPE      REASON              OBJECT                             MESSAGE
10m         Warning   FailedAttachVolume  pod/vector-sidecar-0               AttachVolume.Attach failed for volume "pvc-aaa-bbb-ccc" : timed out waiting for the condition
5m          Warning   FailedMount         pod/vector-sidecar-0               MountVolume.SetUp failed for volume "pvc-aaa-bbb-ccc" : rpc error: code = Internal desc = volume not found
```

### CSI driver (Azure disk — illustrative)

```
E0515 18:20:10.123456    9102 utils.go:xxx] GRPC error: rpc error: code = NotFound desc = Volume not found, disk with URI /subscriptions/.../disks/pvc-xxx-xxx not found
```

### `kubectl describe pvc`

```
Events:
  Type     Reason              Age   From                         Message
  ----     ------              ----  ----                         -------
  Warning  ProvisioningFailed  5m    persistentvolume-controller  failed to provision volume with StorageClass "managed-premium": rpc error: code = OutOfRange desc = disk size GB (4) smaller than minimum supported size ...
```

### Application container (missing data dir at start)

```
2026-05-15T18:25:00Z FATAL data_dir=/data/chunks not mounted or empty; refusing to start
```

---

## Root cause analysis

### Primary causes

1. **StorageClass** **provisioner** misconfigured; **quota** exhausted in subscription/region.
2. **Zonal** disk vs pod **zone** mismatch after **reschedule**.
3. **CSI** driver unhealthy on node.
4. **File share** credentials wrong for **Azure Files** CSI.

### Secondary causes

1. **RWO** volume still attached to **old** node after **unclean** termination.

---

## Troubleshooting steps

1. **PVC/PV** status:

   ```bash
   kubectl get pvc,pv -n llm
   kubectl describe pvc PVC_NAME -n llm
   ```

2. **StorageClass**:

   ```bash
   kubectl get storageclass
   ```

3. **Azure**: disk **state**, **SKU**, **zone** in portal or CLI.

4. **Node** where pod scheduled vs **volume** zone.

5. **CSI** pods in `kube-system`:

   ```bash
   kubectl get pods -n kube-system | grep csi
   ```

---

## Resolution actions

### Short-term

- **Fix** **StorageClass** / **parameters**; **delete** stuck **VolumeAttachment** per Azure support guidance; **reschedule** pod to correct zone.

### Long-term

- **Topology-aware** scheduling; **Velero** backups for stateful data; prefer **managed** vector stores when possible.

---

## Prevention

- **Alerts** on **PVC Pending** > N minutes; **non-prod** clusters test **same** storage class as prod.

---

## Operational checklist (post-incident)

- [ ] **Data** integrity checks after remount.
- [ ] **Runbook** for **zonal** outage + **PV** failover if architecture supports.

---

## Related knowledge base files

- `aks_node_notready_eviction_or_kubelet_incident.md`
- `vector_search_disk_or_memory_pressure_incident.md`

**PVC / volume** incident for **AKS**.
