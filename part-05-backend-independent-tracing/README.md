# Part 5 — Backend-independent agent tracing

This example demonstrates a separation of concerns:

- **OpenInference** describes AI operations using AI-specific span semantics.
- **OpenTelemetry** provides the tracing API, SDK, context, and OTLP export.
- **The OpenTelemetry Collector** receives and routes telemetry.
- **Phoenix** is the example destination used to inspect the traces.

The agent code does not import Phoenix or use Phoenix-specific APIs. To send the same telemetry elsewhere, change the Collector's exporter configuration rather than changing the agent.

## Architecture

```text
agent.py
   |
   | OpenInference instrumentation + manual spans
   v
OpenTelemetry SDK
   |
   | OTLP/HTTP
   v
OpenTelemetry Collector
   |
   | OTLP/HTTP
   v
Phoenix (or another compatible OTLP backend)
```

## 1. Configure the environment

From the repository root:

```bash
cd part-05-backend-independent-tracing
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Add your OpenAI API key to `.env`. Never commit a real key.

## 2. Start Phoenix and the Collector

Docker Compose starts Phoenix and the Collector:

```bash
docker compose up -d
```

Open [http://localhost:6006](http://localhost:6006).

The application sends OTLP/HTTP to the Collector at `http://localhost:4318/v1/traces`. The Collector exports traces to Phoenix over the internal Compose network.

## 3. Run the example

```bash
python agent.py
```

The script simulates an order-lookup tool using a local fixture, then calls the OpenAI API to explain the result. In Phoenix, inspect the `agent.run`, `tool.lookup_order`, and automatically instrumented OpenAI spans.

The session ID is attached using OpenInference's session context. It groups related conversation traces; it does not itself provide conversation memory.

## 4. Change the observability destination

The application only knows the Collector endpoint. It does not know that Phoenix is running.

To send traces to another OTLP/HTTP-compatible backend:

1. Keep `OTEL_EXPORTER_OTLP_TRACES_ENDPOINT=http://localhost:4318/v1/traces` in the application environment.
2. Change `BACKEND_OTLP_ENDPOINT` in `docker-compose.yml` to the new backend's OTLP/HTTP base endpoint.
3. Apply any required authentication headers or TLS settings in the Collector exporter configuration.
4. Restart the Collector:

```bash
docker compose up -d --force-recreate otel-collector
```

No changes are required in `agent.py` or `telemetry.py`.

A backend may accept OTLP but still provide different AI-specific visualizations. Telemetry portability does not imply feature parity between observability products.

## 5. What to change when replacing the demo tool

`lookup_order` is deliberately a deterministic fixture, not a real integration. Replace its implementation with your own API or service call while keeping the span around the operation. Avoid recording credentials, payment details, or sensitive customer data in span attributes.

## Notes and limitations

- This is a focused instrumentation demo, not a production-ready support agent.
- The example uses one LLM call and one simulated tool call to keep the trace easy to inspect.
- OpenAI instrumentation can capture prompts and completions. Review instrumentation capture settings and apply redaction, access controls, retention, and sampling policies before using real customer data.
- The Collector config shows a simple OTLP/HTTP exporter. Backends that require authentication, custom headers, or a different protocol need corresponding exporter configuration.
- The Docker images use the `latest` tag for a quick local walkthrough. Pin tested versions before using this setup in CI or production.
