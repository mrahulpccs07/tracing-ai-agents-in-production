"""Backend-independent OpenTelemetry setup for the Part 5 demo."""

import os

from openinference.instrumentation.openai import OpenAIInstrumentor
from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor

SERVICE_NAME = os.getenv("OTEL_SERVICE_NAME", "part-05-agent")
OTLP_TRACES_ENDPOINT = os.getenv(
    "OTEL_EXPORTER_OTLP_TRACES_ENDPOINT",
    "http://localhost:4318/v1/traces",
)

resource = Resource.create({"service.name": SERVICE_NAME})
provider = TracerProvider(resource=resource)
exporter = OTLPSpanExporter(endpoint=OTLP_TRACES_ENDPOINT)
provider.add_span_processor(BatchSpanProcessor(exporter))

# Instrumentation depends on OpenTelemetry, not on Phoenix or another backend.
trace.set_tracer_provider(provider)
openai_instrumentor = OpenAIInstrumentor()
openai_instrumentor.instrument(tracer_provider=provider)

tracer = trace.get_tracer("part-05-agent")


def shutdown_telemetry() -> None:
    """Flush pending spans and stop automatic OpenAI instrumentation."""
    provider.force_flush()
    openai_instrumentor.uninstrument()
    provider.shutdown()
