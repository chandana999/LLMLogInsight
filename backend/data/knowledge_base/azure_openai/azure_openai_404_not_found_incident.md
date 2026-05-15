# Azure OpenAI Service — HTTP 404 Not Found Incident

---

## Overview

**HTTP 404** from **Azure OpenAI** almost always indicates a wrong **`deployment` path segment**, wrong **resource host**, deleted deployment, or **`api-version`/route mismatch**. AKS and APIM misconfiguration are frequent human-error sources.

---

## Symptoms

- Failure immediately after Helm/APIM promotion.
- **curl** with manual URL works while pod uses stale ConfigMap.

---

## Log samples

```
2026-05-20T14:20:00.000Z [AzureOpenAI][RequestResponse] result=404 error_message="The API deployment for this resource does not exist" request_id=aoai-404-01
```

```
2026-05-20T14:20:00.100Z [ns=prod][pod=chat-api][ERROR] POST .../deployments/gpt-4o-mini-BAD/chat/completions returned 404
```

---

## Root cause analysis

### Primary causes

1. **Typo** in deployment name in env vars.
2. **Wrong region** host copied into secret.
3. **Deployment deleted** but traffic still points to old name.
4. **APIM** backend URL template error.

---

## Troubleshooting steps

1. **Portal** — copy exact deployment id.

2. **kubectl** inspect ConfigMaps/Secrets for URL and deployment strings.

3. **curl** from jump host using **exact** pod values.

4. **Log Analytics** — aggregate 404 by extracted deployment string if logged in URL.

---

## Resolution actions

### Short-term

- Fix string; rolling restart; fix APIM backend template.

### Long-term

- Deploy-time API call to list deployments and assert existence.

---

## Prevention

- Smoke test after every config change touching OpenAI URLs.

---

## Related files

- `azure_openai_deployment_provisioning_failed_incident.md`
- `azure_openai_403_forbidden_incident.md`

**HTTP 404** for **Azure OpenAI**.
