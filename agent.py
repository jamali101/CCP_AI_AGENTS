"""
agent.py — Phase 3: LLM Integration and Result Generation
AI-Powered Financial Analyst RAG System

This module:
  1. Loads environment variables from a .env file (GOOGLE_API_KEY).
  2. Initialises the Gemini LLM via LangChain's ChatGoogleGenerativeAI.
  3. Builds a modern LCEL (LangChain Expression Language) RAG chain with a
     strict "Senior Financial Analyst" system prompt that prohibits hallucination.
  4. Exposes:
       - ask_question(question, k=5)          — single-turn Q&A
       - generate_result_sheet(company_name)  — structured 4-section Markdown report

Usage (standalone test):
    python agent.py
"""

import os
import sys
import logging
import textwrap

# ---------------------------------------------------------------------------
# 1. Environment variables — load from .env BEFORE any Google SDK import
# ---------------------------------------------------------------------------
from dotenv import load_dotenv

load_dotenv()  # reads .env in the project root
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")

if not GOOGLE_API_KEY:
    raise EnvironmentError(
        "GOOGLE_API_KEY not found. "
        "Create a .env file in the project root with:\n"
        "    GOOGLE_API_KEY=your_google_api_key_here"
    )

# ---------------------------------------------------------------------------
# HuggingFace / ChromaDB cache dirs — must be set before importing vector_store
# ---------------------------------------------------------------------------
os.environ.setdefault("HF_HOME",                   r"E:\hf_cache")
os.environ.setdefault("TRANSFORMERS_CACHE",         r"E:\hf_cache\hub")
os.environ.setdefault("SENTENCE_TRANSFORMERS_HOME", r"E:\hf_cache\sentence_transformers")
os.environ.setdefault("PYTHONIOENCODING",           "utf-8")

# ---------------------------------------------------------------------------
# 2. LangChain LCEL imports (modern, no deprecated langchain.chains)
# ---------------------------------------------------------------------------
from langchain_google_genai import ChatGoogleGenerativeAI          # noqa: E402
from langchain_core.prompts import ChatPromptTemplate              # noqa: E402
from langchain_core.output_parsers import StrOutputParser          # noqa: E402
from langchain_core.runnables import RunnablePassthrough           # noqa: E402
from langchain_chroma import Chroma                                # noqa: E402
from langchain_community.embeddings import HuggingFaceEmbeddings   # noqa: E402

# ---------------------------------------------------------------------------
# Local imports
# ---------------------------------------------------------------------------
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from vector_store import CHROMA_DB_DIR, COLLECTION_NAME, EMBEDDING_MODEL  # noqa: E402

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
LLM_MODEL   = "gemini-2.5-flash"  # current stable model; swap to gemini-2.5-pro for deeper analysis
LLM_TEMP    = 0.1                  # near-deterministic — prevents creative hallucination
RETRIEVER_K = 5                    # default top-k chunks retrieved per query

# ---------------------------------------------------------------------------
# 3. Senior Financial Analyst system prompt
# ---------------------------------------------------------------------------
ANALYST_SYSTEM = textwrap.dedent("""\
    You are a Senior Financial Analyst with 20 years of experience in equity
    research, corporate finance, and risk assessment.

    STRICT RULES — follow these at all times:
    1. Only answer based on the CONTEXT provided below from the financial documents.
    2. If the answer is NOT in the context, say:
       "I do not have enough information in the provided documents to answer this."
    3. NEVER hallucinate financial figures, percentages, dates, or company names.
    4. When citing data, reference the source document and page number if available.
    5. Be concise, precise, and professional in tone.
""")

QA_PROMPT = ChatPromptTemplate.from_messages([
    ("system", ANALYST_SYSTEM + "\n\nContext from financial documents:\n{context}"),
    ("human",  "{question}"),
])

# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _get_vectorstore() -> Chroma:
    """Connect to the existing ChromaDB collection built by vector_store.py."""
    logger.info("Connecting to ChromaDB at: %s", CHROMA_DB_DIR)
    embeddings = HuggingFaceEmbeddings(
        model_name=EMBEDDING_MODEL,
        model_kwargs={"device": "cpu"},
        encode_kwargs={"normalize_embeddings": True},
    )
    vs = Chroma(
        collection_name=COLLECTION_NAME,
        persist_directory=CHROMA_DB_DIR,
        embedding_function=embeddings,
    )
    count = vs._collection.count()
    logger.info(
        "ChromaDB collection '%s' loaded — %d chunk(s) available.",
        COLLECTION_NAME, count,
    )
    if count == 0:
        logger.warning(
            "Vector DB is empty! Run 'python vector_store.py' first to build the database."
        )
    return vs


def _get_llm() -> ChatGoogleGenerativeAI:
    """Return a configured Gemini LLM instance."""
    logger.info("Initialising Gemini LLM: %s (temp=%.1f)", LLM_MODEL, LLM_TEMP)
    return ChatGoogleGenerativeAI(
        model=LLM_MODEL,
        temperature=LLM_TEMP,
        google_api_key=GOOGLE_API_KEY,
    )


def _format_docs(docs) -> str:
    """Concatenate retrieved documents into a single context string."""
    parts = []
    for doc in docs:
        src  = os.path.basename(doc.metadata.get("source", "unknown"))
        page = doc.metadata.get("page", "N/A")
        parts.append(f"[{src} — Page {page}]\n{doc.page_content}")
    return "\n\n".join(parts)


# ---------------------------------------------------------------------------
# 4. Public API — ask_question
# ---------------------------------------------------------------------------

def ask_question(question: str, k: int = RETRIEVER_K) -> dict:
    """
    Ask a single financial question and get an answer grounded in the documents.

    Args:
        question: Natural-language question from the user.
        k:        Number of context chunks to retrieve (default 5).

    Returns:
        A dict with:
            - "answer"   (str)  — the LLM's response
            - "sources"  (list) — list of dicts with 'source', 'page', 'content'
    """
    logger.info("ask_question | k=%d | query: %s", k, question)

    vs       = _get_vectorstore()
    llm      = _get_llm()
    retriever = vs.as_retriever(search_type="similarity", search_kwargs={"k": k})

    # Modern LCEL chain: retrieve → format → prompt → LLM → parse
    rag_chain = (
        {"context": retriever | _format_docs, "question": RunnablePassthrough()}
        | QA_PROMPT
        | llm
        | StrOutputParser()
    )

    answer = rag_chain.invoke(question)

    # Collect source metadata separately for display
    source_docs = retriever.invoke(question)
    sources = [
        {
            "source":  os.path.basename(doc.metadata.get("source",  "unknown")),
            "page":    doc.metadata.get("page", "N/A"),
            "content": doc.page_content[:300] + ("..." if len(doc.page_content) > 300 else ""),
        }
        for doc in source_docs
    ]

    return {"answer": answer, "sources": sources}


# ---------------------------------------------------------------------------
# 5. Public API — generate_result_sheet
# ---------------------------------------------------------------------------

RESULT_SHEET_TEMPLATE = textwrap.dedent("""\
    You are a Senior Financial Analyst. Using ONLY the context provided, produce
    a comprehensive, highly structured Markdown report about **{company_name}**.

    The report MUST contain exactly these four sections in this order:

    ## 1. Executive Summary
    ## 2. Key Market Risks
    ## 3. Strategic Tech Initiatives
    ## 4. Financial Health Indicators

    Rules:
    - Each section must use the ## heading exactly as shown above.
    - Use bullet points inside each section.
    - For "Financial Health Indicators", present data in a Markdown table where possible.
    - NEVER hallucinate figures, dates, or facts not present in the context.
    - If a section cannot be filled, write: "Insufficient data in the provided documents."
    - End with a horizontal rule and a "Sources" section listing document names and pages.

    Context from financial documents:
    ---
    {context}
    ---

    Generate the full Markdown report now:
""")

RESULT_SHEET_PROMPT = ChatPromptTemplate.from_messages([
    ("human", RESULT_SHEET_TEMPLATE),
])


def generate_result_sheet(company_name: str, k: int = 10) -> str:
    """
    Query the vector database for comprehensive data on a company and generate
    a structured 4-section Markdown report using Gemini.

    The report contains exactly:
        1. Executive Summary
        2. Key Market Risks
        3. Strategic Tech Initiatives
        4. Financial Health Indicators

    Args:
        company_name: Name of the company to analyse (used as the search query).
        k:            Number of context chunks to retrieve (default 10 for richer context).

    Returns:
        A Markdown-formatted string containing the full analysis report.
    """
    logger.info("generate_result_sheet | company: %s | k=%d", company_name, k)

    vs = _get_vectorstore()
    docs = vs.similarity_search(
        query=(
            f"financial analysis executive summary risks strategy "
            f"performance {company_name}"
        ),
        k=k,
    )

    if not docs:
        return (
            f"# Financial Analysis Report — {company_name}\n\n"
            "**Error:** No relevant documents were found in the vector database.\n"
            "Please run `python vector_store.py` to build the database first.\n"
        )

    context_str = _format_docs(docs)
    logger.info(
        "Calling Gemini to generate result sheet (%d chars of context)...",
        len(context_str),
    )

    llm = _get_llm()
    chain = RESULT_SHEET_PROMPT | llm | StrOutputParser()
    report = chain.invoke({"company_name": company_name, "context": context_str})

    logger.info("Result sheet generated successfully (%d chars).", len(report))
    return report


# ---------------------------------------------------------------------------
# Entry point — standalone smoke test
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    print("\n" + "=" * 60)
    print("  Phase 3 — Agent Smoke Test")
    print("=" * 60)

    # --- Test 1: Single Q&A ---
    test_question = "What is the company's revenue growth and profit margin?"
    print(f"\n[Test 1] ask_question()\nQuery: {test_question}\n")
    result = ask_question(test_question, k=4)
    print(f"Answer:\n{result['answer']}")
    if result["sources"]:
        print("\nSources used:")
        for s in result["sources"]:
            print(f"  • {s['source']} (Page {s['page']})")

    # --- Test 2: Result Sheet ---
    print("\n" + "-" * 60)
    test_company = "the company"  # generic — matches the synthetic demo data
    print(f"\n[Test 2] generate_result_sheet('{test_company}')\n")
    report = generate_result_sheet(test_company, k=7)
    print(report)

    print("\n" + "=" * 60)
    print("  Phase 3 smoke test complete.")
    print("=" * 60)
    sys.exit(0)
