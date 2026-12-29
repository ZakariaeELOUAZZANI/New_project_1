import os
from contextlib import contextmanager
from time import perf_counter

from opentelemetry import metrics, trace
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import PeriodicExportingMetricReader
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.trace import Status, StatusCode


def configure_tracing():
    mode = os.getenv("SUPPORT_TRACING", "off")
    if mode == "off":
        return
    if mode == "console":
        from opentelemetry.sdk.trace.export import ConsoleSpanExporter
        from opentelemetry.sdk.metrics.export import ConsoleMetricExporter
        span_exporter = ConsoleSpanExporter()
        metric_exporter = ConsoleMetricExporter()
    elif mode == "otlp":
        from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
        from opentelemetry.exporter.otlp.proto.http.metric_exporter import OTLPMetricExporter
        span_exporter = OTLPSpanExporter()
        metric_exporter = OTLPMetricExporter()
    else:
        raise ValueError("Unsupported SUPPORT_TRACING mode")
    resource = Resource.create({"service.name": "ai-support-hub"})
    provider = TracerProvider(resource=resource)
    provider.add_span_processor(BatchSpanProcessor(span_exporter))
    metrics.set_meter_provider(MeterProvider(
        resource=resource,
        metric_readers=[PeriodicExportingMetricReader(metric_exporter)],
    ))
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


class HttpTracingMiddleware:
    def __init__(self, app):
        self.app = app
        meter = metrics.get_meter("ai-support-hub")
        self.requests = meter.create_counter("support.http.requests", unit="1")
        self.duration = meter.create_histogram("support.http.duration", unit="s")

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        started = perf_counter()
        status = 500
        with operation("support.http") as span:
            method = scope.get("method")
            span.set_attribute("http.request.method", method if method in {
                "GET", "POST", "PATCH", "PUT", "DELETE", "HEAD", "OPTIONS"
            } else "_OTHER")

            async def traced_send(message):
                nonlocal status
                if message["type"] == "http.response.start":
                    status = message["status"]
                    span.set_attribute("http.response.status_code", status)
                    if status >= 500:
                        span.set_status(Status(StatusCode.ERROR))
                await send(message)

            try:
                await self.app(scope, receive, traced_send)
            finally:
                route = scope.get("route")
                attributes = {"http.request.method": method if method in {
                    "GET", "POST", "PATCH", "PUT", "DELETE", "HEAD", "OPTIONS"
                } else "_OTHER", "http.response.status_code": status}
                if route is not None and getattr(route, "path", None):
                    span.set_attribute("http.route", route.path)
                    attributes["http.route"] = route.path
                self.requests.add(1, attributes)
                self.duration.record(perf_counter() - started, attributes)
