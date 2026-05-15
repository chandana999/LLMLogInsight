# Azure API Management — Policy Expression Runtime Error Incident

---

## Overview

**Policy expression runtime errors** occur when APIM evaluates **Policy expressions** (`@(context...)`, `@(Uri.EscapeDataString(...))`, etc.) and throws **ExpressionValueEvaluationFailed** or similar. Symptoms include **500** returned to clients, **blank** bodies after `set-body`, **wrong backend URL**, or **intermittent** failures when optional claims or headers are missing. This is one of the most common **self-inflicted** incident classes after **policy** deployments.

---

## Symptoms

- **500** with **LastErrorSource** referencing **policy** evaluation in GatewayLogs (field names vary).
- **Spike** after editing **Named Values** referenced from policies.
- **Intermittent** failures for subset of users (null JWT claim used in string concat).

---

## Log samples

```
ResponseCode: 500
LastErrorReason: Expression value evaluation failed
ApiId: llm-api-v1
OperationId: enrich-context
```

---

## Root cause analysis

### Primary causes

1. **Null** `context.User` or missing **header** used without null-coalescing pattern.
2. **Invalid C#** expression syntax after copy-paste between environments.
3. **Named Value** secret not found or wrong **type** (string vs encrypted).
4. **`set-body`** template referencing **stream** incorrectly for **streaming** APIs.

---

## Troubleshooting steps

1. **APIM trace** — pinpoint **exact** policy statement index that failed.

2. **Portal policy editor** — validate XML well-formedness; use **Check syntax** where available.

3. **Kusto**

   ```kusto
   ApiManagementGatewayLogs
   | where TimeGenerated > ago(6h)
   | where ResponseCode == 500
   | where LastErrorReason contains "Expression" or LastErrorReason contains "policy"
   | summarize count() by ApiId, OperationId, LastErrorReason
   ```

4. **Diff** last policy release in Git; revert if needed.

5. **Named Values**

   ```bash
   az rest --method get --uri "https://management.azure.com/subscriptions/<sub>/resourceGroups/<rg>/providers/Microsoft.ApiManagement/service/<apim>/namedValues?api-version=2021-08-01"
   ```

   (Or use portal **Named values** blade.)

---

## Resolution actions

### Short-term

- **Revert** policy revision; hotfix expression with null-safe defaults.

### Long-term

- **CI** static checks + **automated** integration tests hitting **staging** APIM with diverse tokens/headers.
- **Feature flags** in policy via **Named Values** to disable risky blocks quickly.

---

## Prevention

- **Mandatory** peer review for policy XML touching **context** objects.
- **Synthetic** matrix: anonymous, subscription-key, JWT with/without optional claims.

---

## Related files

- `apim_429_rate_limit_by_key_or_quota_incident.md`
- `apim_500_internal_error_apim_or_backend_incident.md`

**Policy expression runtime** errors for **APIM**.
