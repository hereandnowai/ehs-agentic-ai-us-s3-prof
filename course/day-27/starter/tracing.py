"""Day 27 starter: Langfuse tracing, with an offline x-ray mode when there is no Langfuse server."""

from langfuse import Langfuse, get_client
from langfuse.langchain import CallbackHandler
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

import helix  # noqa: F401  (loads .env, including the LANGFUSE_* keys)

XRAY_KEY = "pk-lf-xray"


def make_tracer(xray: bool = False):
    """Return (langfuse_client, callback_handler, exporter).

    xray=True keeps every span in memory so print_tree() can show it,
    without sending anything to a Langfuse server.
    """
    if xray:
        exporter = InMemorySpanExporter()
        client = Langfuse(public_key=XRAY_KEY, secret_key="sk-lf-xray",
                          base_url="http://localhost:9", span_exporter=exporter)
        return client, CallbackHandler(public_key=XRAY_KEY), exporter
    # TODO Mission 2: return the Langfuse client from get_client(), a new CallbackHandler(), and None
    raise NotImplementedError("make_tracer")


def print_tree(exporter: InMemorySpanExporter, show_io: bool = True) -> None:
    """Print the captured spans as an indented tree, oldest first."""
    spans = sorted(exporter.get_finished_spans(), key=lambda s: s.start_time)
    children: dict = {}
    for span in spans:
        parent = span.parent.span_id if span.parent else None
        children.setdefault(parent, []).append(span)
    ids = {span.context.span_id for span in spans}

    def walk(span, depth):
        ms = (span.end_time - span.start_time) / 1e6
        print(f"{'  ' * depth}└─ {span.name}  ({ms:,.0f} ms)")
        if show_io and span.attributes.get("langfuse.observation.type") == "tool":
            print(f"{'  ' * depth}     in:  {str(span.attributes.get('langfuse.observation.input'))[:120]}")
            print(f"{'  ' * depth}     out: {str(span.attributes.get('langfuse.observation.output'))[:120]}")
        for child in children.get(span.context.span_id, []):
            walk(child, depth + 1)

    for root in [s for s in spans if not s.parent or s.parent.span_id not in ids]:
        walk(root, 0)
