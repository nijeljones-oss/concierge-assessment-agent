import os

from google.auth.exceptions import GoogleAuthError
from opentelemetry import trace
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor, SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter


def init_tracer(service_name: str = "concierge-assessment-agent") -> trace.Tracer:
    """Initialize OpenTelemetry with Cloud Trace in GCP or InMemory exporter locally."""
    provider = TracerProvider(resource=Resource.create({"service.name": service_name}))
    if os.getenv("GOOGLE_CLOUD_PROJECT") and os.getenv("ENABLE_CLOUD_TRACE", "false").lower() == "true":
        try:
            from opentelemetry.exporter.cloud_trace import CloudTraceSpanExporter

            provider.add_span_processor(BatchSpanProcessor(CloudTraceSpanExporter()))
        except (ImportError, OSError, RuntimeError, ValueError, GoogleAuthError):
            provider.add_span_processor(SimpleSpanProcessor(InMemorySpanExporter()))
    else:
        provider.add_span_processor(SimpleSpanProcessor(InMemorySpanExporter()))
    trace.set_tracer_provider(provider)
    return trace.get_tracer(service_name)


tracer = init_tracer()
