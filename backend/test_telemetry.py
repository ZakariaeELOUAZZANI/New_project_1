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
