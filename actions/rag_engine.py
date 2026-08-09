"""
rag_engine.py — JANU AI Retrieval-Augmented Generation (RAG) System
Ingests documents from knowledge_docs/, chunks text, computes hybrid TF-IDF + Fuzzy similarity,
retrieves relevant context, and synthesizes answers (Offline or via LLM).
"""

import os
import sys
import glob
import math
import re
from collections import Counter
from rapidfuzz import fuzz

if getattr(sys, 'frozen', False):
    BASE_DIR = os.path.dirname(sys.executable)
else:
    BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

KNOWLEDGE_DIR = os.path.join(BASE_DIR, "knowledge_docs")


class DocumentChunk:
    def __init__(self, text: str, source: str, chunk_id: int):
        self.text = text.strip()
        self.source = source
        self.chunk_id = chunk_id

    def __repr__(self):
        return f"<Chunk {self.source}#{self.chunk_id}>"


class RAGEngine:
    """
    RAG Engine that manages document indexing, semantic vector search,
    context retrieval, and answer synthesis.
    """

    def __init__(self, doc_dir: str = None):
        self.doc_dir = doc_dir or KNOWLEDGE_DIR
        self.chunks: list[DocumentChunk] = []
        self.vocab: dict[str, int] = {}
        self.idf: dict[str, float] = {}
        self.chunk_vectors: list[dict[str, float]] = []
        self._ensure_doc_dir()
        self.reload_documents()

    def _ensure_doc_dir(self):
        if not os.path.exists(self.doc_dir):
            os.makedirs(self.doc_dir, exist_ok=True)

    def reload_documents(self):
        """Scans knowledge_docs/ folder and builds TF-IDF index."""
        self.chunks = []
        if not os.path.exists(self.doc_dir):
            return

        files = []
        for ext in ("*.txt", "*.md", "*.pdf", "*.docx", "*.xlsx", "*.csv"):
            files.extend(glob.glob(os.path.join(self.doc_dir, ext)))

        for file_path in files:
            source = os.path.basename(file_path)
            text = self._read_file(file_path)
            if not text:
                continue

            # Split document into ~350 char chunks with ~50 char overlap
            file_chunks = self._chunk_text(text, source)
            self.chunks.extend(file_chunks)

        self._build_tfidf_index()
        print(f"[RAG] Indexed {len(self.chunks)} chunks from {len(files)} files in {os.path.basename(self.doc_dir)}")

    def _read_file(self, path: str) -> str:
        """Reads text from .txt, .md, .pdf, .docx, .xlsx, .csv."""
        ext = os.path.splitext(path)[1].lower()

        if ext in (".txt", ".md"):
            for enc in ("utf-8", "cp1252", "latin-1"):
                try:
                    with open(path, "r", encoding=enc) as f:
                        return f.read()
                except Exception:
                    continue
            return ""

        elif ext == ".pdf":
            try:
                import fitz  # PyMuPDF
                doc = fitz.open(path)
                text_parts = [page.get_text("text") for page in doc]
                return "\n".join(text_parts)
            except Exception as e:
                print(f"[RAG] PDF read error ({path}): {e}")
                return ""

        elif ext == ".docx":
            try:
                import docx
                doc = docx.Document(path)
                return "\n".join([p.text for p in doc.paragraphs if p.text])
            except Exception as e:
                print(f"[RAG] DOCX read error ({path}): {e}")
                return ""

        elif ext in (".xlsx", ".csv"):
            try:
                import pandas as pd
                if ext == ".csv":
                    df = pd.read_csv(path)
                else:
                    df = pd.read_excel(path)
                return df.astype(str).to_string()
            except Exception as e:
                print(f"[RAG] Excel/CSV read error ({path}): {e}")
                return ""

        return ""

    def _chunk_text(self, text: str, source: str, chunk_size: int = 350, overlap: int = 50) -> list[DocumentChunk]:
        """Splits long text into overlapping chunks."""
        text = text.replace("\r", "")
        paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
        chunks = []
        chunk_id = 0

        current_str = ""
        for p in paragraphs:
            if len(current_str) + len(p) <= chunk_size:
                current_str += ("\n" + p) if current_str else p
            else:
                if current_str:
                    chunks.append(DocumentChunk(current_str, source, chunk_id))
                    chunk_id += 1
                current_str = p

        if current_str:
            chunks.append(DocumentChunk(current_str, source, chunk_id))

        return chunks

    def _tokenize(self, text: str) -> list[str]:
        """Tokenize words for both Tamil and English."""
        words = re.findall(r"\w+", text.lower(), re.UNICODE)
        return [w for w in words if len(w) > 1]

    def _build_tfidf_index(self):
        """Build TF-IDF vectors for all chunks."""
        self.chunk_vectors = []
        if not self.chunks:
            return

        doc_count = len(self.chunks)
        df_counts: Counter = Counter()
        tf_list: list[Counter] = []

        for chunk in self.chunks:
            tokens = self._tokenize(chunk.text)
            tf = Counter(tokens)
            tf_list.append(tf)
            for token in set(tokens):
                df_counts[token] += 1

        self.idf = {word: math.log((doc_count + 1) / (df + 1)) + 1.0 for word, df in df_counts.items()}

        for tf in tf_list:
            vec = {}
            total_words = sum(tf.values()) or 1
            for word, count in tf.items():
                vec[word] = (count / total_words) * self.idf.get(word, 1.0)
            self.chunk_vectors.append(vec)

    def _cosine_similarity(self, vec1: dict[str, float], vec2: dict[str, float]) -> float:
        """Compute Cosine Similarity between two TF-IDF sparse vectors."""
        common = set(vec1.keys()) & set(vec2.keys())
        if not common:
            return 0.0

        dot = sum(vec1[w] * vec2[w] for w in common)
        norm1 = math.sqrt(sum(v * v for v in vec1.values()))
        norm2 = math.sqrt(sum(v * v for v in vec2.values()))

        if norm1 == 0 or norm2 == 0:
            return 0.0

        return dot / (norm1 * norm2)

    def search(self, query: str, top_k: int = 3, min_score: float = 0.25) -> list[tuple[DocumentChunk, float]]:
        """
        Search for top-K matching document chunks using hybrid vector + fuzzy search.
        """
        if not self.chunks or not query.strip():
            return []

        q_tokens = self._tokenize(query)
        if not q_tokens:
            return []

        q_tf = Counter(q_tokens)
        q_vec = {w: (c / len(q_tokens)) * self.idf.get(w, 1.0) for w, c in q_tf.items()}

        scored_chunks = []
        for i, chunk in enumerate(self.chunks):
            cos_score = self._cosine_similarity(q_vec, self.chunk_vectors[i])

            # Fuzzy match boost for key terms
            fuzzy_score = fuzz.token_set_ratio(query.lower(), chunk.text.lower()) / 100.0

            # Combined hybrid score
            hybrid_score = (0.65 * cos_score) + (0.35 * fuzzy_score)

            if hybrid_score >= min_score:
                scored_chunks.append((chunk, hybrid_score))

        scored_chunks.sort(key=lambda x: x[1], reverse=True)
        return scored_chunks[:top_k]

    def query(self, user_query: str) -> str | None:
        """
        Main entry point for RAG:
        1. Retrieve top matching context chunks.
        2. Synthesize Tamil response with document attribution.
        """
        results = self.search(user_query, top_k=3, min_score=0.30)
        if not results:
            return None

        top_chunk, best_score = results[0]
        print(f"[RAG] Top match: {top_chunk.source} (score={best_score:.2f})")

        # Try LLM synthesis first if OpenAI is configured
        llm_answer = self._synthesize_with_llm(user_query, results)
        if llm_answer:
            return f"📄 [Document: {top_chunk.source}]\n{llm_answer}"

        # Offline fallback: format answer directly from top retrieved context
        clean_text = top_chunk.text.replace("\n", " ").strip()
        if len(clean_text) > 280:
            clean_text = clean_text[:280] + "..."

        return f"📄 Document ({top_chunk.source})-ல் பெறப்பட்ட தகவல்:\n\"{clean_text}\""

    def _synthesize_with_llm(self, query: str, context_chunks: list[tuple[DocumentChunk, float]]) -> str | None:
        """Synthesize answer using OpenAI GPT if API key is set."""
        from actions.ai_handler import is_available, _API_KEY
        if not is_available():
            return None

        try:
            from openai import OpenAI
            client = OpenAI(api_key=_API_KEY, timeout=4.0)

            context_str = "\n\n".join([f"Source ({c.source}): {c.text}" for c, _ in context_chunks])
            prompt = (
                f"Below is context retrieved from document knowledge base:\n"
                f"{context_str}\n\n"
                f"User Question: {query}\n"
                f"Instructions: Answer the user's question clearly in Tamil using ONLY the provided document context. Keep response concise (maximum 3 lines)."
            )

            res = client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system", "content": "You are JANU AI, a helpful Tamil AI assistant relying on document RAG context."},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=150,
                temperature=0.4
            )
            return res.choices[0].message.content.strip()
        except Exception as e:
            print(f"[RAG] LLM Synthesis error: {e}")
            return None
