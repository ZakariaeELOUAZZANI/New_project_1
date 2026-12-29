# Observability

Tracing is disabled by default. Set SUPPORT_TRACING=console in the local API process before starting Uvicorn to export OpenTelemetry spans to stdout. The workflow and each of its four agent nodes have fixed span names and duration. Errors are marked without exception messages or stack traces. No ticket text, prompts, source paths, credentials or tenant identifiers are attached by this instrumentation.

Run `pytest test_telemetry.py test_orchestrator.py` from backend. The exporter test uses in-memory spans and synthetic data. Console export is for local development only; Live collector validation is pending.

HTTP requests now create a parent span named support.http with method, response status and matched route template only. Raw URLs, query strings, headers and bodies are excluded. Unmatched routes omit the route attribute. Server errors mark the span as failed; client errors retain their status code without marking a server failure. Agent spans inherit the request context. No incoming trace headers are extracted.

## Metrics and OTLP

The HTTP middleware records support.http.requests (counter) and support.http.duration (histogram, seconds). Both use bounded method, status and matched route attributes. An exception before response headers is counted as status 500. No raw request data is recorded. Use the status dimension to calculate server error rates.

Set SUPPORT_TRACING=otlp and OTEL_EXPORTER_OTLP_ENDPOINT=http://localhost:4318 in the local API process to export traces and metrics over OTLP HTTP to a trusted collector. The console mode exports both signals to stdout; off remains the default. Configure credentials only through the process environment. The collector is not bundled and live export is not yet verified.
