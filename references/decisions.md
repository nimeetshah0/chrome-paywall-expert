# Chrome Extension Monetization Decision Guide

Open only the decision relevant to the user's question. Trust grades:
- **A** — Randomized A/B tests / strong causal evidence
- **B** — Large descriptive product/SaaS data (common, not proven better)
- **C** — Directional Chrome extension industry norms or winners-only case studies
- **D** — Common UI patterns (counts only, no performance claim)

## 1. Raise or lower price? (Watch Stripe's `$0.30` fixed fee)

- **Default:** Run `pw.py fees` and `pw.py price` first. On Stripe standard (`2.9% + $0.30`), a `$2.99/mo` plan loses **12.9%** to fees (`$2.60` net) and `$4.99/mo` loses **8.9%** (`$4.55` net), while `$9.99/mo` drops to **5.9%** and `$39.99/yr` drops to **3.7%**. [B — exact math]
- Moving from `$4.99/mo` to `$6.99/mo` keeps 42.7% more **net** per buyer (`$4.55 → $6.49`), so you can lose ~30% of buyers and still break even on first payment.
- **Flips it:** First-payment break-even in `pw.py price` plus renewal/churn check after 2–3 billing cycles.

## 2. Monthly, annual, or lifetime / one-time?

- **Default:** Match billing cadence to usage frequency.
  - **Ongoing daily workflow:** Monthly + Annual (annual discounted ~20–35% to reduce Stripe fixed-fee drag, capture cash up front, and cut involuntary churn). [C]
  - **Occasional / bursty / single-purpose utility:** Consider a **one-time / lifetime** option alongside or instead of a subscription—browser users have high subscription fatigue for narrow tools, and a one-time payment (~1–2× annual price) avoids renewal churn and monthly `$0.30` fees. [C]
- **Flips it:** Ongoing API/AI/server cost per user (never offer unlimited lifetime if the extension pays variable per-use costs without a cap or BYOK).

## 3. How many plans & which pre-selected?

- **Default:** **1–2 plans** inside an extension popup (e.g., Monthly + Annual). Up to **3 plans** only on a dedicated upgrade tab (e.g., Monthly + Annual + Lifetime). Pre-select the plan you most want sold (often Annual for ongoing tools, clearly displaying the full billed total). [B/C]
- Adding extra tiers rarely increases conversion by itself—test plan structure (e.g., adding annual or lifetime) before tweaking minor copy. [A — adapted SaaS/app testing evidence]

## 4. Freemium vs. Reverse Trial vs. Opt-in Trial vs. Hard Paywall

- **Default:** Avoid install-time hard paywalls for consumer/utility Chrome extensions unless the brand already carries high pre-install intent—users who hit an immediate paywall on open frequently uninstall and leave 1-star CWS reviews. [C]
- **Freemium (usage/feature gate):** Best baseline for CWS discovery and ratings; keep a genuinely useful free core. [C]
- **Reverse trial (full Pro for 7–14 days, auto-downgrades to free with no card required):** Often outperforms passive freemium because users feel the Pro workflow before losing it; directional conversion `2–9%` (typical ~`4.5%`). [C]
- **Opt-in card-upfront trial:** Higher `trial → paid` (`15–45%`), lower starts; works best for high-intent B2B/dev workflows. [C]

## 5. When & where to show the paywall?

- **Default:** Show the upgrade prompt at the **exact moment of intent** when a user clicks a clearly badged Pro feature or hits a natural free limit—not on random timers or immediately after install. [C]
- Keep Pro features visible (badged/locked, never completely hidden) so free users discover what upgrading unlocks. [C]

## 6. Popup vs. Side Panel vs. Dedicated Upgrade Tab

- **Default:** Use the popup or in-page modal for a **compact trigger + teaser** (value + headline + quick CTA), and route full comparisons, FAQs, and Stripe Checkout launch to a **dedicated upgrade tab** so the flow never collapses when the popup loses focus. [D]

## 7. Auth & Stripe Checkout Handoff

- **Default:** Let users see prices and plans **without signing in first**. Use Stripe Checkout hosted in an external browser tab (MV3 compliant, handles Apple Pay / Google Pay / Link), and unlock Pro automatically via webhook + extension session sync (`chrome.storage` + backend JSON API) so users never have to hunt for a license key. [C]
- Include an obvious **"Already Pro? Sign in / Restore"** link in the popup and options page, and a one-click **"Manage subscription"** (Stripe Customer Portal) link for paying users. [C]
- Remember: **external checkout completion is typically `30–70%`**. Check checkout drop-off before blaming paywall copy! [C]

## 8. Discounts, Early-Adopter Pricing & Win-back

- **Default:** Keep discounts modest (≤ 30%) or tie them to **annual commitment** or **early-adopter pricing** ("Lock in $X while we're in v1") rather than fake countdown timers. [C]
- Win-back emails to churned/downgraded users convert better than spamming fresh free installs with steep discounts. [B/C]

## 9. Copy & Trust

- **Default:** Result-oriented headline (≤ 6 words), 3 concrete benefits, clear full billed total, explicit "Opens secure Stripe checkout · Cancel anytime in 2 clicks" reassurance line. [D]
- Show real CWS reviews or usage proof only—never invent numbers.

## 10. Testing with Modest Extension Traffic

- **Default:** Run `pw.py size` **before** building an A/B test. If your extension gets ~100–300 installs/day, detecting a small +10–15% relative lift can take months. [A — exact math]
- When traffic is too low for tight A/B tests:
  - Test **bigger swings** (e.g., pricing tier jump, reverse trial vs. freemium, annual default vs. monthly default).
  - Use **cohort before/after** cautiously (`pw.py did` if an unchanged segment exists), and track **uninstall rate + CWS rating trend** alongside net revenue per install.

# Weakest Step → Decision to Open

| Weak step | Open first |
|---|---|
| Low CWS visitor → install | Listing clarity, screenshots, upfront paid disclosure (`cws-review.md`) |
| Low paywall reach (`install → view < 20%`) | 5 (trigger placement & visible Pro badges) |
| Low `view → checkout` | 4 (model), 9 (value/copy), 6 (surface) |
| Low `checkout → paid (< 30%)` | 7 (Stripe handoff / auth friction), 1 (price shock) |
| Good conversion, low net revenue | 1 (raise price / cut fixed-fee drag), 2 (annual/lifetime) |
| Low power / not enough traffic | 10 (bolder swings & cohort tracking) |

# Chrome Extension Traps

- **Confusing `install → paid` with `paywall view → paid`:** Always keep denominators separate (`pw.py unit` enforces this).
- **Optimizing gross revenue instead of Stripe net:** Fixed `$0.30` per charge eats low-ticket monthly plans disproportionately.
- **Loading Stripe.js inside the extension:** MV3 rejection Blocker (`cws-review.md`). Always use an external web tab for checkout.
- **Copy-pasting mobile App Store advice:** Mobile IAP takes 15–30%, uses native StoreKit sheets, and sees far higher Day-0 onboarding purchases than browser extensions.
