from qdrant_client import QdrantClient
from sentence_transformers import SentenceTransformer

# Connect to your local Qdrant
client = QdrantClient(url="http://localhost:6333")

# Peek counts
for name in ["kb_chunks", "kb_drafts", "transcripts_stream"]:
    try:
        c = client.count(name, exact=True).count
        print(f"{name}: {c} points")
    except Exception as e:
        print(f"{name}: (not found) {e}")

# Run a sample similarity search against kb_chunks
model = SentenceTransformer("/models/embeddings/bge-small-en-v1.5")
q = "Okta NameID mismatch loop"
vec = model.encode(q, normalize_embeddings=True).tolist()
hits = client.search(collection_name="kb_chunks", query_vector=vec, limit=5, with_payload=True)

print("\nTop hits for:", q)
for h in hits:
    title = (h.payload or {}).get("title")
    print(f"- {title}  (score={h.score:.3f})")

