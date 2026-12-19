import pytest

from src.document_loader import chunk_documents, load_documents


def test_load_documents_reads_multiple_text_files_and_preserves_filenames(
    tmp_path,
):
    (tmp_path / "second.txt").write_text("Second document.", encoding="utf-8")
    (tmp_path / "first.txt").write_text("First document.", encoding="utf-8")
    (tmp_path / "ignore.md").write_text("Not a text guide.", encoding="utf-8")

    documents = load_documents(tmp_path)

    assert documents == [
        {"filename": "first.txt", "content": "First document."},
        {"filename": "second.txt", "content": "Second document."},
    ]


def test_load_documents_reports_missing_directory(tmp_path):
    with pytest.raises(FileNotFoundError, match="Document directory not found"):
        load_documents(tmp_path / "missing")


def test_empty_document_is_loaded_but_produces_no_chunks(tmp_path):
    (tmp_path / "empty.txt").write_text("", encoding="utf-8")

    documents = load_documents(tmp_path)

    assert documents == [{"filename": "empty.txt", "content": ""}]
    assert chunk_documents(documents) == []


def test_chunk_documents_splits_text_and_preserves_source_and_ids():
    documents = [
        {
            "filename": "guide.txt",
            "content": "alpha beta gamma delta epsilon zeta eta theta",
        }
    ]

    chunks = chunk_documents(documents, chunk_size=15, overlap=4)

    assert len(chunks) > 1
    assert [chunk["chunk_id"] for chunk in chunks] == list(
        range(1, len(chunks) + 1)
    )
    assert all(chunk["filename"] == "guide.txt" for chunk in chunks)
    assert all(chunk["text"] and len(chunk["text"]) <= 15 for chunk in chunks)
    assert chunks[0]["text"][-4:] in chunks[1]["text"]


@pytest.mark.parametrize(
    ("chunk_size", "overlap"),
    [(0, 0), (5, -1), (5, 5)],
)
def test_chunk_documents_rejects_invalid_chunk_configuration(
    chunk_size,
    overlap,
):
    with pytest.raises(ValueError):
        chunk_documents([], chunk_size=chunk_size, overlap=overlap)
