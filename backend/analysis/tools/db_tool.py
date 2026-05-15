"""
Dependency-tier RAG: Foundry, vector search, backing model, legacy DB KB (legacy module: db_tool).
"""
import os
from typing import Annotated, List

from langchain_core.tools import tool
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_community.document_loaders import DirectoryLoader, TextLoader
from langchain_openai.embeddings import OpenAIEmbeddings
from langchain_community.vectorstores import Qdrant
from langchain_openai import ChatOpenAI
from langgraph.graph import START, StateGraph
from typing_extensions import TypedDict
from langchain_core.documents import Document


class DependencyLogAnalysisState(TypedDict):
    log_input: str
    context: List[Document]
    analysis_result: str


def _load_kb_docs(backend_dir: str, kb_subdirs: List[str]) -> List[Document]:
    kb_root = os.path.join(backend_dir, "data", "knowledge_base")
    all_docs: List[Document] = []
    for name in kb_subdirs:
        path = os.path.join(kb_root, name)
        if not os.path.isdir(path):
            continue
        loader = DirectoryLoader(
            path,
            glob="**/*.md",
            loader_cls=TextLoader,
            loader_kwargs={"encoding": "utf-8"},
        )
        batch = loader.load()
        all_docs.extend([d for d in batch if d.page_content and d.page_content.strip()])
    if not all_docs:
        raise FileNotFoundError(
            f"No knowledge base markdown found. Tried under {kb_root}: {kb_subdirs}"
        )
    return all_docs


def create_dependency_rag_tool():
    """
    RAG for merged dependency logs (Foundry, vector search, backing OpenAI, classic DB).
    KB folders (first match wins per folder; all non-empty folders are merged): Foundry, vector, DB.
    """
    current_file = os.path.abspath(__file__)
    tools_dir = os.path.dirname(current_file)
    analysis_dir = os.path.dirname(tools_dir)
    backend_dir = os.path.dirname(analysis_dir)

    dep_docs = _load_kb_docs(
        backend_dir,
        ["azure_ai_foundry", "vector_search", "db"],
    )

    embeddings = OpenAIEmbeddings(model="text-embedding-3-small", chunk_size=100)
    vectorstore = Qdrant.from_documents(dep_docs, embeddings, location=":memory:", batch_size=10)
    retriever = vectorstore.as_retriever(search_kwargs={"k": 5})

    prompt = ChatPromptTemplate.from_messages(
        [
            (
                "system",
                "You are a **dependency-tier** analyst for LLM platforms: **Azure AI Foundry**, "
                "**vector search** (e.g. Azure AI Search), and **backing model capacity** / classic DB signals. "
                "Correlate 429/quota, index errors, and operator-only backing resource logs.",
            ),
            (
                "human",
                "Analyze the logs carefully:\n\nLogs:\n{query}\n\nContext:\n{context}\n\n"
                "Identify errors vs healthy patterns and suggest remediation.",
            ),
        ]
    )

    llm = ChatOpenAI(model="gpt-4o-mini", max_retries=6)
    chain = prompt | llm | StrOutputParser()

    def retrieve_log_context(state: DependencyLogAnalysisState):
        log_input = state["log_input"]
        query_text = log_input[:2000] if len(log_input) > 2000 else log_input
        retrieved_docs = retriever.invoke(query_text)
        return {"context": retrieved_docs}

    def analyze_log(state: DependencyLogAnalysisState):
        context_text = (
            "\n\n".join([d.page_content for d in state["context"]]) if state["context"] else "No similar incidents."
        )
        log_input = state["log_input"]
        query_text = log_input[:5000] if len(log_input) > 5000 else log_input
        analysis_result = chain.invoke({"query": query_text, "context": context_text})
        return {"analysis_result": analysis_result}

    graph = StateGraph(DependencyLogAnalysisState)
    graph.add_sequence([retrieve_log_context, analyze_log])
    graph.add_edge(START, "retrieve_log_context")
    compiled_analyzer = graph.compile()

    @tool
    def analyze_dependency_logs(
        query: Annotated[str, "Foundry / vector / backing / DB dependency log lines to analyze"],
    ):
        """RAG over Foundry, vector search, and related dependency runbooks."""
        result = compiled_analyzer.invoke({"log_input": query})
        return result["analysis_result"]

    return analyze_dependency_logs


create_db_rag_tool = create_dependency_rag_tool
