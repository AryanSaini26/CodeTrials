# Observability Correlation

Observability correlation links incident categories to public-safe signal buckets from systems such
as Prometheus, Datadog, Grafana, Sentry, Honeycomb, New Relic, GitHub Actions, and custom JSON
fixtures.

Correlation artifacts include provider category, matched signal buckets, confidence, reason codes,
and limitations. They do not store raw metrics payloads, traces, stack traces, source, customer
identifiers, or provider secrets.

Correlation supports review; it is not a replacement for production monitoring or SRE judgment.

