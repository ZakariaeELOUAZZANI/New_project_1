import pytest
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter
from opentelemetry.trace import StatusCode

import telemetry


def test_operation_records_duration_without_exception_content(monkeypatch):
    exporter = InMemorySpanExporter()
    provider = TracerProvider()
    provider.add_span_processor(SimpleSpanProcessor(exporter))
    monkeypatch.setattr(telemetry.trace, "get_tracer", provider.get_tracer)
    try:
        with telemetry.operation("support.workflow"):
            with telemetry.operation("support.diagnostic"):
                pass
            with pytest.raises(ValueError):
                with telemetry.operation("support.documentation"):
                    raise ValueError("synthetic private ticket text")
        spans = {span.name: span for span in exporter.get_finished_spans()}
        assert spans["support.diagnostic"].parent.span_id == spans["support.workflow"].context.span_id
        failed = spans["support.documentation"]
        assert failed.status.status_code == StatusCode.ERROR
        assert not failed.events
        assert not failed.attributes
        assert failed.status.description is None
        assert failed.end_time >= failed.start_time
    finally:
        provider.shutdown()


@pytest.mark.parametrize("status", [200, 404, 503])
def test_http_trace_uses_route_template_and_excludes_request_data(monkeypatch, status):
    from fastapi import FastAPI, Response
    from fastapi.testclient import TestClient

    exporter = InMemorySpanExporter()
    provider = TracerProvider()
    provider.add_span_processor(SimpleSpanProcessor(exporter))
    monkeypatch.setattr(telemetry.trace, "get_tracer", provider.get_tracer)
    app = FastAPI()
    app.add_middleware(telemetry.HttpTracingMiddleware)

    @app.get("/example/{item}")
    def example(item: str):
        return Response(status_code=status)

    try:
        response = TestClient(app).get(
            "/example/private-id?token=synthetic-secret",
            headers={"Authorization": "Bearer synthetic-secret"},
        )
        assert response.status_code == status
        span, = exporter.get_finished_spans()
        assert span.name == "support.http"
        assert dict(span.attributes) == {
            "http.request.method": "GET",
            "http.response.status_code": status,
            "http.route": "/example/{item}",
        }
        assert span.status.status_code == (
            StatusCode.ERROR if status >= 500 else StatusCode.UNSET
        )
        assert not span.events
    finally:
        provider.shutdown()
