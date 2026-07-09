# Sensor replay lab

Replays sanitized canonical traces through the existing downstream systems' feed adapters. Replay
is **deterministic** and **read-only** — it never performs real external actions. It routes event
categories to Gateway/ADR/Trust/Red Team and records skipped or unsupported events honestly.

`sensor replay --from <store>` runs the full replay; `--target gateway|adr|trust` restricts routing.
