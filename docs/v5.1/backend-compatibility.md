# Memory backend compatibility

The provider-neutral adapter contract exposes detection, read, write, compare-and-set, delete,
search, snapshot, export, write verification, delete verification, and limitations. The status
vocabulary is `native`, `transaction_verified`, `fixture_validated`, `delegated_verification`,
`import_only`, `experimental`, and `unsupported`. “Fixture validated” never means a live vendor
deployment was certified.

| Adapter | Status | Verified contract and caveat |
|---|---|---|
| OpenAI Agents SDK SQLite | transaction_verified | Session history; local fixture CAS. [Sessions](https://openai.github.io/openai-agents-python/sessions/) |
| OpenAI Agents Redis/SQLAlchemy/MongoDB/Dapr | delegated_verification | Documented session shapes; live backend behavior is delegated. [Sessions](https://openai.github.io/openai-agents-python/sessions/) |
| OpenAI Agents encrypted session | fixture_validated | Wrapper and TTL semantics; provider owns encryption. [Encrypted session](https://openai.github.io/openai-agents-python/sessions/encrypted_session/) |
| OpenAI Sandbox Memory | experimental | Conversation history is separated from generated memory. No stable public adapter contract was found on 2026-08-02, so this is not presented as vendor conformance. [OpenAI developer docs](https://developers.openai.com/) |
| LangGraph Store | fixture_validated | Namespace/key JSON documents and search. [Long-term memory](https://docs.langchain.com/oss/python/langchain/long-term-memory) |
| Letta | fixture_validated | Memory blocks, read-only blocks, and archival memory; direct shared-block edits are last-write-wins. [Context hierarchy](https://docs.letta.com/guides/core-concepts/memory/context-hierarchy) |
| Mem0 | fixture_validated | Scoped CRUD/search; platform and OSS versions differ. [API](https://docs.mem0.ai/api-reference) |
| Zep / Graphiti | fixture_validated | Episodes, temporal graph, hybrid search, and namespaces. [Graphiti](https://help.getzep.com/graphiti/getting-started/overview) |
| Redis reference | transaction_verified | Key/value plus secondary vector indexes; live server guarantees delegated. [Search/indexing](https://redis.io/docs/latest/develop/ai/redisvl/concepts/search-and-indexing/) |
| PostgreSQL reference | transaction_verified | SQL transactions with optional pgvector semantics. [pgvector](https://github.com/pgvector/pgvector) |
| Generic vector store | delegated_verification | Metadata filtering; approximate recall and delete propagation remain provider-specific. |
| Filesystem/Markdown | native | Contained, metadata-only coding-agent memory with single-process guarantees. |
| SAIHM draft-00 | experimental | Hash-only import/export projection. It is an individual Internet-Draft, not an IETF standard; encryption, wallet, chain, and erasure features are not implemented. [Datatracker](https://datatracker.ietf.org/doc/draft-saihm-memory-protocol/00/) |

These documentation contracts were reviewed on 2026-08-02. Vendor SDKs must be pinned and their
live behavior reverified by each deployment.
