"""
ingest.py — Phase 1: Data Ingestion Pipeline
AI-Powered Financial Analyst RAG System

This script:
  1. Loads all PDF files from the `data/` directory using PyPDFDirectoryLoader.
  2. Splits the extracted text into overlapping chunks using RecursiveCharacterTextSplitter.
  3. Logs the number of source documents loaded and chunks created.

Usage:
    python ingest.py
"""

import os
import sys
import logging

from langchain_community.document_loaders import PyPDFDirectoryLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
DATA_DIR = os.path.join(os.path.dirname(__file__), "data")
CHUNK_SIZE = 1000       # characters per chunk
CHUNK_OVERLAP = 200     # overlap to maintain context across chunk boundaries

# ---------------------------------------------------------------------------
# Logging setup
# ---------------------------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Pipeline functions
# ---------------------------------------------------------------------------

def load_documents(data_dir: str):
    """
    Load all PDF files from the given directory.

    Args:
        data_dir: Path to the directory containing PDF files.

    Returns:
        A list of LangChain Document objects, one per PDF page.

    Raises:
        FileNotFoundError: If the data directory does not exist.
    """
    if not os.path.isdir(data_dir):
        logger.error("Data directory not found: %s", data_dir)
        raise FileNotFoundError(
            f"Data directory '{data_dir}' does not exist. "
            "Please create it and add your PDF files."
        )

    logger.info("Loading PDFs from: %s", data_dir)
    loader = PyPDFDirectoryLoader(data_dir)
    documents = loader.load()
    return documents


def split_documents(documents: list, chunk_size: int = CHUNK_SIZE, chunk_overlap: int = CHUNK_OVERLAP):
    """
    Split a list of documents into smaller chunks.

    Args:
        documents:     List of LangChain Document objects.
        chunk_size:    Maximum number of characters per chunk.
        chunk_overlap: Number of characters to overlap between consecutive chunks
                       (preserves financial context at chunk boundaries).

    Returns:
        A list of chunked LangChain Document objects.
    """
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        length_function=len,
        add_start_index=True,   # stores start character position in metadata
    )
    chunks = splitter.split_documents(documents)
    return chunks


def run_ingestion_pipeline():
    """
    Orchestrates the full ingestion pipeline:
      Load → Split → Log stats
    """
    logger.info("=" * 60)
    logger.info("  AI Financial Analyst — Data Ingestion Pipeline")
    logger.info("=" * 60)

    # -- Stage 1: Load --------------------------------------------
    logger.info("Stage 1/2 -> Loading documents ...")
    documents = load_documents(DATA_DIR)

    pdf_sources = set(doc.metadata.get("source", "") for doc in documents)
    print(f"\n[OK] Loaded {len(pdf_sources)} source PDF file(s) "
          f"-> {len(documents)} page(s) extracted.\n")

    if not documents:
        logger.warning(
            "No PDFs found in '%s'. "
            "Add financial PDF reports and re-run ingest.py.",
            DATA_DIR,
        )
        logger.info("Pipeline finished -> nothing to chunk.")
        return [], []

    # -- Stage 2: Split -------------------------------------------
    logger.info(
        "Stage 2/2 -> Splitting into chunks "
        "(size=%d chars, overlap=%d chars) ...",
        CHUNK_SIZE,
        CHUNK_OVERLAP,
    )
    chunks = split_documents(documents)

    print(f"[OK] Created {len(chunks)} chunk(s) from {len(documents)} page(s).")
    print(f"   - Chunk size    : {CHUNK_SIZE} characters")
    print(f"   - Chunk overlap : {CHUNK_OVERLAP} characters\n")

    # ── Summary ──────────────────────────────────────────────────
    logger.info("-" * 60)
    logger.info("Ingestion summary:")
    logger.info("  Source PDFs : %d", len(pdf_sources))
    logger.info("  Pages loaded: %d", len(documents))
    logger.info("  Chunks made : %d", len(chunks))
    logger.info("-" * 60)
    logger.info("Stage 2 complete. Chunks are ready for embedding.")

    return documents, chunks


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    try:
        docs, text_chunks = run_ingestion_pipeline()
        sys.exit(0)
    except FileNotFoundError as exc:
        logger.error(str(exc))
        sys.exit(1)
    except Exception as exc:
        logger.exception("Unexpected error during ingestion: %s", exc)
        sys.exit(1)
