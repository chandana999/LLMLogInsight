"""
Multi-layer LangGraph with all tools as separate nodes.

Architecture:
- Layer 1: Incident manager routes by available log text in state.
- Layer 2: Tool nodes — ``apim_tool``, ``aks_tool``, ``dependency_tool``, ``cache_tool``
  (map to APIM edge, AKS workloads, merged Foundry/vector/backing logs, cache).
- Layer 3: Aggregator — collects results under keys ``apim``, ``aks``, ``dependency``, ``cache``.
- Layer 4: Summarizer — final narrative + structured RCA fields.
"""
from typing import Annotated, List, Dict, Any
import operator
from typing_extensions import TypedDict
from langchain_core.messages import BaseMessage, AIMessage
from langgraph.graph import StateGraph, END
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser


class MultiLayerState(TypedDict):
    """State for multi-layer log analysis graph."""
    messages: Annotated[List[BaseMessage], operator.add]
    log_profile: str
    apim_log: str
    aks_log: str
    dependency_log: str
    cache_log: str
    apim_result: str
    aks_result: str
    dependency_result: str
    cache_result: str
    next: str  # apim_tool | aks_tool | dependency_tool | cache_tool | aggregate
    tool_results: dict
    rca_summary_markdown: str
    rca_root_cause: str
    rca_recommendations: List[str]
    rca_evidence: List[str]
    runbook_results: List[Dict[str, Any]]


def create_incident_manager_node():
    """
    Layer 1: Routes to the first available, not-yet-completed tool (fixed order).
    """

    def incident_manager_node(state: MultiLayerState):
        apim_log = state.get("apim_log", "").strip()
        aks_log = state.get("aks_log", "").strip()
        dependency_log = state.get("dependency_log", "").strip()
        cache_log = state.get("cache_log", "").strip()

        apim_done = bool(state.get("apim_result"))
        aks_done = bool(state.get("aks_result"))
        dependency_done = bool(state.get("dependency_result"))
        cache_done = bool(state.get("cache_result"))

        has_apim = bool(apim_log)
        has_aks = bool(aks_log)
        has_dependency = bool(dependency_log)
        has_cache = bool(cache_log)

        if (
            (not has_apim or apim_done)
            and (not has_aks or aks_done)
            and (not has_dependency or dependency_done)
            and (not has_cache or cache_done)
        ):
            return {"next": "aggregate"}

        if has_apim and not apim_done:
            return {"next": "apim_tool"}
        if has_aks and not aks_done:
            return {"next": "aks_tool"}
        if has_dependency and not dependency_done:
            return {"next": "dependency_tool"}
        if has_cache and not cache_done:
            return {"next": "cache_tool"}
        return {"next": "aggregate"}

    return incident_manager_node


def create_apim_tool_node(apim_rag_tool):
    """Layer 2: APIM / edge tier RAG (was web_tool)."""

    def apim_tool_node(state: MultiLayerState):
        logs_text = state.get("apim_log", "")
        if not logs_text.strip():
            return {
                "apim_result": "No APIM / edge logs available",
                "messages": [AIMessage(content="APIM tier: No logs available", name="apim_tool")],
                "next": "incident_manager",
            }
        chunk = logs_text[:5000] if len(logs_text) > 5000 else logs_text
        result = apim_rag_tool.invoke(chunk)
        return {
            "apim_result": result,
            "messages": [AIMessage(content=f"APIM tier analysis:\n{result}", name="apim_tool")],
            "next": "incident_manager",
        }

    return apim_tool_node


def create_aks_tool_node(aks_rag_tool):
    """Layer 2: AKS workload tier RAG (was app_tool)."""

    def aks_tool_node(state: MultiLayerState):
        logs_text = state.get("aks_log", "")
        if not logs_text.strip():
            return {
                "aks_result": "No AKS logs available",
                "messages": [AIMessage(content="AKS tier: No logs available", name="aks_tool")],
                "next": "incident_manager",
            }
        chunk = logs_text[:5000] if len(logs_text) > 5000 else logs_text
        result = aks_rag_tool.invoke(chunk)
        return {
            "aks_result": result,
            "messages": [AIMessage(content=f"AKS tier analysis:\n{result}", name="aks_tool")],
            "next": "incident_manager",
        }

    return aks_tool_node


def create_dependency_tool_node(dependency_rag_tool):
    """Layer 2: Foundry + vector + backing / legacy DB — merged dependency tier (was db_tool)."""

    def dependency_tool_node(state: MultiLayerState):
        logs_text = state.get("dependency_log", "")
        if not logs_text.strip():
            return {
                "dependency_result": "No dependency-tier logs available",
                "messages": [AIMessage(content="Dependency tier: No logs available", name="dependency_tool")],
                "next": "incident_manager",
            }
        chunk = logs_text[:5000] if len(logs_text) > 5000 else logs_text
        result = dependency_rag_tool.invoke(chunk)
        return {
            "dependency_result": result,
            "messages": [AIMessage(content=f"Dependency tier analysis:\n{result}", name="dependency_tool")],
            "next": "incident_manager",
        }

    return dependency_tool_node


def create_cache_tool_node(cache_rag_tool):
    """Layer 2: Cache / Redis RAG."""

    def cache_tool_node(state: MultiLayerState):
        cache_logs = state.get("cache_log", "")
        if not cache_logs.strip():
            return {
                "cache_result": "No cache logs available",
                "messages": [AIMessage(content="Cache tier: No logs available", name="cache_tool")],
                "next": "incident_manager",
            }
        query_text = cache_logs[:5000] if len(cache_logs) > 5000 else cache_logs
        result = cache_rag_tool.invoke({"query": query_text})
        return {
            "cache_result": result,
            "messages": [AIMessage(content=f"Cache tier analysis:\n{result}", name="cache_tool")],
            "next": "incident_manager",
        }

    return cache_tool_node


def create_aggregator_node():
    """Layer 3: Aggregator — builds ``tool_results`` with apim/aks/dependency/cache keys."""

    def aggregator_node(state: MultiLayerState):
        results: Dict[str, str] = {}
        if state.get("apim_result"):
            results["apim"] = state["apim_result"]
        if state.get("aks_result"):
            results["aks"] = state["aks_result"]
        if state.get("dependency_result"):
            results["dependency"] = state["dependency_result"]
        if state.get("cache_result"):
            results["cache"] = state["cache_result"]

        profile = (state.get("log_profile") or "").lower()
        if profile == "llmops":
            tier_heading = {
                "apim": "APIM (EDGE) — apim.log / gateway",
                "aks": "AKS — aks.log / workloads & ingress",
                "dependency": "DEPENDENCIES — foundry.log + vector_search.log + backing_model.log (merged)",
                "cache": "CACHE — cache.log / redis.log",
            }
        else:
            tier_heading = {
                "apim": "WEB / EDGE TIER (legacy web.log loaded as apim_log)",
                "aks": "APPLICATION TIER (legacy app.log loaded as aks_log)",
                "dependency": "DATA / DEPENDENCY TIER (legacy db.log loaded as dependency_log)",
                "cache": "CACHE TIER",
            }

        combined = "\n\n".join(
            f"=== {tier_heading.get(tier, tier.upper())} ===\n{result}"
            for tier, result in results.items()
        )

        return {
            "tool_results": results,
            "messages": [AIMessage(content=f"Aggregated Results:\n{combined}", name="aggregator")],
            "next": "summarizer",
        }

    return aggregator_node


def create_summarizer_node(llm: ChatOpenAI):
    """Layer 4: Summarizer — JSON RCA from aggregated tier text."""
    import json

    prompt = ChatPromptTemplate.from_messages(
        [
            (
                "system",
                """You are a senior observability engineer creating comprehensive incident summaries.

Return ONLY valid JSON with the following keys:
- summary_markdown: markdown string containing the full summary (include sections:
    1. Executive Summary: High-level overview
    2. Tier Analysis: Key findings from each tier section in the aggregated input (use the exact tier headings provided). For LLMOps: correlate **APIM**, **AKS**, and **dependency** (Foundry, vector search, backing model capacity) using trace identifiers where present.
    3. Cross-Tier Correlations: How issues relate across tiers
    4. Root Cause Analysis: Unified root cause
    5. Impact Assessment: Overall system impact
    6. Remediation Plan: Prioritized action items
    7. Prevention Recommendations: How to prevent similar incidents
  Start summary_markdown with \"# FINAL INCIDENT SUMMARY\".
- root_cause: concise sentence for the root cause.
- recommendations: array of actionable remediation steps (strings).
- evidence: array of key evidence strings (may be empty).

Do not include any text outside the JSON.

Be concise but comprehensive. Focus on actionable insights.""",
            ),
            ("human", "Aggregated analysis results:\n\n{aggregated_results}\n\nReturn the response JSON."),
        ]
    )

    chain = prompt | llm | StrOutputParser()

    def summarizer_node(state: MultiLayerState):
        aggregated = state.get("tool_results", {})

        if not aggregated:
            return {
                "messages": [AIMessage(content="No results to summarize.", name="summarizer")],
                "rca_summary_markdown": "",
                "rca_root_cause": "",
                "rca_recommendations": [],
                "rca_evidence": [],
                "next": "FINISH",
            }

        profile = (state.get("log_profile") or "").lower()
        if profile == "llmops":
            tier_heading = {
                "apim": "APIM (EDGE) — apim.log / gateway",
                "aks": "AKS — aks.log / workloads & ingress",
                "dependency": "DEPENDENCIES — foundry + vector + backing (merged)",
                "cache": "CACHE — cache / redis",
            }
        else:
            tier_heading = {
                "apim": "WEB / EDGE TIER",
                "aks": "APPLICATION TIER",
                "dependency": "DATA / DEPENDENCY TIER",
                "cache": "CACHE TIER",
            }
        formatted = "\n\n".join(
            f"=== {tier_heading.get(tier, tier.upper())} ===\n{result}"
            for tier, result in aggregated.items()
        )

        raw_output = chain.invoke({"aggregated_results": formatted})

        parsed: Dict[str, Any] = {}
        if isinstance(raw_output, str):
            cleaned = raw_output.strip()
            if cleaned.startswith("```json"):
                cleaned = cleaned.split("```json", 1)[1].split("```", 1)[0].strip()
            elif cleaned.startswith("```"):
                cleaned = cleaned.split("```", 1)[1].split("```", 1)[0].strip()

            try:
                parsed = json.loads(cleaned if cleaned else "{}")
            except (json.JSONDecodeError, ValueError):
                print("Warning: summarizer returned non-JSON output; using fallback.")
                parsed = {
                    "summary_markdown": raw_output,
                    "root_cause": "Analysis completed",
                    "recommendations": [],
                    "evidence": [],
                }
        elif isinstance(raw_output, dict):
            parsed = raw_output
        else:
            parsed = {
                "summary_markdown": str(raw_output) if raw_output else "Analysis completed",
                "root_cause": "Analysis completed",
                "recommendations": [],
                "evidence": [],
            }

        summary_markdown = parsed.get("summary_markdown", "")

        return {
            "messages": [AIMessage(content=summary_markdown, name="summarizer")],
            "rca_summary_markdown": summary_markdown,
            "rca_root_cause": parsed.get("root_cause", ""),
            "rca_recommendations": parsed.get("recommendations", []),
            "rca_evidence": parsed.get("evidence", []),
            "next": "runbook",
        }

    return summarizer_node


def create_runbook_node(runbook_search_fn):
    """Layer 5: Runbook lookup from RCA."""

    async def runbook_node(state: MultiLayerState):
        recommendations = state.get("rca_recommendations", []) or []
        root_cause = state.get("rca_root_cause", "")
        summary_markdown = state.get("rca_summary_markdown", "")

        if not recommendations and not root_cause and not summary_markdown:
            return {
                "messages": [AIMessage(content="No runbook lookup needed.", name="runbook")],
                "runbook_results": [],
                "next": "FINISH",
            }

        try:
            runbooks = await runbook_search_fn(
                rca_recommendations=recommendations,
                root_cause=root_cause or summary_markdown,
                max_results=5,
            )
        except Exception as exc:  # pragma: no cover - defensive
            return {
                "messages": [AIMessage(content=f"Runbook lookup failed: {exc}", name="runbook")],
                "runbook_results": [],
                "next": "FINISH",
            }

        if runbooks:
            details = "\n".join(
                f"- {rb['action_title']} → {rb['source_url'] or rb['source_document']}"
                for rb in runbooks
            )
            message = f"Recommended runbooks found:\n{details}"
        else:
            message = "No matching runbooks returned."

        return {
            "messages": [AIMessage(content=message, name="runbook")],
            "runbook_results": runbooks,
            "next": "FINISH",
        }

    return runbook_node


def build_multi_layer_graph(
    incident_manager_node,
    apim_tool_node,
    aks_tool_node,
    dependency_tool_node,
    cache_tool_node,
    aggregator_node,
    summarizer_node,
    runbook_node,
):
    """
    Build compiled LangGraph: incident_manager → tools → aggregate → summarizer → runbook → END.
    """
    graph = StateGraph(MultiLayerState)

    graph.add_node("incident_manager", incident_manager_node)
    graph.add_node("apim_tool", apim_tool_node)
    graph.add_node("aks_tool", aks_tool_node)
    graph.add_node("dependency_tool", dependency_tool_node)
    graph.add_node("cache_tool", cache_tool_node)
    graph.add_node("aggregate", aggregator_node)
    graph.add_node("summarizer", summarizer_node)
    graph.add_node("runbook", runbook_node)

    graph.set_entry_point("incident_manager")

    graph.add_conditional_edges(
        "incident_manager",
        lambda x: x.get("next", "aggregate"),
        {
            "apim_tool": "apim_tool",
            "aks_tool": "aks_tool",
            "dependency_tool": "dependency_tool",
            "cache_tool": "cache_tool",
            "aggregate": "aggregate",
        },
    )

    graph.add_edge("apim_tool", "incident_manager")
    graph.add_edge("aks_tool", "incident_manager")
    graph.add_edge("dependency_tool", "incident_manager")
    graph.add_edge("cache_tool", "incident_manager")

    graph.add_edge("aggregate", "summarizer")
    graph.add_edge("summarizer", "runbook")
    graph.add_edge("runbook", END)

    return graph.compile()
