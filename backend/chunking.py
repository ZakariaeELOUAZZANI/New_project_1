def split_document(content: str, size: int = 1000, overlap: int = 150) -> list[str]:
    if size <= 0 or not 0 <= overlap < size:
        raise ValueError("Invalid chunk settings")
    content = content.strip()
    chunks = []
    start = 0
    while start < len(content):
        end = min(start + size, len(content))
        chunks.append(content[start:end])
        if end == len(content):
            break
        start = end - overlap
    return chunks
