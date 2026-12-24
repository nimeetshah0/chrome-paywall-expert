# Notice

`chrome-paywall-expert` is adapted from [`ABurakk/paywall-expert`](https://github.com/ABurakk/paywall-expert) (commit `65ffc71bdc958cd815d63b89e6e101c14f0a89f9`), used under the MIT License in [LICENSE](./LICENSE).

What changed in this adaptation:
- **Removed** Adapty's iOS App Store benchmark dataset (`data/benchmarks.json` and iOS-specific tables in `references/numbers.md`) because mobile App Store conversion/pricing benchmarks do not transfer reliably to Chrome extensions.
- **Added** directional Chrome extension conversion and pricing ranges (`Grade C`), explicitly labelled as industry norms rather than audited percentile studies.
- **Added** Chrome Web Store Developer Program Policy & Manifest V3 billing review checklist (`references/cws-review.md`).
- **Updated** `scripts/pw.py` with:
  - Payment-rail fee presets defaulting to Stripe standard (`2.9% + $0.30`), plus `stripe_billing`, `stripe_mor`, `paddle`, `extpay`, `polar`, and `custom` (and a new `fees` comparison subcommand).
  - Exact net break-even pricing and fixed the price-drop conversion-shift table (`+0%` to `+100%` when `new < old`).
  - Compound multi-plan variance support (`--plans-a` / `--plans-b`) in `compare`.
  - Explicit `--install-cr` vs `--view-cr` + `--reach` separation in `unit`, and Stripe net adjustment in `did` / `worth`.
  - Chrome-extension funnel steps (`cws_install`, `install_view`, `view_checkout`, `checkout_paid`, `view_trial`, `trial_paid`, `view_paid`, `install_paid`).
  - Separate local config/log namespace (`~/.chrome-paywall-expert/`).
