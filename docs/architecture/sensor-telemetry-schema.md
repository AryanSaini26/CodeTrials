# Sensor telemetry schema

One canonical, source-free event model. Every field is an enum, a hash, a data label, or a
timestamp — there is no field that can carry raw content.

| Field | Kind |
| --- | --- |
| event_id / trace_id / session_hash / agent_identity_hash / artifact_hash | hash |
| schema_version | const (1.0) |
| source_system / event_category / agent_category / tool_category / server_category | enum |
| permission_category / credential_scope_category / decision_category / risk_bucket | enum |
| data_labels | list of labels |
| created_at | timestamp |

`codetrials sensor schema export` writes the schema; `validate` and `explain` inspect it. Migration
(`schema migrate`) evolves 1.0 -> 1.1 with conservative defaults and preserves unknown future fields.
