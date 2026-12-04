# AI capabilities

Four capabilities run only after an explicit confirmation of case revision, evidence scope, goal and model-config fingerprint.

- Judge: per-claim supported/contradicted/mixed/unknown with actual source references.
- Explain: conflicts, dates, scope and missing evidence.
- Generate: a fact-check report with explicit unknowns.
- Plan: choose among `inspect_claims`, `read_sources`, `find_conflicts`; errors become observations.

BYOK: endpoint, model name and Fernet-encrypted key stay local. Saving does not call the model; a connection test only verifies the protocol. Source text is sent only after confirmation. Claims are never accepted as support for themselves; `ground_result` downgrades a non-unknown verdict that lacks an `S-` reference to unknown and records the unverified reason.

Boundary: lexical candidates only rank possible sources. They do not prove truth, and the model report is not a substitute for human review.
