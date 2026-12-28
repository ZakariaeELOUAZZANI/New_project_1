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


class HttpTracingMiddleware:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        with operation("support.http") as span:
            method = scope.get("method")
            span.set_attribute("http.request.method", method if method in {
                "GET", "POST", "PATCH", "PUT", "DELETE", "HEAD", "OPTIONS"
            } else "_OTHER")

            async def traced_send(message):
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
                if route is not None and getattr(route, "path", None):
                    span.set_attribute("http.route", route.path)
