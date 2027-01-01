# Draft evaluation

The offline evaluator checks synthetic draft outputs for required and forbidden phrases, allowed citation references, nonempty replies and pending human review. Run `cd backend && pytest -q test_evaluation.py`.

These deterministic checks are regression signals, not proof of factual accuracy, confidentiality, prompt injection resistance or actual delivery prevention. The next step is to run synthetic tickets through the real orchestration pipeline and assess semantic quality with human-reviewed expectations. Never use customer data in evaluation fixtures.

## Workflow regression

Run `cd backend && pytest -q test_workflow_evaluation.py`. The real graph and agent parsing run against scripted model responses and stub retrieval. Cases cover evidence present or absent, fabricated references and unsafe claims. No live model, database, delivery or external service is exercised; these tests do not measure semantic model quality.

Combined-evidence regression cases exercise the real GitHub reader with an in-memory HTTP transport and synthetic documentation. They verify distinct citation provenance, GET-only retrieval, pending review, and denial before any GitHub request for an unauthorized tenant. They do not contact GitHub or measure live model quality.
