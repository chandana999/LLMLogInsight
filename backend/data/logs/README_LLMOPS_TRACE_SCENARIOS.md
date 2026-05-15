# LLMops end-to-end trace correlation

## Log files for an LLM application (preferred)

Use **service-shaped** filenames under each scenario folder. `log_loading.load_logs()` (used by `run.py`) maps them into LangGraph state keys **`apim_log`**, **`aks_log`**, **`dependency_log`** (merged Foundry + vector + backing + legacy `db.log`), and **`cache_log`**:

| Create this file | Meaning | Fed into graph state as |
|------------------|---------|---------------------------|
| **`apim.log`** | Azure API Management gateway / policy / diagnostics | `apim_log` |
| **`aks.log`** | AKS pod, ingress, or workload logs | `aks_log` |
| **`foundry.log`** | Azure AI Foundry inference, quota, project health | part of `dependency_log` |
| **`vector_search.log`** | Azure AI Search, Qdrant, or other vector tier | part of `dependency_log` |
| **`backing_model.log`** | Azure OpenAI **resource** capacity/audit behind Foundry (operator diagnostics) | part of `dependency_log` |
| **`cache.log`** or **`redis.log`** | Redis / cache | `cache_log` |

If **`foundry.log`**, **`vector_search.log`**, and **`backing_model.log`** are all absent, **`db.log`** alone is still supported (**legacy** single dependency file).

**Classic** scenarios may keep only **`web.log`**, **`app.log`**, **`db.log`**, **`cache.log`** — loaders try LLM names first, then fall back.

## Common correlation fields

- **`trace_id`**: Single shared identifier per user request. Propagate on every hop.
- **`traceparent`**: W3C Trace Context on APIM and AKS.
- **`apim_request_id`**, **`foundry_request_id` / `x-ms-request-id`**, **`search_id`**: Per-hop ids; join slices on **`trace_id`**.

## Sample scenarios (under `backend/data/logs/`)

1. **`scenario_llmops_trace_foundry_429`** — `trace_id=llmops-e2e-9c4e2f1087ab` — uses **`apim.log`**, **`aks.log`**, **`foundry.log`**, **`vector_search.log`**.
2. **`scenario_llmops_trace_vector_zero_hits`** — `trace_id=llmops-e2e-3d8a1e2045cd` — same file set; vector returns **0** documents.
3. **`scenario_llmops_trace_apim_upstream_502`** — `trace_id=llmops-e2e-7f1b2a9063ef` — APIM **502**; synthetic lines in **`foundry.log`** / **`vector_search.log`** for “no invocation” triage.

**`scenario_llmops_rate_limit`** uses **`apim.log`**, **`aks.log`**, **`foundry.log`**, **`backing_model.log`**.

Run:

`python run.py scenario_llmops_trace_foundry_429`

The substring **`llmops`** in the scenario name selects the **llmops** log profile in `run.py` (prompts and status labels).

The FastAPI backend (`backend/main.py`) rotates **only** these `scenario_llmops_*` folders when streaming analysis (classic `scenario1_web_issue` … `scenario4_cache_issue` are **not** in the rotation; you can still run them explicitly with `python run.py --scenario scenario1_web_issue`).
