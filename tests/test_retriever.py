from pathlib import Path

from src.document_loader import chunk_documents, load_documents
from src.retriever import build_tfidf_index, retrieve_relevant_chunks


DOCUMENTS_DIRECTORY = (
    Path(__file__).resolve().parents[1] / "data" / "documents"
)


def make_sample_index():
    documents = load_documents(DOCUMENTS_DIRECTORY)
    return build_tfidf_index(
        chunk_documents(documents, chunk_size=400, overlap=50)
    )


def test_retriever_returns_relevant_sample_document_with_source():
    index = make_sample_index()

    results = retrieve_relevant_chunks(
        "What student identification should I bring to an exam?",
        index,
        top_k=2,
    )

    assert results
    assert results[0]["filename"] == "exam_guidelines.txt"
    assert results[0]["text"]
    assert results[0]["relevance_score"] > 0


def test_retriever_returns_no_results_for_irrelevant_question():
    results = retrieve_relevant_chunks(
        "How do I repair a spacecraft engine?",
        make_sample_index(),
        min_relevance=0.2,
    )

    assert results == []


def test_retriever_returns_no_results_for_empty_index():
    index = build_tfidf_index([])

    assert retrieve_relevant_chunks("exam attendance", index) == []


def test_retriever_obeys_top_k():
    results = retrieve_relevant_chunks(
        "course overall mark pass",
        make_sample_index(),
        top_k=1,
        min_relevance=0,
    )

    assert len(results) <= 1
