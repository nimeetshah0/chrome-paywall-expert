# Chrome Extension Paywall & Checkout Audit

Work from what is visible (screenshot, HTML mockup, popup/panel code, or Stripe Checkout config). Write "not visible" for anything you cannot inspect (e.g., post-checkout redirect, email receipt, Stripe Customer Portal link).

## Chrome Extension Surfaces

Remember each surface's constraints:
- **Extension Popup (~360–400px wide):** Closes immediately when the user clicks away or opens Stripe Checkout. Keep it scannable—1 headline, 3 concise benefits, 1–2 plans max, clear button. Never cram a 3-column SaaS pricing matrix into a popup.
- **Side Panel:** Persistent context alongside the active tab; good for contextual upgrades and showing unlocked value next to live work.
- **In-page Modal (Shadow DOM):** High visibility at the moment of intent; isolate CSS cleanly inside Shadow DOM and make close (`Esc` / `×`) effortless so users don't uninstall or leave a 1-star CWS review.
- **Dedicated Upgrade Tab / Options Page:** Best place for full plan comparison (Monthly / Annual / Lifetime), FAQ, Terms/Privacy, and handing off to Stripe Checkout without losing context when the popup closes.
- **Stripe Checkout + Post-Checkout Handoff:** External tab. Clarify how the user gets back into the extension and confirm that Pro unlocks automatically (via auth/webhook/extension ping) without copying fragile license keys.

## 1. Five-Second Test

Answer as a stranger seeing the screen for the first time:
1. What do I get that I don't have right now?
2. What does it actually cost, how often am I billed, and is there a free trial?
3. What happens when I click the button (does it open Stripe in a new tab)?
4. How do I cancel or restore an existing purchase?

Any unclear answer is the #1 fix before copy polish.

## 2. Inventory

Headline (exact words) · surface (popup / side panel / modal / upgrade tab) · visual/product proof · feature list · plans & prices (gross + net via `pw.py fees`) · pre-selected plan · trial or reverse-trial terms · CTA button text · cancel/Stripe reassurance line · close/dismiss control · "Already Pro? Sign in / Restore" · Terms, Privacy, Support · post-checkout unlock flow.

## 3. Score (100 points)

| Area | Points | Full marks |
|---|---|---|
| Value | 25 | Headline names the user's result and matches the action they just tried |
| Offer | 25 | Plan mix, billing cadence, trial, and price fit extension usage and survive Stripe fees cleanly |
| Clarity | 20 | Actual billed price, cadence, trial end, and "opens Stripe Checkout" are obvious at a glance |
| Trust | 15 | Honest proof, clear cancel-anytime via Stripe Portal, easy dismiss, no dark patterns |
| Action | 10 | One obvious CTA whose label matches the next step |
| Craft | 5 | Fits target surface width cleanly (no popup scroll mess), strong contrast, clean keyboard/close behavior |

If an area isn't visible, omit it and rescale to 100 while naming what was omitted. The score compares versions—it is **not** a conversion forecast.

## 4. Chrome-Specific Mismatches to Flag

- **Popup overflow / dense table:** 3+ plans or long FAQ stuffed into a 360px popup.
- **Stripe fixed-fee drag:** Low-ticket monthly plan (e.g., `$1.99–$2.99/mo`) losing ~13–18% per payment to Stripe's `$0.30` fixed fee (run `pw.py fees`).
- **Context loss on redirect:** Clicking Upgrade closes the popup and dumps the user on Stripe with no clear branding, plan summary, or "return to the extension" activation state.
- **Forced account wall before seeing prices:** Asking users to create an account/password *before* showing plans or value.
- **Misleading "free" framing:** Listing says free on CWS, or headline says "Free" with no trial—also a CWS Blocker.
- **Per-month math bigger than billed total:** Showing "$3.33/mo" huge while "$39.99 billed yearly" is tiny grey text.
- **Missing restore / sign-in path:** Reinstalling Chrome or switching profiles leaves paid users locked out with no obvious "Already Pro?" link.
- **Manual license key friction:** Requiring copy-paste of long Stripe/webhook keys instead of automatic sign-in/token sync.

## 5. Check Data & CWS Compliance

- Run `pw.py fees` on the visible plan prices and `pw.py bench` if comparing prices/conversion (label as Grade C directional ranges).
- Run the checklist in [cws-review.md](./cws-review.md). Report **Blockers** before growth suggestions.

## 6. Output Format

1. **Verdict:** `SHIP`, `FIX FIRST`, or `HOLD`, one sentence, plus total score and per-area breakdown.
2. **CWS / MV3 Blockers** (if any).
3. **Table (max 6 rows):** `Element | Now | Problem | Change to (exact replacement copy)`.
4. **Up to 3 ranked tests**, each with metric and sample size (`pw.py size`).

Never write fake reviews, ratings, user counts, or awards—use bracket slots like `[a real CWS review]`. Always supply concrete replacement wording.

---

# Building a Chrome Extension Paywall

Before writing copy or UI:
1. Check `~/.chrome-paywall-expert/rules.md` and run `pw.py fees` on the proposed prices.
2. Show **Known** vs. **Missing** lists first. Never invent features, limits, or user counts.
3. Settle the **offer** first (plans, gross & Stripe net prices, trial/reverse-trial, default selection), then the **surface** (popup teaser vs. dedicated upgrade tab).
4. Copy order: result headline (≤ 6 words) → 3 concrete benefits (Known items or bracket slots) → plan selector → readable billing & cancel line → primary CTA (matching Stripe redirect) → `Already Pro? Sign in` + Terms / Privacy / Support.
5. Make two variants that differ in **one strategic idea** (e.g., reverse trial vs. contextual hard limit, or annual-default vs. monthly-default)—never just button colors.
6. Delivery: follow the extension repo's existing UI stack if working inside the repo; otherwise build one self-contained HTML mockup sized to **380×560** (popup) or **900×680** (upgrade tab) and inspect it visually.
7. Never hard-code remote scripts (MV3 rule). Fetch pricing/entitlements as JSON from your backend or bundle static config in the extension package.
8. End with one test plan (`pw.py size`). If traffic is too small for an A/B test, state that honestly and define a cohort rollback threshold.

**Claims check (last step):**
- Unconfirmed features, limits, or counts become bracket slots (`[limit]`, `[feature 2]`).
- Auto-renewing plans always say they renew, at what billed price, and how often.
- Charge line and cancel line stay readable—never tiny low-contrast grey text.
