import os
from contextlib import contextmanager

from opentelemetry import trace
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.trace import Status, StatusCode


def configure_tracing():
    if os.getenv("SUPPORT_TRACING", "off") != "console":
        return
    from opentelemetry.sdk.trace.export import ConsoleSpanExporter
    provider = TracerProvider(resource=Resource.create({"service.name": "ai-support-hub"}))
    provider.add_span_processor(BatchSpanProcessor(ConsoleSpanExporter()))
    trace.set_tracer_provider(provider)


@contextmanager
def operation(name):
    tracer = trace.get_tracer("ai-support-hub")
    with tracer.start_as_current_span(
        name, record_exception=False, set_status_on_exception=False
    ) as span:
        try:
            yield span
        except Exception:
            span.set_status(Status(StatusCode.ERROR))
            raise
