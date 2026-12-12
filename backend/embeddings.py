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
