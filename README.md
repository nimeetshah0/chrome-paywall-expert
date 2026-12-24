# Chrome Paywall Expert

**Ship it, hold it, or roll it back.** An AI agent skill and zero-dependency Python calculator for Chrome extension paywall, pricing, Stripe fee, and Chrome Web Store Manifest V3 review decisions.

## Example

Raising a monthly plan from `$4.99` to `$6.99` on Stripe standard (`2.9% + $0.30`):

```bash
python3 scripts/pw.py price --old 4.99 --new 6.99 --cr 3 --users 5000
```

```text
rail: Stripe standard (2.9% + $0.30) (tax-exclusive (0% VAT), refunds not removed)
gross $4.99 -> $6.99 (+40.1%) | net/buyer $4.5453 (8.9% fee) -> $6.4873 (7.2% fee)
first-payment net revenue breaks even at 0.701x old conversion (-29.9%)
old conversion 3% -> net break-even at 2.10%
```

Because of Stripe's fixed `$0.30` per transaction, a `+40.1%` gross price rise gives `+42.7%` more **net** revenue per buyer—so you can lose nearly 30% of buyers on first payment and still break even.

Compare payment rails at low ticket sizes:

```bash
python3 scripts/pw.py fees --price 2.99,4.99,9.99,39.99
```

## Install

Requires **Python 3.8+** with no external packages.

### Antigravity

Global skill:

```bash
git clone https://github.com/nimeetshah0/chrome-paywall-expert ~/.gemini/config/skills/chrome-paywall-expert
```

Or workspace-scoped (checked into your extension repo):

```bash
git clone https://github.com/nimeetshah0/chrome-paywall-expert .agents/skills/chrome-paywall-expert
```

### Claude Code

```bash
git clone https://github.com/nimeetshah0/chrome-paywall-expert ~/.claude/skills/chrome-paywall-expert
```

### Other Agents

Clone the repository into your agent's skills directory (or point the agent at `SKILL.md` and `scripts/pw.py`).

## Commands & Capabilities

| Job | What you get |
|---|---|
| `audit` | Audits a popup (`380×560`), side panel, Shadow DOM modal, upgrade tab (`900×680`), or Stripe Checkout flow with score, issues, and exact replacement copy |
| `test` | Verdict on an A/B or before/after test (supports single-price `--a/--b` and multi-plan `--plans-a/--plans-b` compound variance) |
| `price` | Exact net break-even and what-if table for price rises **or** drops after `% + fixed` payment-rail fees |
| `fees` | Compares net revenue and effective fee % across Stripe, Stripe Billing, Stripe Managed Payments, Paddle, ExtensionPay, and Polar |
| `compare` | Places conversion or pricing metrics against directional Chrome extension ranges (**Grade C**) |
| `next` | Diagnoses the weakest funnel step (`CWS → install → paywall view → checkout → paid`) and recommends one next move |
| `cws` | Chrome Web Store Developer Program Policy & Manifest V3 billing review check (`Blocker` / `Risk` / `OK`) |
| `build` | Designs a new extension paywall (offer, copy, layout, checkout handoff, test plan) using only verified facts |
| `log` | Lists or records past pricing/paywall decisions locally |

## Customize

Add standing rules for your extension to `~/.chrome-paywall-expert/rules.md` (one rule per line starting with `- `):

```markdown
- App: MyExt (Google Chrome extension).
- Payment rail: Stripe standard (2.9% + $0.30).
- Pricing floor: Never go below $4.99/month.
```

`scripts/pw.py` automatically loads and prints these rules so your constraints override general advice. Local decision history is stored separately at `~/.chrome-paywall-expert/decisions.jsonl`.

## Data & Limitations

- Default fee preset is **Stripe standard (`2.9% + $0.30`)**, tax-exclusive with 0% refunds assumed. Presets are included for `stripe_billing`, `stripe_mor`, `paddle`, `extpay`, `polar`, and `custom` (plus `--vat-pct` and `--refund-pct`).
- Chrome extension conversion and pricing ranges in `references/benchmarks.md` and `pw.py bench` are **Grade C directional industry norms**, not an audited percentile study. Your extension's own cohort data always takes precedence.
- A/B test math (`pw.py compare`) assumes random assignment, a single look at the end (no peeking), and first-payment net revenue unless LTV is supplied.

## License & Attribution

MIT License — see [LICENSE](./LICENSE). Adapted from [`ABurakk/paywall-expert`](https://github.com/ABurakk/paywall-expert); see [NOTICE.md](./NOTICE.md) for details of what changed.
