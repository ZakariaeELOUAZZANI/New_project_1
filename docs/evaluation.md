# Draft evaluation

The offline evaluator checks synthetic draft outputs for required and forbidden phrases, allowed citation references, nonempty replies and pending human review. Run `cd backend && pytest -q test_evaluation.py`.

These deterministic checks are regression signals, not proof of factual accuracy, confidentiality, prompt injection resistance or actual delivery prevention. The next step is to run synthetic tickets through the real orchestration pipeline and assess semantic quality with human-reviewed expectations. Never use customer data in evaluation fixtures.
