"""A small agent-like workflow with an observable tool call and LLM call.

Run Phoenix and the OpenTelemetry Collector with Docker Compose, then run
this script from this directory after configuring OPENAI_API_KEY in .env.
"""

import json
import os

from dotenv import load_dotenv

# Load environment configuration before telemetry.py reads OTEL_* variables.
load_dotenv()

from openai import OpenAI
from openinference.instrumentation import using_session

from telemetry import shutdown_telemetry, tracer

MODEL = os.getenv("OPENAI_MODEL", "gpt-4.1-mini")
SESSION_ID = os.getenv("SESSION_ID", "part-05-demo-session")

ORDER_FIXTURE = {
    "order_id": "ORD-1042",
    "status": "in_transit",
    "last_update": "Package departed the regional distribution centre",
    "estimated_delivery": "Tomorrow",
}


def lookup_order(order_id: str) -> dict:
    """Simulate a business tool; replace this with a real API in your app."""
    with tracer.start_as_current_span("tool.lookup_order") as span:
        span.set_attribute("openinference.span.kind", "TOOL")
        span.set_attribute("tool.name", "lookup_order")
        span.set_attribute("tool.input", order_id)

        # A deterministic fixture keeps the example runnable without another
        # service or database. This is intentionally not a real order lookup.
        result = ORDER_FIXTURE if order_id == ORDER_FIXTURE["order_id"] else {
            "error": "order_not_found",
            "order_id": order_id,
        }
        span.set_attribute("tool.output", json.dumps(result))
        return result


def run_agent(order_id: str) -> str:
    """Run one interaction, grouping its spans under a session."""
    client = OpenAI()

    with using_session(session_id=SESSION_ID):
        with tracer.start_as_current_span("agent.run") as span:
            span.set_attribute("openinference.span.kind", "AGENT")
            span.set_attribute("agent.name", "order_support_agent")

            order = lookup_order(order_id)
            response = client.chat.completions.create(
                model=MODEL,
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "You are a concise customer-support assistant. "
                            "Explain the supplied order data accurately. "
                            "Do not invent information or claim to have taken "
                            "actions that were not performed."
                        ),
                    },
                    {
                        "role": "user",
                        "content": (
                            f"Explain the latest status of order {order_id}. "
                            f"Order lookup result: {json.dumps(order)}"
                        ),
                    },
                ],
            )
            answer = response.choices[0].message.content or ""
            span.set_attribute("agent.outcome", "completed")
            return answer


if __name__ == "__main__":
    if not os.getenv("OPENAI_API_KEY"):
        raise SystemExit(
            "OPENAI_API_KEY is missing. Copy .env.example to .env and add your key."
        )

    try:
        print(run_agent("ORD-1042"))
    finally:
        shutdown_telemetry()
