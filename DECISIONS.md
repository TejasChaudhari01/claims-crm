# Decisions

Problems found in the sample hospital files, what we decided, and what we would do with more time.

## Data problems found

### Claim identity is messy
- Claim `1895285` appears twice for hospital `H02`: once as `1895285` and once as `  001895285` (leading spaces + zero padding), same patient, different `expected_amount` / status / `created_at`.
- A payment references `0001895285` for the same claim.

**Decision:** Normalize claim numbers by trimming whitespace and stripping leading zeros (preserving letter suffixes like `437517A`). Identity key is `(account_id, claim_number_norm)`.

### Newest file version wins
- The two `1895285` rows are clearly sequential hospital exports. The later `created_at` has status `Appealed` and a higher expected amount.

**Decision:** On import, sort by `created_at` and keep the newest as the live claim. Older versions are stored in `claim_revisions` for audit, not as separate live claims.

### Dates arrive in mixed formats (and some are junk)
- Mix of `YYYY-MM-DD` and `MM/DD/YYYY`.
- Sentinel / impossible denial receipt dates: `01/01/1900`, `1999-01-01`.
- One claim (`9526367`) has a blank `denial_received_date`.

**Decision:** Accept both common date formats. Treat sentinel dates and blanks as **unknown**. Appeal deadline = denial received + 180 days when known; otherwise `deadline_known=false` and the claim sorts after known deadlines in the work queue (still visible — missing data is a risk, not a reason to hide the claim).

### Money formatting is inconsistent
- Some amounts are plain decimals; others are `"$3,200.00"` / `"$27,118.42"`.

**Decision:** Strip `$`, commas, and parentheses before parsing to `Decimal`. Reject rows that still cannot parse and report them in import warnings.

### Payer names are inconsistent / blank
- Trailing spaces, ALL CAPS vs title case (`BLUEBONNET EMPLOYEE HEALTH` vs `Bluebonnet Employee Health`).
- Two claims have blank payer names.

**Decision:** Collapse whitespace and title-case for display/grouping. Keep blanks as empty and warn on import; do not invent a payer.

### Payments have duplicates and bad joins
- `PMT-243161` appears three times (including ` pmt-243161` with leading space / different case) for the same amount/date/claim.
- Payment for `H02` / `7837256` has **no** claim on `H02` (that claim number exists on `H01` and `H04`).
- Zero-padded claim number on a payment that should join to `1895285`.

**Decision:**
- Dedupe payments by normalized reference (`strip` + uppercase). First one wins; later ones count as duplicates.
- Match payments on `(account_id, claim_number_norm)` first.
- If that fails and exactly one claim exists with that number on another account, attach it and warn (wrong-account export).
- If ambiguous or missing, store the payment as unmatched (`matched=false`) so money is not silently dropped or double-counted on the wrong claim.
- Recovered dollars on the dashboard count **matched** payments only.

### Activities are cleaner but limited
- Only `Call` and `Note` appear in the sample; authors are initials-style names.

**Decision:** Support `Call`, `Email`, `Chat`, `Note` in the product. On import, coerce unknown types to `Note` with a warning. Best-effort map author surname to a seeded user; still store the author string from the file.

### Status vocabulary
- Sample uses: `New`, `In Review`, `Appealed`, `Paid`, `Denied - Final`.

**Decision:** Those five are the canonical statuses. Aliases normalize on import. Work queue includes only open statuses (`New`, `In Review`, `Appealed`).

## Product / domain decisions

1. **Appeal clock starts at denial receipt**, not denial date or date of service — matches the business rule in the challenge brief.
2. **Paid means money arrived.** Dashboard recovery totals come from the payments table, not from a status label alone. Analysts can still set status to `Paid` when the claim is resolved in their workflow.
3. **Final denial reopen requires a reason**, stored on `status_changes` with the acting user.
4. **Activity corrections are audited:** previous note, correction timestamp, actor, and reason are retained.
5. **Auth is required** for every mutating and read API (except health). JWT bearer tokens; passwords hashed with bcrypt.
6. **AI is provider-agnostic** via `LLM_BASE_URL` / `LLM_MODEL` / `LLM_API_KEY`. If the model server is down, return a deterministic fallback summary (`source: fallback`) so analysts are not blocked.
7. **Sample data auto-loads once** on empty DB startup so `README` can stay short; weekly imports go through the Import UI or `/api/imports`.

## Engineering choices

- **SQLite + SQLAlchemy 2.0** for zero-setup local runs; schema is ordinary SQL and can move to Postgres later.
- **FastAPI routers** split by auth / claims / imports / dashboard / AI.
- **Vite + React + TypeScript + Tailwind** for a fast, approachable UI without a heavy design system.
- **Vite proxy** to the API so the browser stays same-origin in local dev.
- **Tests** focus on normalization edge cases, import dedupe/versioning, auth, and work-queue/dashboard smoke.

## What I would do with more time

- Soft-delete / void payments and a reconciliation screen for unmatched payments.
- Preserve analyst status overrides when a newer hospital file arrives with a stale status (merge policy).
- Role-based access (analyst vs lead) and assignment of claims to owners.
- Structured call outcomes (promise-to-pay, needs records, etc.) separate from free-text notes — with clear labeling that payer-rep statements are unverified.
- Observability: request IDs, import metrics, LLM latency/error counters.
- Playwright smoke tests for the analyst happy path.
- Stronger PHI handling: field-level access logs, redacted exports, encrypted-at-rest option when leaving SQLite.
