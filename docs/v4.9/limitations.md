# Known Limitations

- No global ACID or universal exactly-once guarantee.
- No universal rollback; irreversible effects require human recovery.
- External mutations are disabled by default and adapters are fixture/dry-run first.
- Native backend is single-process and intended for fixtures or controlled pilots.
- Temporal, Restate, DBOS, MCP, and A2A support is an integration mapping, not vendor certification.
- Public artifacts omit raw operational content by design.
- Commercial proof requires observed human evidence outside this repository.
