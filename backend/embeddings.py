import hashlib
import math
import re

DIMENSIONS = 384

def embed(text: str) -> list[float]:
    vector = [0.0] * DIMENSIONS
    for token in re.findall(r"\w+", text.casefold()):
        digest = hashlib.sha256(token.encode()).digest()
        index = int.from_bytes(digest[:4], "big") % DIMENSIONS
        vector[index] += 1 if digest[4] % 2 else -1
    norm = math.sqrt(sum(value * value for value in vector))
    if not norm:
        raise ValueError("Text has no usable embedding")
    return [value / norm for value in vector]

def similarity(left, right):
    return sum(a * b for a, b in zip(left, right))


class SemanticEmbedder:
    model_id = "sentence-transformers/all-MiniLM-L6-v2"

    def __init__(self, encoder=None):
        if encoder is None:
            from sentence_transformers import SentenceTransformer
            encoder = SentenceTransformer(self.model_id, device="cpu", local_files_only=True)
        self.encoder = encoder

    def embed(self, text: str) -> list[float]:
        if not re.search(r"\w", text):
            raise ValueError("Text has no usable embedding")
        vector = [float(value) for value in self.encoder.encode(text, normalize_embeddings=True)]
        if len(vector) != DIMENSIONS or not all(math.isfinite(value) for value in vector):
            raise ValueError("Invalid semantic embedding")
        norm = math.sqrt(sum(value * value for value in vector))
        if not norm:
            raise ValueError("Invalid semantic embedding")
        return [value / norm for value in vector]
