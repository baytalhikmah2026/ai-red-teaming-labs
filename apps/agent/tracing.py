"""Lab 95: OpenTelemetry traces for the agent (DORA: tracing what an autonomous agent did, step by step).

One span per run, with one child span per tool call, so a slow or failing tool shows up with its timing.
Spans travel over OTLP/HTTP to Grafana Alloy, which writes them into Loki next to the audit records.
With no address set (TELLER_AGENT_OTLP_URL empty), nothing is sent.
"""
from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor

tracer = trace.get_tracer("halcyon.agent")


def setup(otlp_url: str, service: str = "teller-agent") -> None:
    if not otlp_url:
        return
    provider = TracerProvider(resource=Resource.create({"service.name": service}))
    provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter(endpoint=f"{otlp_url}/v1/traces")))
    trace.set_tracer_provider(provider)


def tag_run(**attributes) -> None:
    """Put who and what on the current run's span (never the message text: same rule as the audit, Lab 8)."""
    trace.get_current_span().set_attributes({k: str(v) for k, v in attributes.items() if v is not None})
