# Observability

Tracing is disabled by default. Set SUPPORT_TRACING=console in the local API process before starting Uvicorn to export OpenTelemetry spans to stdout. The workflow and each of its four agent nodes have fixed span names and duration. Errors are marked without exception messages or stack traces. No ticket text, prompts, source paths, credentials or tenant identifiers are attached by this instrumentation.

Run `pytest test_telemetry.py test_orchestrator.py` from backend. The exporter test uses in-memory spans and synthetic data. Console export is for local development only; Metrics, OTLP collection and live validation are pending.

HTTP requests now create a parent span named support.http with method, response status and matched route template only. Raw URLs, query strings, headers and bodies are excluded. Unmatched routes omit the route attribute. Server errors mark the span as failed; client errors retain their status code without marking a server failure. Agent spans inherit the request context. No incoming trace headers are extracted.
