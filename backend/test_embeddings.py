import pytest
from embeddings import embed, similarity, DIMENSIONS

def test_deterministic():
    assert embed("API timeout") == embed("api TIMEOUT")
    assert len(embed("API timeout")) == DIMENSIONS

def test_normalized():
    assert similarity(embed("API timeout"), embed("API timeout")) == pytest.approx(1)

def test_relevance():
    assert similarity(embed("API timeout"), embed("API timeout retry")) > similarity(embed("API timeout"), embed("billing invoice"))

def test_empty():
    with pytest.raises(ValueError):
        embed("...")


from embeddings import SemanticEmbedder

class FakeEncoder:
    def __init__(self, vector):
        self.vector = vector

    def encode(self, text, normalize_embeddings):
        assert normalize_embeddings
        return self.vector

def test_semantic_adapter_normalizes():
    adapter = SemanticEmbedder(FakeEncoder([2.0] + [0.0] * (DIMENSIONS - 1)))
    assert adapter.embed("connection failure")[0] == 1.0

@pytest.mark.parametrize("vector", [[1.0], [0.0] * DIMENSIONS, [float("nan")] * DIMENSIONS])
def test_semantic_adapter_rejects_invalid_vectors(vector):
    with pytest.raises(ValueError):
        SemanticEmbedder(FakeEncoder(vector)).embed("connection failure")

def test_semantic_adapter_rejects_blank():
    with pytest.raises(ValueError):
        SemanticEmbedder(FakeEncoder([1.0] * DIMENSIONS)).embed("...")
