"""
Multi-Layer LangGraph Log Analysis

Run this script to analyze logs using the multi-layer LangGraph system.
Usage: python run.py [scenario_name]

Default scenario is LLMops-only. Example:

    python run.py scenario_llmops_trace_foundry_429
"""
import os
import sys
import argparse
import asyncio
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from project root .env if available
_SCRIPT_PATH = Path(__file__).resolve()
_NOTEBOOKS_DIR = _SCRIPT_PATH.parent
_BACKEND_DIR = _NOTEBOOKS_DIR.parent
_PROJECT_ROOT = _BACKEND_DIR.parent
load_dotenv(_PROJECT_ROOT / ".env")

# Set OpenAI API key if not already set (fallback to interactive prompt)
if "OPENAI_API_KEY" not in os.environ:
    import getpass
    os.environ["OPENAI_API_KEY"] = getpass.getpass("OpenAI API Key: ")

# Read path from config
from config import BACKEND_DIR

DEFAULT_SCENARIO = "scenario_llmops_rate_limit"

# Add backend parent to Python path
backend_parent = BACKEND_DIR.parent
if str(backend_parent) not in sys.path:
    sys.path.insert(0, str(backend_parent))

from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage

from backend.analysis.tools import (
    create_apim_rag_tool,
    create_aks_rag_tool,
    create_dependency_rag_tool,
    create_cache_rag_tool,
)
from backend.analysis.graph import (
    create_incident_manager_node,
    create_apim_tool_node,
    create_aks_tool_node,
    create_dependency_tool_node,
    create_cache_tool_node,
    create_aggregator_node,
    create_summarizer_node,
    create_runbook_node,
    build_multi_layer_graph,
    MultiLayerState,
)
from backend.runbook_service import search_runbooks_with_metadata
from log_loading import load_logs


async def analyze_scenario_stream(scenario=DEFAULT_SCENARIO, query=None):
    """
    Stream multi-layer analysis with status updates.
    Yields status messages and final results.
    """
    # Initialize LLM (higher retries help when many RAG + summary calls hit API rate limits)
    llm = ChatOpenAI(model="gpt-4o-mini", max_retries=6)
    
    yield "Initializing multi-layer analysis..."
    
    # Create RAG tools
    yield "Creating RAG tools..."
    web_rag_tool = create_apim_rag_tool()
    app_rag_tool = create_aks_rag_tool()
    db_rag_tool = create_dependency_rag_tool()
    cache_rag_tool = create_cache_rag_tool()
    
    # Create nodes for each layer
    yield "Creating graph nodes..."
    incident_manager_node = create_incident_manager_node()
    apim_tool_node = create_apim_tool_node(web_rag_tool)
    aks_tool_node = create_aks_tool_node(app_rag_tool)
    dependency_tool_node = create_dependency_tool_node(db_rag_tool)
    cache_tool_node = create_cache_tool_node(cache_rag_tool)
    aggregator_node = create_aggregator_node()
    summarizer_node = create_summarizer_node(llm)
    runbook_node = create_runbook_node(search_runbooks_with_metadata)
    
    # Build graph
    yield "Building multi-layer graph..."
    compiled_graph = build_multi_layer_graph(
        incident_manager_node,
        apim_tool_node,
        aks_tool_node,
        dependency_tool_node,
        cache_tool_node,
        aggregator_node,
        summarizer_node,
        runbook_node,
    )
    
    # Load logs
    yield f"Loading logs for scenario: {scenario}..."
    logs = load_logs(scenario)
    
    apim_log = logs.get("apim", "")
    aks_log = logs.get("aks", "")
    dependency_log = logs.get("dependency", "")
    log_profile = "llmops" if "llmops" in scenario.lower() else "classic"

    if not any([apim_log, aks_log, dependency_log]):
        yield "Warning: No log files found, proceeding with query-based analysis..."
    else:
        if log_profile == "llmops":
            yield (
                f"Loaded logs: APIM(edge)={len(apim_log)} chars, AKS={len(aks_log)} chars, "
                f"dependencies(Foundry/vector/backing)={len(dependency_log)} chars"
            )
        else:
            yield f"Loaded logs: APIM/edge={len(apim_log)} chars, AKS={len(aks_log)} chars, Dependency={len(dependency_log)} chars"

    # Create initial state
    if log_profile == "llmops":
        default_q = (
            "Analyzing LLMops logs: **apim.log** (edge), **aks.log** (workloads), dependency bundle "
            "(**foundry.log**, **vector_search.log**, optional **backing_model.log** — merged for the dependency tier). "
            "Optional **cache.log**. Correlate trace_id across APIM → AKS → Foundry → vector search."
        )
    else:
        default_q = "Analyzing system logs from web, app, db, and cache tiers"
    analysis_query = query if query else default_q
    initial_state: MultiLayerState = {
        "messages": [HumanMessage(content=analysis_query)],
        "log_profile": log_profile,
        "apim_log": apim_log,
        "aks_log": aks_log,
        "dependency_log": dependency_log,
        "cache_log": logs.get("cache", ""),
        "apim_result": "",
        "aks_result": "",
        "dependency_result": "",
        "cache_result": "",
        "next": "",
        "tool_results": {},
        "rca_summary_markdown": "",
        "rca_root_cause": "",
        "rca_recommendations": [],
        "rca_evidence": [],
        "runbook_results": [],
    }
    
    yield "Running multi-layer analysis..."
    
    # Stream graph execution
    summary_result = None
    runbook_result = None
    async for step in compiled_graph.astream(initial_state, {"recursion_limit": 20}):
        for node_name, node_output in step.items():
            if node_name != "__end__":
                # Yield status updates based on node
                if node_name == "incident_manager":
                    next_node = node_output.get("next", "")
                    if next_node:
                        yield f"Routing to {next_node} analysis..."
                elif node_name == "apim_tool":
                    yield (
                        "Analyzing APIM / edge logs (apim.log)..."
                        if log_profile == "llmops"
                        else "Analyzing web / edge tier logs..."
                    )
                elif node_name == "aks_tool":
                    yield (
                        "Analyzing AKS workload / pod logs (aks.log)..."
                        if log_profile == "llmops"
                        else "Analyzing application / AKS tier logs..."
                    )
                elif node_name == "dependency_tool":
                    yield (
                        "Analyzing Foundry, vector search, and backing-model logs..."
                        if log_profile == "llmops"
                        else "Analyzing dependency / data tier logs..."
                    )
                elif node_name == "cache_tool":
                    yield (
                        "Analyzing cache / Redis logs (cache.log)..."
                        if log_profile == "llmops"
                        else "Analyzing cache tier logs..."
                    )
                elif node_name == "aggregate":
                    yield "Aggregating analysis results..."
                elif node_name == "summarizer":
                    yield "Generating root cause analysis summary..."
                    summary_result = node_output
                elif node_name == "runbook":
                    yield "Searching runbooks for remediation guidance..."
                    runbook_result = node_output
    
    # If we didn't get final result from stream, invoke once more
    final_state = runbook_result or summary_result
    if summary_result is None or runbook_result is None:
        yield "Finalizing analysis..."
        final_state = await compiled_graph.ainvoke(initial_state, {"recursion_limit": 20})
        if summary_result is None:
            summary_result = final_state
        if runbook_result is None:
            runbook_result = final_state
    else:
        final_state = {}
        if summary_result:
            final_state.update(summary_result)
        if runbook_result:
            final_state.update(runbook_result)
 
    # Extract summary
    summary = ""
    summary_source = final_state
    if summary_source and "messages" in summary_source:
        for msg in summary_source["messages"]:
            if hasattr(msg, "name") and msg.name == "summarizer":
                if hasattr(msg, "content"):
                    summary = str(msg.content)
                    break
            elif hasattr(msg, "content") and "FINAL INCIDENT SUMMARY" in str(msg.content):
                summary = str(msg.content)
                break
 
    # Extract RCA data in format expected by frontend
    apim_result = final_state.get("apim_result", "") if final_state else ""
    aks_result = final_state.get("aks_result", "") if final_state else ""
    dependency_result = final_state.get("dependency_result", "") if final_state else ""
    cache_result = final_state.get("cache_result", "") if final_state else ""

    # Build RCA structure with complete data
    rca_summary_markdown = final_state.get("rca_summary_markdown", summary) if final_state else summary
    rca_root_cause = final_state.get("rca_root_cause", summary or "Analysis completed") if final_state else (summary or "Analysis completed")
    rca_recommendations = final_state.get("rca_recommendations", []) if final_state else []
    rca_evidence = final_state.get("rca_evidence", []) if final_state else []

    rca_data = {
        "root_cause": rca_root_cause,
        "summary": rca_summary_markdown,
        "full_summary": summary,
        "evidence": rca_evidence,
        "recommendations": rca_recommendations,
        "apim_result": apim_result,
        "aks_result": aks_result,
        "dependency_result": dependency_result,
        "cache_result": cache_result,
    }

    # Add tool results as evidence (full results, not truncated)
    if apim_result:
        rca_data["evidence"].append(f"APIM / edge: {apim_result}")
    if aks_result:
        rca_data["evidence"].append(f"AKS: {aks_result}")
    if dependency_result:
        rca_data["evidence"].append(f"Dependencies (Foundry / vector / backing): {dependency_result}")
    if cache_result:
        rca_data["evidence"].append(f"Cache: {cache_result}")
    
    # Yield final result with complete output
    yield {
        "type": "rca_complete",
        "rca": rca_data
    }

    runbook_results = final_state.get("runbook_results", []) if final_state else []
    if runbook_results:
        yield {
            "type": "runbook_complete",
            "runbooks": runbook_results,
        }


def analyze_scenario(scenario=DEFAULT_SCENARIO, query=None):
    """
    Run multi-layer analysis and return results.
    Returns dict with summary, apim_result, aks_result, dependency_result, cache_result.
    """
    # Initialize LLM (higher retries help when many RAG + summary calls hit API rate limits)
    llm = ChatOpenAI(model="gpt-4o-mini", max_retries=6)
    
    # Create RAG tools
    web_rag_tool = create_apim_rag_tool()
    app_rag_tool = create_aks_rag_tool()
    db_rag_tool = create_dependency_rag_tool()
    cache_rag_tool = create_cache_rag_tool()
    
    # Create nodes for each layer
    incident_manager_node = create_incident_manager_node()
    apim_tool_node = create_apim_tool_node(web_rag_tool)
    aks_tool_node = create_aks_tool_node(app_rag_tool)
    dependency_tool_node = create_dependency_tool_node(db_rag_tool)
    cache_tool_node = create_cache_tool_node(cache_rag_tool)
    aggregator_node = create_aggregator_node()
    summarizer_node = create_summarizer_node(llm)
    runbook_node = create_runbook_node(search_runbooks_with_metadata)

    # Build graph
    compiled_graph = build_multi_layer_graph(
        incident_manager_node,
        apim_tool_node,
        aks_tool_node,
        dependency_tool_node,
        cache_tool_node,
        aggregator_node,
        summarizer_node,
        runbook_node,
    )

    # Load logs
    logs = load_logs(scenario)

    apim_log = logs.get("apim", "")
    aks_log = logs.get("aks", "")
    dependency_log = logs.get("dependency", "")
    cache_log = logs.get("cache", "")
    log_profile = "llmops" if "llmops" in scenario.lower() else "classic"

    # Create initial state
    if log_profile == "llmops":
        default_q = (
            "Analyzing LLMops logs: **apim.log** (edge), **aks.log** (workloads), dependency bundle "
            "(**foundry.log**, **vector_search.log**, optional **backing_model.log**). "
            "Optional **cache.log**. Correlate trace_id across tiers."
        )
    else:
        default_q = "Analyzing system logs from web, app, db, and cache tiers"
    analysis_query = query if query else default_q
    initial_state: MultiLayerState = {
        "messages": [HumanMessage(content=analysis_query)],
        "log_profile": log_profile,
        "apim_log": apim_log,
        "aks_log": aks_log,
        "dependency_log": dependency_log,
        "cache_log": cache_log,
        "apim_result": "",
        "aks_result": "",
        "dependency_result": "",
        "cache_result": "",
        "next": "",
        "tool_results": {},
        "rca_summary_markdown": "",
        "rca_root_cause": "",
        "rca_recommendations": [],
        "rca_evidence": [],
        "runbook_results": [],
    }
    
    # Run the graph using async invoke to support async-only nodes (e.g., runbook)
    final_result = asyncio.run(compiled_graph.ainvoke(initial_state, {"recursion_limit": 20}))
    
    # Extract summary
    summary = ""
    if "messages" in final_result:
        for msg in final_result["messages"]:
            if hasattr(msg, "name") and msg.name == "summarizer":
                if hasattr(msg, "content"):
                    summary = str(msg.content)
                    break
            elif hasattr(msg, "content") and "FINAL INCIDENT SUMMARY" in str(msg.content):
                summary = str(msg.content)
                break
    
    return {
        "summary": summary,
        "apim_result": final_result.get("apim_result", ""),
        "aks_result": final_result.get("aks_result", ""),
        "dependency_result": final_result.get("dependency_result", ""),
        "cache_result": final_result.get("cache_result", ""),
        "runbook_results": final_result.get("runbook_results", []),
        "final_result": final_result,
    }


def main(scenario=DEFAULT_SCENARIO, stream=False, show_graph=False):
    """Main function to run the multi-layer analysis"""
    
    print("\n" + "=" * 80)
    print("Initializing Multi-Layer LangGraph System...")
    print("=" * 80)
    print("Layer 1: Incident Manager - Decides which tools to use")
    print("Layer 2: Tool Nodes - apim_tool, aks_tool, dependency_tool, cache_tool")
    print("Layer 3: Aggregator - Collects all tool results")
    print("Layer 4: Summarizer - Creates final summary")
    print("=" * 80)
    
    # Initialize LLM
    print("\nInitializing LLM...")
    llm = ChatOpenAI(model="gpt-4o-mini", max_retries=6)
    
    # Create RAG tools
    print("\nCreating RAG tools...")
    web_rag_tool = create_apim_rag_tool()
    app_rag_tool = create_aks_rag_tool()
    db_rag_tool = create_dependency_rag_tool()
    cache_rag_tool = create_cache_rag_tool()
    print("All RAG tools created")
    
    # Create nodes for each layer
    print("\nCreating graph nodes...")
    
    # Layer 1: Incident manager (no LLM needed - simple routing logic)
    incident_manager_node = create_incident_manager_node()
    print("  Incident manager node created")
    
    # Layer 2: Tool nodes
    apim_tool_node = create_apim_tool_node(web_rag_tool)
    aks_tool_node = create_aks_tool_node(app_rag_tool)
    dependency_tool_node = create_dependency_tool_node(db_rag_tool)
    cache_tool_node = create_cache_tool_node(cache_rag_tool)
    print("  Tool nodes created (apim, aks, dependency, cache)")
    
    # Layer 3: Aggregator
    aggregator_node = create_aggregator_node()
    print("  Aggregator node created")
    
    # Layer 4: Summarizer
    summarizer_node = create_summarizer_node(llm)
    print("  Summarizer node created")
    runbook_node = create_runbook_node(search_runbooks_with_metadata)
    print("  Runbook node created")
 
    # Build graph
    print("\nBuilding multi-layer graph...")
    compiled_graph = build_multi_layer_graph(
        incident_manager_node,
        apim_tool_node,
        aks_tool_node,
        dependency_tool_node,
        cache_tool_node,
        aggregator_node,
        summarizer_node,
        runbook_node,
    )
    print("Graph built successfully")
    
    # Load logs
    print(f"\nLoading logs for scenario: {scenario}...")
    logs = load_logs(scenario)
    
    apim_log = logs.get("apim", "")
    aks_log = logs.get("aks", "")
    dependency_log = logs.get("dependency", "")
    log_profile = "llmops" if "llmops" in scenario.lower() else "classic"

    total_chars = len(apim_log) + len(aks_log) + len(dependency_log)
    if total_chars == 0:
        print("Warning: No logs found.")
        return
    else:
        cache_log = logs.get("cache", "")
        if log_profile == "llmops":
            print(
                f"Loaded logs: APIM(edge)={len(apim_log)} chars, AKS={len(aks_log)} chars, "
                f"dependencies(Foundry/vector/backing)={len(dependency_log)} chars, Cache={len(cache_log)} chars"
            )
        else:
            print(
                f"Loaded logs: APIM/edge={len(apim_log)} chars, AKS={len(aks_log)} chars, "
                f"Dependency={len(dependency_log)} chars, Cache={len(cache_log)} chars"
            )

    # Create initial state with separate log files
    if log_profile == "llmops":
        default_msg = (
            "Analyzing LLMops logs: **apim.log**, **aks.log**, **foundry.log** + **vector_search.log** "
            "(+ optional **backing_model.log**), optional **cache.log**."
        )
    else:
        default_msg = "Analyzing system logs from web, app, db, and cache tiers"
    initial_state: MultiLayerState = {
        "messages": [HumanMessage(content=default_msg)],
        "log_profile": log_profile,
        "apim_log": apim_log,
        "aks_log": aks_log,
        "dependency_log": dependency_log,
        "cache_log": logs.get("cache", ""),
        "apim_result": "",
        "aks_result": "",
        "dependency_result": "",
        "cache_result": "",
        "next": "",
        "tool_results": {},
        "rca_summary_markdown": "",
        "rca_root_cause": "",
        "rca_recommendations": [],
        "rca_evidence": [],
        "runbook_results": [],
    }
    
    print("Initial state created with separate log files")
    
    # Run the graph
    print("\nRunning multi-layer analysis...")
    print("=" * 80)
    
    if stream:
        # Stream results to see each layer using async stream API
        async def _stream_graph():
            try:
                async for step in compiled_graph.astream(initial_state, {"recursion_limit": 20}):
                    for node_name, node_output in step.items():
                        if node_name != "__end__":
                            print(f"\n[Layer: {node_name}]")
                            if "messages" in node_output and node_output["messages"]:
                                last_msg = node_output["messages"][-1]
                                if hasattr(last_msg, "content"):
                                    content = str(last_msg.content)
                                    # Show first 300 chars
                                    preview = content[:300] + "..." if len(content) > 300 else content
                                    print(preview)
                            if "next" in node_output:
                                print(f"  Next: {node_output['next']}")
                            print("-" * 80)
            except Exception as e:
                print(f"Error during streaming: {e}")
                import traceback
                traceback.print_exc()
                return

        asyncio.run(_stream_graph())
    
    # Get final result
    try:
        final_result = asyncio.run(compiled_graph.ainvoke(initial_state, {"recursion_limit": 20}))
        
        print("\nAnalysis Complete!")
        print("=" * 80)
        
        # Print final summary
        if "messages" in final_result:
            print("\nFINAL SUMMARY")
            print("=" * 80)
            for msg in final_result["messages"]:
                if hasattr(msg, "name") and msg.name == "summarizer":
                    if hasattr(msg, "content"):
                        print(msg.content)
                    break
        
        # Optionally show individual results
        print("\n" + "=" * 80)
        print("Individual tool results (internal tier names: web=edge, app=compute, db=dependencies)")
        print("=" * 80)
        _llm = "llmops" in scenario.lower()
        print(f"\n{'APIM / edge' if _llm else 'APIM / web tier'}:")
        print(final_result.get("apim_result", "No results"))
        print(f"\n{'AKS' if _llm else 'AKS / app tier'}:")
        print(final_result.get("aks_result", "No results"))
        print(f"\n{'Dependencies (Foundry / vector / backing)' if _llm else 'Dependency / db tier'}:")
        print(final_result.get("dependency_result", "No results"))
        print(f"\n{'Cache' if _llm else 'Cache tier'}:")
        print(final_result.get("cache_result", "No results"))
        
    except Exception as e:
        print(f"Error during analysis: {e}")
        import traceback
        traceback.print_exc()
    
    # Optionally save graph structure
    if show_graph:
        print("\n" + "=" * 80)
        print("Graph Structure (Mermaid Diagram)")
        print("=" * 80)
        mermaid_diagram = compiled_graph.get_graph().draw_mermaid()
        print(mermaid_diagram)
        
        graph_file = Path(__file__).parent / "graph_structure.mmd"
        with open(graph_file, "w", encoding="utf-8") as f:
            f.write(mermaid_diagram)
        print(f"\nGraph saved to {graph_file}")
        print("You can view it at: https://mermaid.live/")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Multi-Layer LangGraph Log Analysis")
    parser.add_argument(
        "--scenario",
        type=str,
        default=DEFAULT_SCENARIO,
        help=f"Scenario folder under backend/data/logs/ (default: {DEFAULT_SCENARIO}; LLMops-only rotation in API)",
    )
    parser.add_argument(
        "--stream",
        action="store_true",
        help="Stream results to see each layer execution"
    )
    parser.add_argument(
        "--show-graph",
        action="store_true",
        help="Show and save graph structure as Mermaid diagram"
    )
    
    args = parser.parse_args()
    
    main(scenario=args.scenario, stream=args.stream, show_graph=args.show_graph)


