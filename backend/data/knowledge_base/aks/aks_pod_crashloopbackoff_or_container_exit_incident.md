# AKS — Pod CrashLoopBackOff or Container Exit Incident

---

## Overview

**CrashLoopBackOff** means Kubernetes repeatedly starts a container, it **exits** non-zero or is killed, and the **back-off** timer increases between restarts. For **LLM gateways** and **RAG** services this is a **high-severity** availability incident: **ingress** may return **502/503** or **timeouts** while **some** replicas remain healthy.

---

## Purpose

- Stabilize **workload** availability quickly.
- Capture **exit codes** and **last logs** for **RCA** (config, secrets, dependency, code).

---

## When to use this runbook

- `kubectl get pods` shows **CrashLoopBackOff** or **Error** with **restarts** climbing.
- **HPA** cannot reach desired replicas because new pods never become **Ready**.

---

## Symptoms

- **Intermittent** 502 from ingress when only a subset of pods is crashing.
- **Sudden** onset after **config** change, **secret** rotation, or **image** update.
- **Events** show `Back-off restarting failed container`.

---

## Log samples

### `kubectl get pods` (CrashLoopBackOff)

```
NAME                            READY   STATUS             RESTARTS      AGE
rag-gateway-7d9f8c6b4-badpod    0/1     CrashLoopBackOff   18 (5m ago)   42m
```

### Kubernetes Events

```
LAST SEEN   TYPE      REASON    OBJECT                          MESSAGE
5m          Warning   BackOff   pod/rag-gateway-7d9f8c6b4-badpod  Back-off restarting failed container app in pod rag-gateway-7d9f8c6b4-badpod_llm(abc-123)
2m          Normal    Pulled    pod/rag-gateway-7d9f8c6b4-badpod  Container image "myregistry.azurecr.io/rag-gateway:1.5.0" already present on machine
2m          Normal    Created   pod/rag-gateway-7d9f8c6b4-badpod  Created container: app
2m          Normal    Started   pod/rag-gateway-7d9f8c6b4-badpod  Started container app
```

### Container log — current instance (`kubectl logs`)

```
2026-05-15T12:00:00.100Z FATAL config: required env var AZURE_OPENAI_ENDPOINT is not set
```

### Container log — previous instance (`kubectl logs --previous`)

```
2026-05-15T11:59:58.050Z INFO  boot version=1.5.0
2026-05-15T11:59:59.200Z ERROR dial tcp 10.0.4.15:443: connect: connection refused
```

### `kubectl describe pod` (Last State excerpt)

```
State:          Waiting
  Reason:       CrashLoopBackOff
Last State:     Terminated
  Reason:       Error
  Exit Code:    1
  Started:      Mon, 15 May 2026 11:59:00 +0000
  Finished:     Mon, 15 May 2026 11:59:01 +0000
```

---

## Root cause analysis

### Primary causes

1. **Missing** or **invalid** environment variables / **mounted secrets** (API keys, endpoints).
2. **Dependency** unreachable at startup (strict fail-fast).
3. **Panic** or **fatal** in application after bad config merge.
4. **Wrong** architecture image (for example **arm64** pull on **amd64** pool) causing immediate exit on some clusters.

### Secondary / contributing causes

1. **Liveness** probe too aggressive combined with slow start (see probe runbook).
2. **OOM** masked as exit **137** — check **previous** logs and `describe pod` **Last State**.

---

## Troubleshooting steps

1. **Identify** failing container and restart count:

   ```bash
   kubectl get pods -n llm -o wide
   kubectl describe pod POD -n llm
   ```

2. **Logs** from current and **previous** instance:

   ```bash
   kubectl logs POD -n llm --tail=300 --timestamps
   kubectl logs POD -n llm --previous --tail=500 --timestamps
   ```

3. **Exit code** from `describe`: `Exit Code`, `Reason`, `OOMKilled`.

4. **Compare** last **good** deployment revision:

   ```bash
   kubectl rollout history deploy/rag-gateway -n llm
   ```

5. **Kusto** (if logs to Log Analytics)

   ```kusto
   ContainerLogV2
   | where TimeGenerated > ago(2h)
   | where PodName == "rag-gateway-REPLACE"
   | project TimeGenerated, LogMessage
   | order by TimeGenerated desc
   ```

6. **Rollback** if change-induced and stable revision known:

   ```bash
   kubectl rollout undo deploy/rag-gateway -n llm
   ```

---

## Resolution actions

### Short-term

- Fix **env** / **secret** / **ConfigMap** reference; restore **dependency** connectivity; **rollback** image if broken build.

### Long-term

- **Startup probes** for slow dependencies; **feature flags** instead of hard crash on optional deps; **readiness** that reflects **actual** ability to serve traffic.

---

## Prevention

- **CI** integration tests with same **env** shape as production.
- **Helm** schema validation; **pre-sync** hooks that fail closed.

---

## Operational checklist (post-incident)

- [ ] **Root exit code** documented in incident ticket.
- [ ] **Dashboard** panel for restart rate per deployment.
- [ ] **Runbook** link added to on-call index if new failure mode.

---

## Related knowledge base files

- `aks_pod_oomkilled_or_memory_cpu_pressure_incident.md`
- `aks_readiness_or_liveness_probe_failure_incident.md`
- `aks_imagepullbackoff_or_registry_authentication_incident.md`
- `aks_healthy_cluster_and_application_logs_baseline.md`

**CrashLoopBackOff / container exit** incident for **AKS**.
