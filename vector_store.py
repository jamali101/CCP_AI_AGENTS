"""
vector_store.py — Phase 2: Embedding and Storage
AI-Powered Financial Analyst RAG System

This module:
  1. Configures a persistent ChromaDB client (saves to chroma_db/).
  2. Uses HuggingFace all-MiniLM-L6-v2 via sentence-transformers for embeddings.
  3. create_vector_db()  — pulls chunks from ingest.py, embeds, and upserts them.
  4. query_vector_db()   — semantic similarity search, returns top-k chunks.

Usage:
    python vector_store.py                 # build DB + run demo query
    python vector_store.py --query "..."   # query an existing DB
"""

import os
import sys
import logging
import argparse

# ---------------------------------------------------------------------------
# Redirect HuggingFace model cache to E: drive (C: is full)
# Must be set BEFORE importing sentence-transformers / chromadb
# ---------------------------------------------------------------------------
os.environ.setdefault("HF_HOME",                    r"E:\hf_cache")
os.environ.setdefault("TRANSFORMERS_CACHE",          r"E:\hf_cache\hub")
os.environ.setdefault("SENTENCE_TRANSFORMERS_HOME",  r"E:\hf_cache\sentence_transformers")
os.environ.setdefault("PYTHONIOENCODING",            "utf-8")

import chromadb
from chromadb.utils.embedding_functions import SentenceTransformerEmbeddingFunction

# ---------------------------------------------------------------------------
# Add project root to path so ingest.py can be imported as a module
# ---------------------------------------------------------------------------
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from ingest import run_ingestion_pipeline  # noqa: E402

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
CHROMA_DB_DIR    = os.path.join(PROJECT_ROOT, "chroma_db")
COLLECTION_NAME  = "financial_documents"
EMBEDDING_MODEL  = "all-MiniLM-L6-v2"
EMBED_BATCH_SIZE = 64          # chunks per embedding batch
UPSERT_BATCH_SIZE = 100        # chunks per ChromaDB upsert batch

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
# Internal helpers
# ---------------------------------------------------------------------------

def _get_embedding_function() -> SentenceTransformerEmbeddingFunction:
    """Return a ChromaDB-compatible embedding function using all-MiniLM-L6-v2."""
    logger.info("Loading embedding model: %s", EMBEDDING_MODEL)
    return SentenceTransformerEmbeddingFunction(
        model_name=EMBEDDING_MODEL,
        device="cpu",          # change to "cuda" if GPU available
        normalize_embeddings=True,
    )


def _get_collection(client: chromadb.PersistentClient,
                    ef: SentenceTransformerEmbeddingFunction):
    """Get-or-create the ChromaDB collection with cosine similarity space."""
    return client.get_or_create_collection(
        name=COLLECTION_NAME,
        embedding_function=ef,
        metadata={"hnsw:space": "cosine"},
    )


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def create_vector_db(force_rebuild: bool = False) -> chromadb.Collection | None:
    """
    Build (or rebuild) the ChromaDB vector store from PDF chunks.

    Steps:
      1. Run the ingestion pipeline (loads PDFs -> splits into chunks).
      2. Connect to / create the persistent ChromaDB collection.
      3. Embed each chunk with all-MiniLM-L6-v2.
      4. Upsert into ChromaDB in batches.

    Args:
        force_rebuild: If True, delete the existing collection before rebuilding.

    Returns:
        The populated ChromaDB Collection, or None if no chunks were produced.
    """
    logger.info("=" * 60)
    logger.info("  Phase 2 — Building Vector DB")
    logger.info("=" * 60)

    # ── Stage 1: Ingest ──────────────────────────────────────────
    _, chunks = run_ingestion_pipeline()

    if not chunks:
        logger.warning(
            "No text chunks produced. Drop PDFs into the data/ folder "
            "and re-run create_vector_db()."
        )
        return None

    # ── Stage 2: ChromaDB client ─────────────────────────────────
    os.makedirs(CHROMA_DB_DIR, exist_ok=True)
    client = chromadb.PersistentClient(path=CHROMA_DB_DIR)
    ef     = _get_embedding_function()

    if force_rebuild:
        try:
            client.delete_collection(COLLECTION_NAME)
            logger.info("Existing collection deleted (force_rebuild=True).")
        except Exception:
            pass  # collection didn't exist yet

    collection = _get_collection(client, ef)
    existing   = collection.count()
    logger.info(
        "Collection '%s' — existing chunks: %d", COLLECTION_NAME, existing
    )

    # ── Stage 3: Prepare documents ───────────────────────────────
    ids        = []
    documents  = []
    metadatas  = []

    for i, chunk in enumerate(chunks):
        ids.append(f"chunk_{i}")
        documents.append(chunk.page_content)
        metadatas.append({
            "source":      chunk.metadata.get("source",      "unknown"),
            "page":        str(chunk.metadata.get("page",         0)),
            "start_index": str(chunk.metadata.get("start_index",  0)),
        })

    # ── Stage 4: Upsert in batches ───────────────────────────────
    total  = len(ids)
    logger.info("Embedding and upserting %d chunks (batch=%d)...",
                total, UPSERT_BATCH_SIZE)

    for start in range(0, total, UPSERT_BATCH_SIZE):
        end   = min(start + UPSERT_BATCH_SIZE, total)
        batch = end - start
        collection.upsert(
            ids       = ids[start:end],
            documents = documents[start:end],
            metadatas = metadatas[start:end],
        )
        logger.info("  Upserted chunks %d-%d (%d/%d total)",
                    start, end - 1, end, total)

    final_count = collection.count()
    print(f"\n[OK] Vector DB ready — {final_count} chunk(s) stored in '{CHROMA_DB_DIR}'")
    print(f"     Collection  : {COLLECTION_NAME}")
    print(f"     Embed model : {EMBEDDING_MODEL}")
    print(f"     Persist dir : {CHROMA_DB_DIR}\n")

    return collection


def query_vector_db(query: str, k: int = 5) -> list[dict]:
    """
    Perform a semantic similarity search against the vector database.

    Args:
        query: The user's natural-language question.
        k:     Number of top results to return (default 5).

    Returns:
        A list of dicts, each with keys:
          - rank           (int)   position in result list
          - content        (str)   matched text chunk
          - source         (str)   originating PDF filename
          - page           (str)   page number within the PDF
          - similarity     (float) cosine similarity score (0-1, higher = better)
    """
    client = chromadb.PersistentClient(path=CHROMA_DB_DIR)
    ef     = _get_embedding_function()

    collection = _get_collection(client, ef)
    count      = collection.count()

    if count == 0:
        logger.warning("Vector DB is empty. Run create_vector_db() first.")
        return []

    n_results = min(k, count)
    logger.info(
        "Querying collection '%s' (top-%d of %d chunks): \"%s\"",
        COLLECTION_NAME, n_results, count, query,
    )

    results = collection.query(
        query_texts=[query],
        n_results=n_results,
        include=["documents", "metadatas", "distances"],
    )

    hits = []
    for rank, (doc, meta, dist) in enumerate(
        zip(results["documents"][0],
            results["metadatas"][0],
            results["distances"][0]),
        start=1,
    ):
        hits.append({
            "rank":       rank,
            "content":    doc,
            "source":     os.path.basename(meta.get("source", "unknown")),
            "page":       meta.get("page", "N/A"),
            "similarity": round(1.0 - dist, 4),   # cosine dist -> similarity
        })

    return hits


def _print_results(hits: list[dict], query: str) -> None:
    """Pretty-print query results to the console."""
    print(f'\n{"=" * 60}')
    print(f'  Query: "{query}"')
    print(f'{"=" * 60}')

    if not hits:
        print("  No results found. Make sure the vector DB has been built.\n")
        return

    for h in hits:
        print(f"\n  Rank #{h['rank']}  |  similarity: {h['similarity']:.4f}")
        print(f"  Source: {h['source']}  |  Page: {h['page']}")
        print(f"  {'-' * 54}")
        # Trim long content for console display
        snippet = h["content"][:400].replace("\n", " ")
        if len(h["content"]) > 400:
            snippet += " ..."
        print(f"  {snippet}")

    print(f'\n{"=" * 60}\n')


def _inject_demo_data(collection: chromadb.Collection) -> None:
    """
    Insert a small set of synthetic financial text chunks so the
    query function can be demonstrated even when data/ has no PDFs.
    Only runs when the collection is empty.
    """
    if collection.count() > 0:
        return

    logger.info("No real data found — injecting synthetic demo chunks for testing.")

    demo_docs = [
        ("Revenue for Q3 2024 reached $4.2 billion, a 12% year-over-year increase. "
         "Operating income grew to $1.1 billion driven by strong cloud services demand "
         "and cost-optimisation initiatives in the enterprise division."),

        ("Net profit margin improved to 18.3% in FY2024, up from 15.7% in FY2023. "
         "The management attributed this improvement to higher gross margins in the "
         "software segment and a reduction in sales & marketing spend as a percentage of revenue."),

        ("Total debt as of December 2024 stands at $8.6 billion, with a Debt-to-Equity "
         "ratio of 0.42. The company maintains a strong liquidity position with $3.1 billion "
         "in cash and cash equivalents and an undrawn revolving credit facility of $2 billion."),

        ("Free cash flow for the fiscal year was $2.8 billion, up 22% from the prior year. "
         "Capital expenditure increased to $900 million, primarily allocated to data-centre "
         "expansion and semiconductor R&D programmes targeting AI workloads."),

        ("The board declared a quarterly dividend of $0.38 per share, representing a 9% "
         "increase from the prior quarter. The company also announced a share buyback programme "
         "of up to $1.5 billion over the next 18 months, signalling management confidence."),

        ("Risk factors include exposure to macroeconomic slowdowns, foreign exchange volatility "
         "in key markets (EUR, JPY, GBP), and regulatory changes related to data privacy laws "
         "across EU jurisdictions which could increase compliance costs by an estimated $50-80 million."),

        ("The earnings per share (EPS) for Q4 2024 was $1.84, beating analyst consensus of "
         "$1.71 by 7.6%. On a full-year basis diluted EPS came in at $6.92, which represents "
         "a 14% year-over-year growth, comfortably above the 10% guidance provided in January 2024."),
    ]

    ids       = [f"demo_{i}" for i in range(len(demo_docs))]
    metadatas = [{"source": "demo_synthetic.pdf", "page": str(i), "start_index": "0"}
                 for i in range(len(demo_docs))]

    collection.upsert(ids=ids, documents=demo_docs, metadatas=metadatas)
    logger.info("Injected %d synthetic financial demo chunks.", len(demo_docs))


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Phase 2: Build or query the financial RAG vector store."
    )
    parser.add_argument(
        "--query", "-q",
        type=str,
        default=None,
        help="Run a semantic search query against an existing DB.",
    )
    parser.add_argument(
        "--rebuild",
        action="store_true",
        help="Force-delete and rebuild the vector DB from scratch.",
    )
    parser.add_argument(
        "--top-k", "-k",
        type=int,
        default=5,
        help="Number of results to return (default: 5).",
    )
    args = parser.parse_args()

    # ── Build mode ───────────────────────────────────────────────
    if args.query is None or args.rebuild:
        collection = create_vector_db(force_rebuild=args.rebuild)

        # If data/ is empty, inject demo data so the query demo still works
        if collection is None:
            logger.info("Setting up demo collection for testing...")
            os.makedirs(CHROMA_DB_DIR, exist_ok=True)
            client     = chromadb.PersistentClient(path=CHROMA_DB_DIR)
            ef         = _get_embedding_function()
            collection = _get_collection(client, ef)

        _inject_demo_data(collection)

        # Always run a demo query after building
        demo_query = "What is the company's revenue growth and profit margin?"
        print(f"\n[Demo Query] Running test query to verify ChromaDB is working...")
        hits = query_vector_db(demo_query, k=args.top_k)
        _print_results(hits, demo_query)

    # ── Query-only mode ──────────────────────────────────────────
    else:
        hits = query_vector_db(args.query, k=args.top_k)
        _print_results(hits, args.query)

    sys.exit(0)
