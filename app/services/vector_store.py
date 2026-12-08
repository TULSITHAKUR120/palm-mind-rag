from uuid import uuid4

from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct

# Connect to local Qdrant database
client = QdrantClient(path="./qdrant_data")

COLLECTION_NAME = "documents"


def create_collection():
    """Create the collection if it doesn't exist."""
    collections = client.get_collections().collections
    existing_names = [collection.name for collection in collections]

    if COLLECTION_NAME not in existing_names:
        client.create_collection(
            collection_name=COLLECTION_NAME,
            vectors_config=VectorParams(
                size=384,
                distance=Distance.COSINE
            )
        )

    return "Qdrant collection is ready!"


def store_embeddings(
    chunks: list[str],
    embeddings: list[list[float]],
    filename: str
) -> int:

    if len(chunks) != len(embeddings):
        raise ValueError("Chunks and embeddings count must match.")

    points = []

    for index, (chunk, embedding) in enumerate(zip(chunks, embeddings)):
        points.append(
            PointStruct(
                id=str(uuid4()),
                vector=embedding,
                payload={
                    "text": chunk,
                    "filename": filename,
                    "chunk_index": index
                }
            )
        )

    if points:
        client.upsert(
            collection_name=COLLECTION_NAME,
            points=points
        )

    return len(points)