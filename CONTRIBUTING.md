# Contributing

Use Python 3.13 and `requirements-dev.lock`; browser tests additionally require `requirements-ui.lock` and Chromium. Keep changes small and state which invariant they affect. Do not commit databases, tokens, private course materials, or real sensor data.

Before proposing a change: run `make check test replay` and, for UI work, `make ui`. Python is formatted by Ruff. The browser is plain JavaScript/CSS/SVG; optional formatting: `npx prettier@3.6.2 --write civicrelay/assets/observatory.{js,css} civicrelay/assets/index.html`.

A new subscriber needs a stable name, its own tables, a bounded `apply` handler, a replay test and a documented recovery policy. Do not perform external calls inside a SQLite transaction. If changing the wire contract, add a compatibility/migration decision and regenerate both JSON contracts. Update the UML source, publication SVG and dashboard copy together if actor goals change. Link a test or counterexample for any new reliability claim.
