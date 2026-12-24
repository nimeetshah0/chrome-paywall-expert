# Chrome Extension Benchmarks & Payment-Rail Fees

> **Trust grade: Grade C (directional industry ranges, not an audited percentile study).**
> Unlike mobile App Store platforms, Chrome extensions use fragmented external billing (Stripe, Paddle, ExtensionPay, Polar), so no audited industry-wide percentile dataset exists. Use these ranges to sanity-check *where to look*—never as a substitute for your extension's own cohorts.

## Directional Conversion & Pricing Ranges (matches `pw.py bench`)

### Conversion Rates

| Metric | Denominator | All extensions | General Utility | Productivity | Developer / Niche B2B |
|---|---|---|---|---|---|
| `install_paid` | Installs → paid | 1.0–5.0% (typ 2.5%) | 1.0–4.0% (typ 2.0%) | 2.0–6.0% (typ 3.5%) | 3.0–8.0% (typ 5.0%) |
| `view_paid` | Paywall viewers → paid | 2.0–8.0% (typ 4.0%) | 1.5–6.0% (typ 3.0%) | 2.5–9.0% (typ 5.0%) | 4.0–12.0% (typ 7.0%) |
| `checkout_paid` | Stripe Checkout opens → paid | 30–70% (typ 50%) | 30–70% (typ 50%) | 30–70% (typ 50%) | 30–70% (typ 50%) |
| `trial_paid` | Opt-in trial starts → paid | 15–45% (typ 25%) | 15–45% (typ 25%) | 15–45% (typ 25%) | 15–45% (typ 25%) |
| `reverse_trial_paid` | Reverse-trial starts → paid | 2.0–9.0% (typ 4.5%) | 2.0–9.0% (typ 4.5%) | 2.0–9.0% (typ 4.5%) | 2.0–9.0% (typ 4.5%) |

### Typical Pricing Bands (USD, tax-exclusive)

| Metric | All extensions | General Utility | Productivity | Developer / Niche B2B |
|---|---|---|---|---|
| `price_monthly` | $3.00–$10.00 (typ $5.00) | $2.99–$7.99 (typ $4.99) | $4.99–$12.99 (typ $7.99) | $9.00–$29.00 (typ $15.00) |
| `price_annual` | $24.00–$79.00 (typ $39.00) | $19.99–$49.99 (typ $34.99) | $29.99–$89.00 (typ $49.99) | $79.00–$240.00 (typ $120.00) |
| `price_lifetime` | $19.00–$99.00 (typ $49.00) | $15.00–$59.00 (typ $29.00) | $29.00–$99.00 (typ $49.00) | $79.00–$299.00 (typ $149.00) |

## Payment-Rail Fee Comparison (Net Revenue & Effective Fee %)

Tax-exclusive (0% VAT), 0% refunds assumed. Run `python3 ./scripts/pw.py fees --price 2.99,4.99,9.99,29.99,49.99` to recalculate with custom VAT or refund rates.

| Gross Price | `stripe` (2.9% + $0.30) | `stripe_billing` (3.6% + $0.30) | `stripe_mor` (~6.4% + $0.30) | `paddle` (5.0% + $0.50) | `extpay` (7.9% + $0.30) | `polar` (4.0% + $0.40) |
|---|---|---|---|---|---|---|
| **$2.99** | $2.60 (12.9%) | $2.58 (13.6%) | $2.50 (16.4%) | $2.34 (21.7%) | $2.45 (17.9%) | $2.47 (17.4%) |
| **$4.99** | $4.55 (8.9%) | $4.51 (9.6%) | $4.37 (12.4%) | $4.24 (15.0%) | $4.30 (13.9%) | $4.39 (12.0%) |
| **$9.99** | $9.40 (5.9%) | $9.33 (6.6%) | $9.05 (9.4%) | $8.99 (10.0%) | $8.90 (10.9%) | $9.19 (8.0%) |
| **$29.99** | $28.82 (3.9%) | $28.61 (4.6%) | $27.77 (7.4%) | $27.99 (6.7%) | $27.32 (8.9%) | $28.39 (5.3%) |
| **$49.99** | $48.24 (3.5%) | $47.89 (4.2%) | $46.49 (7.0%) | $46.99 (6.0%) | $45.74 (8.5%) | $47.59 (4.8%) |

### Notes on Fees
- Standard Stripe (`2.9% + $0.30`) applies to domestic US cards; international cards, currency conversion, and Stripe Tax (~0.5%) add fees—pass `--fee-pct` / `--vat-pct` to `pw.py` when modeling international cohorts.
- If you use **Stripe Billing** for recurring subscriptions (+0.7%), pass `--provider stripe_billing`.
- **Lemon Squeezy** was acquired by Stripe and closed new store sign-ups; existing extensions typically compare Stripe Managed Payments (`stripe_mor`), Paddle (`paddle`), or Polar (`polar`) if they want a Merchant of Record to handle global VAT/sales tax.
