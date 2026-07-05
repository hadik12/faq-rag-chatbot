import os
import time

import chromadb
from google import genai
from google.genai import types

from ingestion import Chunk

EMBED_MODEL = "gemini-embedding-001"
CHAT_MODEL = "gemini-2.5-flash"
TOP_K = 3
IDK = "I don't know based on the available documentation."
EMBED_BATCH = 100

SYSTEM_PROMPT = f"""\
You are a support assistant for a product. Answer the user's question using ONLY
the CONTEXT provided below. Follow these rules strictly:
- Use only facts found in the context. Do not use outside knowledge or guess.
- If the context does not contain the answer, reply with exactly:
  "{IDK}"
- Be concise and specific. Quote command names or values exactly as written.
- Do not mention "the context" in your answer; just answer naturally."""


class QuotaExhaustedError(RuntimeError):
    pass


def make_client() -> genai.Client:
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError(
            "GEMINI_API_KEY is not set. Get a free key at https://ai.google.dev "
            "and put it in .env (see .env.example) or in the environment."
        )
    return genai.Client(api_key=api_key)


def _is_rate_limit(err: Exception) -> bool:
    return "429" in str(err) or "RESOURCE_EXHAUSTED" in str(err)


def _is_daily_quota(err: Exception) -> bool:
    return "PerDay" in str(err) or "RequestsPerDay" in str(err)


def embed_texts(client: genai.Client, texts: list[str], task_type: str) -> list[list[float]]:
    vectors: list[list[float]] = []
    for start in range(0, len(texts), EMBED_BATCH):
        batch = texts[start : start + EMBED_BATCH]
        resp = client.models.embed_content(
            model=EMBED_MODEL,
            contents=batch,
            config=types.EmbedContentConfig(task_type=task_type),
        )
        vectors.extend(e.values for e in resp.embeddings)
    return vectors


class KnowledgeBase:
    def __init__(self, client: genai.Client, persist_dir: str = "chroma_db"):
        self.client = client
        self.db = chromadb.PersistentClient(path=persist_dir)
        self.collection = self.db.get_or_create_collection(
            "knowledge_base", metadata={"hnsw:space": "cosine"}
        )

    def count(self) -> int:
        return self.collection.count()

    def ingest(self, chunks: list[Chunk]) -> int:
        if not chunks:
            return 0
        embeddings = embed_texts(self.client, [c.text for c in chunks], "RETRIEVAL_DOCUMENT")
        self.collection.upsert(
            ids=[f"{c.source}::{c.section}::{i}" for i, c in enumerate(chunks)],
            embeddings=embeddings,
            documents=[c.text for c in chunks],
            metadatas=[{"source": c.source, "section": c.section, "label": c.label} for c in chunks],
        )
        return len(chunks)

    def retrieve(self, question: str, k: int = TOP_K) -> list[dict]:
        q_emb = embed_texts(self.client, [question], "RETRIEVAL_QUERY")[0]
        res = self.collection.query(
            query_embeddings=[q_emb], n_results=k,
            include=["documents", "metadatas", "distances"],
        )
        hits = []
        for doc, meta, dist in zip(
            res["documents"][0], res["metadatas"][0], res["distances"][0]
        ):
            hits.append({"text": doc, "label": meta["label"], "distance": dist})
        return hits

    def answer(self, question: str, retries: int = 2) -> dict:
        hits = self.retrieve(question)
        context = "\n\n".join(f"[Source: {h['label']}]\n{h['text']}" for h in hits)
        prompt = f"CONTEXT:\n{context}\n\nQUESTION: {question}"
        config = types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT, temperature=0
        )
        last_error: Exception | None = None
        for attempt in range(retries + 1):
            try:
                resp = self.client.models.generate_content(
                    model=CHAT_MODEL, contents=prompt, config=config
                )
                text = (resp.text or "").strip()
                grounded = IDK.rstrip(".").lower() not in text.lower()
                sources = _unique_labels(hits) if grounded else []
                return {"answer": text or IDK, "sources": sources}
            except Exception as err:
                last_error = err
                if _is_rate_limit(err) and _is_daily_quota(err):
                    raise QuotaExhaustedError(
                        "Gemini daily free-tier quota exhausted (requests-per-day). It resets "
                        "around midnight Pacific — try again later or use a higher tier / another key."
                    ) from err
                if attempt >= retries:
                    break
                time.sleep(1.5 * (attempt + 1))
        raise RuntimeError(f"answer generation failed: {last_error}")


def _unique_labels(hits: list[dict]) -> list[str]:
    seen, out = set(), []
    for h in hits:
        if h["label"] not in seen:
            seen.add(h["label"])
            out.append(h["label"])
    return out
