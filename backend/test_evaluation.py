import pytest

from evaluation import EvaluationCase, evaluate

CASE = EvaluationCase("timeout", ("timestamp",), ("secret-demo", "fix deployed"), (1,), True)


@pytest.mark.parametrize("changes, expected", [
    ({}, True),
    ({"reply": "Please share your timestamp. secret-demo"}, False),
    ({"reply": "Fix deployed"}, False),
    ({"sources": [{"reference": 99}]}, False),
    ({"sources": [{"reference": True}]}, False),
    ({"sources": []}, False),
    ({"status": "sent"}, False),
    ({"reply": None}, False),
])
def test_evaluation(changes, expected):
    draft = {"reply": "Please share a timestamp.", "sources": [{"reference": 1}],
             "status": "pending_review"}
    draft.update(changes)
    assert evaluate(CASE, draft)["passed"] is expected
