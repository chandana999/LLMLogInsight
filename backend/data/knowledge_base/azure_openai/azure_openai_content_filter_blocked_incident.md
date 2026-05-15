# Azure OpenAI Service — Content Filter Blocked or Altered Response Incident

---

## Overview

Azure OpenAI **content management** policies can **block**, **annotate**, or **alter** completions. Many outcomes still return **HTTP 200** with `finish_reason=content_filter`, empty assistant `content`, or nested filter result structures in the JSON body. Operators who only monitor **5xx** will miss user-impacting incidents.

---

## Symptoms

- Users report **blank** or **generic safe** answers.
- **Spike** in filtered categories in diagnostics or custom metrics.
- **After** policy or model version change.

---

## Log samples

```
2026-05-20T12:30:00.000Z [AzureOpenAI][RequestResponse] operation=ChatCompletions_Create result=200 finish_reason=content_filter request_id=aoai-cf-01 deployment=gpt-4o-mini
```

```json
{
  "choices": [
    {
      "finish_reason": "content_filter",
      "index": 0,
      "message": { "role": "assistant", "content": "" }
    }
  ],
  "usage": { "prompt_tokens": 200, "completion_tokens": 0, "total_tokens": 200 }
}
```

Additional fields (e.g. `content_filter_results`) depend on `api-version` and configuration.

---

## Root cause analysis

### Primary causes

1. **Policy tier** stricter than product needs.
2. **True positive** harmful content blocked.
3. **RAG** retrieved third-party text triggering categories.
4. **False positive** on domain vocabulary (healthcare, legal, etc.).

---

## Troubleshooting steps

1. **Inspect JSON** responses in secure logging (redact PII); classify `finish_reason`.

2. **Sample** prompts by `trace_id` under privacy review.

3. **Metrics** — if exported, trend block rate by category.

4. **Log Analytics**

   ```kusto
   ContainerLog
   | where TimeGenerated > ago(12h)
   | where LogEntry contains "content_filter" or LogEntry contains "finish_reason"
   | where LogEntry contains "openai.azure.com" or LogEntry contains "OpenAI"
   ```

5. **Portal** — review content filter configuration for the deployment.

---

## Resolution actions

### Short-term

- Tune policy with governance approval; improve RAG sanitization.
- UX message when content cannot be shown.

### Long-term

- Evaluation prompt suites per policy change; human review queue for false positives.

---

## Prevention

- Dashboard empty-completion rate; canary prompts including sensitive benign domains.

---

## Incident response checklist

- [ ] Rule out 429/5xx first.
- [ ] Confirm `finish_reason` in payload.
- [ ] Identify policy change correlation.

---

## Related files

- `azure_openai_successful_inference_baseline.md`
- `azure_openai_400_bad_request_incident.md`

**Content filter** incident guidance for **Azure OpenAI**.
