# Source Ledger

Source Ledger is a local fact-claim review workbench. Claims, source text, line-number citations, human verdicts and evidence-linked model reports live together in one investigation.

Version `0.1.0` is a runnable candidate, not a commercial acceptance. Live web retrieval, PDF parsing, real model quality and multi-tenant authentication are not implemented.

## Run

Requires Python 3.10+ and [uv](https://docs.astral.sh/uv/).

```powershell
uv sync --extra dev
uv run source-ledger serve
```

Open `http://127.0.0.1:8045` and configure BYOK at `/app/settings/ai`.

## Boundaries

- One local user, localhost by default; no public accounts or tenant isolation.
- URLs are metadata only; the app does not fetch them.
- Text/Markdown only; no PDF parsing.
- Lexical candidate matches are not fact verification; human verdicts need real line citations.

## Author

大钊 · 17382987315 · [wushiyi105-jpg](https://github.com/wushiyi105-jpg). MIT License.
