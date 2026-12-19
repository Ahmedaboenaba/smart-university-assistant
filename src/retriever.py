import math
from typing import Any

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


def build_tfidf_index(chunks: list[dict[str, Any]]) -> dict[str, Any]:
    """Fit a TF-IDF vectorizer and retain its source chunks."""
    non_empty_chunks = [
        {**chunk, "text": chunk["text"].strip()}
        for chunk in chunks
        if isinstance(chunk.get("text"), str) and chunk["text"].strip()
    ]
    if not non_empty_chunks:
        return {"vectorizer": None, "matrix": None, "chunks": []}

    vectorizer = TfidfVectorizer(stop_words="english")
    try:
        matrix = vectorizer.fit_transform(
            [chunk["text"] for chunk in non_empty_chunks]
        )
    except ValueError as error:
        if "empty vocabulary" not in str(error).lower():
            raise
        return {"vectorizer": None, "matrix": None, "chunks": []}

    return {
        "vectorizer": vectorizer,
        "matrix": matrix,
        "chunks": non_empty_chunks,
    }


def retrieve_relevant_chunks(
    question: str,
    index: dict[str, Any],
    top_k: int = 3,
    min_relevance: float = 0.1,
) -> list[dict[str, Any]]:
    """Return the highest-scoring lexical matches above a cosine threshold."""
    if isinstance(top_k, bool) or not isinstance(top_k, int) or top_k <= 0:
        raise ValueError("top_k must be a positive integer.")
    if (
        isinstance(min_relevance, bool)
        or not isinstance(min_relevance, (int, float))
        or not math.isfinite(min_relevance)
        or not 0 <= min_relevance <= 1
    ):
        raise ValueError("min_relevance must be a number from 0 to 1.")
    if not isinstance(question, str):
        raise ValueError("question must be text.")

    vectorizer = index.get("vectorizer")
    matrix = index.get("matrix")
    chunks = index.get("chunks", [])
    if not question.strip() or vectorizer is None or matrix is None or not chunks:
        return []

    question_vector = vectorizer.transform([question])
    if question_vector.nnz == 0:
        return []
    scores = cosine_similarity(question_vector, matrix).ravel()
    ranked_indices = sorted(
        range(len(scores)),
        key=lambda chunk_index: (-scores[chunk_index], chunk_index),
    )

    results = []
    for chunk_index in ranked_indices:
        score = float(scores[chunk_index])
        if score <= 0 or score < min_relevance:
            break
        results.append(
            {
                **chunks[chunk_index],
                "relevance_score": score,
            }
        )
        if len(results) == top_k:
            break
    return results
