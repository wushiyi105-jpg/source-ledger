# Product brief

Source Ledger is a local evidence review workbench for one operator. An investigation holds claims (`C-001`...), registered sources, human verdicts and model task results. Sources keep title, URL metadata, publication date, text SHA-256 and line count. Citations use `S-xxxx:start-end` and quote the exact lines.

The main loop is: create claims → add dated source text → inspect lexical candidates → record human verdict with citations → ask a BYOK model for supported/contradicted/mixed/unknown suggestions → compare the conflict matrix → edit and export the report.

Not included: live web retrieval, PDF parsing, hosted accounts, tenant isolation, automatic truth certification, or a claim that lexical matches are evidence.
