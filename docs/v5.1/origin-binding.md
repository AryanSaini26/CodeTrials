# Origin binding

Origin Record v1 stores no identity payload. It hashes an existing CodeTrials identity-evidence
artifact, classifies its actor/source/trust domain, records source-free limitations, and signs that
binding through the Exchange signing provider. Unknown or missing identity evidence cannot be
silently promoted by a derived memory. Authenticity proves the configured origin produced the
record; it does not prove the origin was honest or the content true.

The controlled source channels are human direct statement, enterprise system of record, tool
output, agent output, web content, repository content, document, email/message, transaction result,
model-generated summary, imported memory, and unknown.
