# Break the AI Patch

[Play the three SQL challenges](https://aryansaini.dev/break/). This learning exercise uses fictional data and deliberately incorrect AI-authored queries. It measures a player's counterexamples and repairs, not model performance.

## Reproduce

From frontend, run npm ci and npm run dev, then open /break/index.html. Alternatively serve this directory at any static path ending in a slash. Serve .wasm as application/wasm and .mjs as JavaScript. The public deployment copies the runtime files here to the portfolio's /break/ directory. Keep the SQLite license with the assets.

For the browser suite, install Playwright Chromium, run npm run build, then npm run test:e2e -- tests/break.spec.ts. The tests exercise four viewport sizes, all three counterexamples, failing and passing fixes, deep links, a simulated native share, saved progress and PNG export.

## Scoring

- Each starter dataset agrees with the incorrect query. The independent rule is a JavaScript function in cases.mjs. Orders and deliveries use monotonically increasing IDs. Only unassigned refunds may have a null foreign key.
- The first challenge requires one order and two paid payments. A second payment alone cannot duplicate a failed payment. The second needs one order and one unassigned refund. The third needs two deliveries of the same event with different amounts. These are minimum row counts for the allowed inputs.
- Retry Storm also compares three SQL implementations. Two rows can fool all three. Four rows are necessary to make all four totals different in the allowed domain. Bonus results never affect the base score or analytics.
- Fewer rows wins, then elapsed time from the first edit or test. The device saves the best score per puzzle. Share links open the initial puzzle without a spoiler. Scores are informal and editable on the client.
- Optional repairs run as a single SELECT in a fresh SQLite worker with an eight-second timeout. A fix must return one numeric result on the player's dataset and 100 reproducible generated datasets. Generated inputs can repeat. Passing does not prove correctness.
- Only after a successful test on changed data does the production host count an active browser. Local flags suppress duplicate play, solve and completion events across visits. The host stores daily totals split by broad source for first play, without a player ID. Sum break_player_* for active browsers, break_solver for first solves and break_finisher for all three solved. DNT, GPC, opt-outs and automated browsers are excluded. Blocked storage, multiple devices, deleted storage and shared devices affect the estimate. SQL and rows stay local. Run node --test tests/players.node.mjs to check the counting rules.

The bundled sql-wasm.js and sql-wasm.wasm are the unmodified dist assets from sql.js 1.13.0 (MIT, see sql-license.txt).
