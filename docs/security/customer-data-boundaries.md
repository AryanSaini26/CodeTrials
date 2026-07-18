# Customer-data boundaries

v4.4.1 public artifacts may contain only source-free categories:

- anonymous account IDs;
- buyer persona;
- pipeline stage counts;
- qualification status;
- pain category;
- objection category;
- pilot stage;
- pricing band;
- conversion bucket;
- outcome category;
- dates;
- aggregate metrics.

Private commercial and customer material must stay under `.codetrials/commercial/private/`, which is
gitignored:

- target lists;
- contacts;
- account research;
- call notes;
- pipeline records with real names;
- proposals;
- contract status;
- pilot observations;
- customer feedback.

Do not commit names, emails, private notes, exact negotiated prices, contract status, customer
systems, raw logs, source, prompts, tool arguments, repository identifiers, secrets, or support
conversations.

Generated reports must distinguish observed facts, customer-supplied facts, fixture results,
targets, hypotheses, unknowns, and limitations.
