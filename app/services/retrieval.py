
from app.services.embeddings import generate_embedding
from app.services.vector_store import client, COLLECTION_NAME


def retrieve_relevant_chunks(
    question: str,
    top_k: int = 3
) -> list[dict]:

    # 1. Convert the user's question into an embedding
    question_embedding = generate_embedding(question)

    # 2. Search Qdrant for similar vectors
    search_results = client.query_points(
        collection_name=COLLECTION_NAME,
        query=question_embedding,
        limit=top_k,
        with_payload=True
    )

    # 3. Extract relevant text and metadata
    results = []

    for point in search_results.points:
        results.append({
            "text": point.payload.get("text"),
            "filename": point.payload.get("filename"),
            "score": point.score
        })

    return results
