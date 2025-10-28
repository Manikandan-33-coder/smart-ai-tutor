# rag_index.py
import os
import faiss
import numpy as np
from sentence_transformers import SentenceTransformer
from typing import List, Tuple
from docs_loader import load_text_documents

# Load embedding model name from environment (or use default)
MODEL_NAME = os.getenv("EMBED_MODEL", "all-mpnet-base-v2")

class RAGIndex:
    def __init__(self, model_name: str = MODEL_NAME):
        """
        Initialize the RAG index using SentenceTransformer and FAISS.
        """
        print(f"🔍 Loading embedding model: {model_name}")
        self.model = SentenceTransformer(model_name)
        self.dim = self.model.get_sentence_embedding_dimension()

        # Create FAISS index for cosine similarity search
        self.index = faiss.IndexFlatIP(self.dim)
        self.doc_texts: List[str] = []
        self.embeddings: np.ndarray = np.empty((0, self.dim), dtype=np.float32)

    def chunk_text(self, text: str, chunk_size: int = 1500, overlap: int = 100) -> List[str]:
        """
        Split long text into smaller overlapping chunks for better context retrieval.
        """
        if len(text) <= chunk_size:
            return [text]

        chunks = []
        start = 0
        while start < len(text):
            end = start + chunk_size
            chunks.append(text[start:end])
            start = end - overlap  # small overlap between chunks
        return chunks

    def build(self, docs: List[dict]):
        """
        Builds a FAISS index from a list of documents.
        """
        if not docs:
            print("⚠️ No documents found to index.")
            return

        # Collect all texts and split into chunks
        all_chunks = []
        for d in docs:
            text = d.get("text", "").strip()
            if not text:
                continue
            chunks = self.chunk_text(text)
            all_chunks.extend(chunks)

        self.doc_texts = all_chunks
        print(f"📚 Building FAISS index for {len(all_chunks)} text chunks...")

        # Encode all chunks into embeddings
        embs = self.model.encode(all_chunks, convert_to_numpy=True, show_progress_bar=True)
        faiss.normalize_L2(embs)

        # Create a new FAISS index and add embeddings
        self.index = faiss.IndexFlatIP(embs.shape[1])
        self.index.add(embs)
        self.embeddings = embs

        print(f"✅ Index built successfully! Chunks: {len(all_chunks)}, Dim: {embs.shape[1]}")

    def query(self, query_text: str, k: int = 3) -> List[Tuple[float, str]]:
        """
        Search the FAISS index for the most similar documents to the query.
        Returns a list of (similarity_score, document_text) tuples.
        """
        if not hasattr(self, "index") or self.index.ntotal == 0:
            raise ValueError("❌ Index is empty. Please build the index first.")

        # Encode and normalize the query embedding
        q_emb = self.model.encode([query_text], convert_to_numpy=True)
        faiss.normalize_L2(q_emb)

        # Perform search
        D, I = self.index.search(q_emb, k)
        results = []
        for score, idx in zip(D[0], I[0]):
            if idx < 0 or idx >= len(self.doc_texts):
                continue
            results.append((float(score), self.doc_texts[idx]))

        print(f"🔎 Retrieved top {len(results)} chunks for query: “{query_text}”")
        return results

# -------------------- Singleton Helper --------------------
_index: RAGIndex = None

def get_index() -> RAGIndex:
    """
    Returns a singleton instance of RAGIndex.
    Automatically loads and builds index on first call.
    """
    global _index
    if _index is None:
        print("🧠 Initializing RAG index...")
        docs = load_text_documents()
        _index = RAGIndex()
        _index.build(docs)
    return _index
