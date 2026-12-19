from pathlib import Path


def load_documents(directory: str | Path) -> list[dict[str, str]]:
    """Load .txt files in a directory, retaining each original filename."""
    directory_path = Path(directory)
    if not directory_path.is_dir():
        raise FileNotFoundError(f"Document directory not found: {directory_path}")

    documents = []
    for path in sorted(directory_path.glob("*.txt")):
        try:
            content = path.read_text(encoding="utf-8")
        except UnicodeDecodeError as error:
            raise ValueError(f"Document is not valid UTF-8: {path.name}") from error
        documents.append({"filename": path.name, "content": content})
    return documents


def chunk_documents(
    documents: list[dict[str, str]],
    chunk_size: int = 500,
    overlap: int = 50,
) -> list[dict[str, str | int]]:
    """Split document text into character-sized chunks with overlap."""
    if (
        isinstance(chunk_size, bool)
        or not isinstance(chunk_size, int)
        or chunk_size <= 0
    ):
        raise ValueError("chunk_size must be a positive integer.")
    if isinstance(overlap, bool) or not isinstance(overlap, int) or overlap < 0:
        raise ValueError("overlap must be a non-negative integer.")
    if overlap >= chunk_size:
        raise ValueError("overlap must be smaller than chunk_size.")

    chunks = []
    for document in documents:
        filename = document.get("filename")
        content = document.get("content")
        if not isinstance(filename, str) or not filename:
            raise ValueError("Each document must have a filename.")
        if not isinstance(content, str):
            raise ValueError(f"Document content must be text: {filename}")

        text = content.strip()
        start = 0
        chunk_id = 1
        while start < len(text):
            end = min(start + chunk_size, len(text))
            chunk_text = text[start:end].strip()
            if chunk_text:
                chunks.append(
                    {
                        "filename": filename,
                        "chunk_id": chunk_id,
                        "text": chunk_text,
                    }
                )
                chunk_id += 1

            if end == len(text):
                break
            start = end - overlap

    return chunks
