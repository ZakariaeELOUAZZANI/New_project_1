import pytest
from chunking import split_document

def test_overlap():
    assert split_document("abcdefghij", 5, 2) == ["abcde", "defgh", "ghij"]

def test_empty():
    assert split_document("  ") == []

def test_exact_size():
    assert split_document("abcde", 5, 2) == ["abcde"]

@pytest.mark.parametrize("size,overlap", [(0, 0), (5, 5), (5, -1)])
def test_invalid_settings(size, overlap):
    with pytest.raises(ValueError):
        split_document("abc", size, overlap)
