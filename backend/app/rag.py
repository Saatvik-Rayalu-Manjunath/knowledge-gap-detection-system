# backend/app/rag.py
import os, time, uuid, re
from typing import List, Dict, Any, Optional, Iterable, Tuple
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct, Filter, FieldCondition, MatchValue
from sentence_transformers import SentenceTransformer
from .config import settings

_embedder: Optional[SentenceTransformer] = None
def get_embedder() -> SentenceTransformer:
    global _embedder
    if _embedder is None:
        _embedder = SentenceTransformer(settings.EMBED_MODEL)
    return _embedder

_qdrant: Optional[QdrantClient] = None
def get_qdrant() -> QdrantClient:
    global _qdrant
    if _qdrant is None:
        _qdrant = QdrantClient(url=settings.QDRANT_URL)
    return _qdrant

# ---------- BGE instruction-correct encoders ----------
def embed_doc(text: str) -> List[float]:
    # BGE recommends "passage: " for documents
    t = f"passage: {text}".strip()
    return get_embedder().encode(t, normalize_embeddings=True).tolist()

def embed_query(text: str) -> List[float]:
    # BGE recommends "query: " for queries
    t = f"query: {text}".strip()
    return get_embedder().encode(t, normalize_embeddings=True).tolist()

# ---------- Optional chunking ----------
def _split_into_chunks(text: str, max_chars: int = 900, overlap: int = 120) -> List[str]:
    """
    Rough, fast chunker by characters with paragraph & sentence hints.
    Tuned to play nice with small models; adjust in .env if desired.
    """
    text = (text or "").strip()
    if not text:
        return []

    # Prefer paragraph breaks
    paras = [p.strip() for p in re.split(r"\n{2,}", text) if p.strip()]
    if not paras:
        paras = [text]

    chunks: List[str] = []
    buf = ""
    for p in paras:
        if len(p) > max_chars:
            # Soft sentence split
            sentences = re.split(r"(?<=[.!?])\s+", p)
            for s in sentences:
                if len(buf) + len(s) + 1 > max_chars:
                    if buf:
                        chunks.append(buf.strip())
                        # overlap
                        buf = buf[-overlap:]
                buf = (buf + " " + s).strip()
            if buf:
                chunks.append(buf.strip()); buf = ""
        else:
            if len(buf) + len(p) + 2 > max_chars:
                if buf:
                    chunks.append(buf.strip())
                    buf = buf[-overlap:]
            buf = (buf + "\n\n" + p).strip()
    if buf:
        chunks.append(buf.strip())
    return chunks

def ensure_collections() -> int:
    dim = get_embedder().get_sentence_embedding_dimension()
    qc = get_qdrant()
    names = {c.name for c in qc.get_collections().collections}
    made = 0
    for name in (settings.COLLECTION_NAME, settings.CONV_COLLECTION,
                 os.getenv("TRANSCRIPTS_COLLECTION","transcripts_stream"),
                 os.getenv("DRAFTS_COLLECTION","kb_drafts")):
        if name not in names:
            qc.recreate_collection(collection_name=name, vectors_config=VectorParams(size=dim, distance=Distance.COSINE))
            made += 1
    return made

def ingest_doc(title: str, body: str, url: Optional[str], product: Optional[str], component: Optional[str]) -> Dict[str,Any]:
    """
    Ingest as CHUNKS (more precise). Each chunk = its own point (UUID),
    payload keeps doc_id + chunk_index for traceability.
    """
    doc_id = str(uuid.uuid4())
    text = (title or "").strip() + "\n\n" + (body or "")
    # chunk settings via env (with safe defaults)
    max_chars = int(os.getenv("CHUNK_MAX_CHARS", "900"))
    overlap   = int(os.getenv("CHUNK_OVERLAP", "120"))
    chunks = _split_into_chunks(text, max_chars=max_chars, overlap=overlap) or [text[:max_chars]]

    points: List[PointStruct] = []
    for i, ch in enumerate(chunks):
        vec = embed_doc(ch)
        pid = str(uuid.uuid4())
        payload = {
            "title": title, "body": ch, "url": url,
            "product": product, "component": component,
            "doc_id": doc_id, "chunk_index": i,
            "updated_at": int(time.time())
        }
        points.append(PointStruct(id=pid, vector=vec, payload=payload))
    get_qdrant().upsert(collection_name=settings.COLLECTION_NAME, points=points)
    return {"doc_id": doc_id, "title": title, "chunks": len(chunks)}

def _search(qvec, k: int, product: Optional[str], component: Optional[str]):
    qc = get_qdrant()
    flt=None; conds=[]
    if product: conds.append(FieldCondition(key="product", match=MatchValue(value=product)))
    if component: conds.append(FieldCondition(key="component", match=MatchValue(value=component)))
    if conds: flt = Filter(must=conds)
    res = qc.search(collection_name=settings.COLLECTION_NAME, query_vector=qvec, limit=k, query_filter=flt, with_payload=True)
    out=[]
    for p in res:
        pl=p.payload or {}
        out.append({
            "title":pl.get("title"),
            "url":pl.get("url"),
            "doc_id":pl.get("doc_id"),
            "chunk_index":pl.get("chunk_index"),
            "score":float(p.score),
            "product":pl.get("product"),
            "component":pl.get("component"),
        })
    return out

ENABLE_RERANK = int(os.getenv("ENABLE_RERANK", "0"))
RERANK_TOPK = int(os.getenv("RERANK_TOPK", "20"))
RERANK_MODEL = os.getenv("RERANK_MODEL", "cross-encoder/ms-marco-MiniLM-L-6-v2")

_reranker = None
def get_reranker():
    global _reranker
    if _reranker is None:
        from sentence_transformers import CrossEncoder
        _reranker = CrossEncoder(RERANK_MODEL)
    return _reranker

def retrieve(query: str, k: int = 8, product: Optional[str]=None, component: Optional[str]=None) -> List[Dict[str,Any]]:
    qvec = embed_query(query)
    prelim = _search(qvec, max(k, RERANK_TOPK if ENABLE_RERANK else k), product, component)
    if ENABLE_RERANK and prelim:
        texts = [ (query, f"{r['title'] or ''}\n{r.get('doc_id','')}\n{r.get('chunk_index','')}") for r in prelim ]
        scores = get_reranker().predict(texts).tolist()
        for r, s in zip(prelim, scores): r["_rerank"] = float(s)
        prelim.sort(key=lambda x: x.get("_rerank", 0.0), reverse=True)
    return prelim[:k]
