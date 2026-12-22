# Trace one input to the screen

Use this when a value can be revoked, two versions coexist, or a summary and its source disagree. For a settled text edit, check the text and destination and finish.

## Start with the smallest check

1. **Name the question.** One person or agent owns the result. Pin the revision and the screen. Reuse a prior observation only if the relevant code, inputs and conditions still match. On a handoff, pick up the open question.
2. **Read both ends.** Follow the field from its writer, including any sibling service, through transformations to the visible control or exported value. Find the current output rule. An old example can be stale. If authority is unclear, hold the disputed behavior and name the decision needed.
3. **Look for an existing assertion first.** Check its expected value against that rule, independently of the implementation. Preserve a working legacy input. Pick a changed or invalid input where two plausible implementations disagree. Check the smallest observable difference that matters.
4. **Challenge the check.** In an isolated fixture, show a known good case passes and a plausible faulty output fails for the intended reason. If the test already covers both, reuse it. If the expectation itself is wrong, report the conflict before proposing a correction. Leave protected tests and locks intact.
5. **Report the result.** Give the revision, rule, expected and observed output, evidence, and any unverified step. For a consequential decision, ask an independent reviewer to challenge the particular claim. Keep existing approval and release gates.

## Worked example · a revoked ticket destination

In this fictional migration, a missing `route` key permits the old URL. A present `route` takes precedence, even when cancelled. The display spec requires a span around an unlinked label. A withdrawn ticket disappears.

| Input | Required fragment |
|---|---|
| `{"label":"R","url":"/old"}` | `<a href="/old">R</a>` |
| `{"label":"R","url":"/old","route":{"href":"/new"}}` | `<a href="/new">R</a>` |
| `{"label":"R","url":"/old","route":null}` | `<span>R</span>` |
| `{"label":"R","withdrawn":true}` | Empty string |

The smallest assertion for this renderer is

```python
assert render({"label": "R", "url": "/old", "route": None}) == "<span>R</span>"
```

The old link disappears in both `R` and `<span>R</span>`. Only the latter satisfies this particular contract. An exact fragment is appropriate here because the wrapper is specified. If only the interaction matters, check the accessible role, text and action instead of freezing incidental markup.

**Example handoff** — Ticket preview, fixture v2. A cancelled route produced bare `R`. The local check accepted bare text. The independent display check expected a span and failed. The old-only link passed. Hold the renderer change. Check that reverting the reader cannot revive cancelled URLs before rollback.

## Apply the same reasoning elsewhere

- **Availability.** A closed departure with spare capacity must offer zero new places. Check the selected departure and its neighbor. Preserve existing commitments.
- **Receipts.** Keep explicit zero distinct from missing. A request containing zero proves serialization. Only a separate read of the matching saved record can establish persistence.
- **Navigation.** A body link can hide a missing menu item from a static scan. Check that a keyboard user can reach the visible menu item and arrive at the specified section. Without a browser, leave that claim open.

Use fictional data. Discard only the disposable copy. A code reversal cannot undo an external effect. Verify the outcome before any retry.
