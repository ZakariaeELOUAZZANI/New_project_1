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
