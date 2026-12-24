# Chrome Web Store & MV3 Review Check for Monetized Extensions

Always check official docs before a real submission decision—policies evolve:
- Program Policies: https://developer.chrome.com/docs/webstore/program-policies/
- MV3 Security & Remotely Hosted Code: https://developer.chrome.com/docs/extensions/develop/migrate/improve-security

Label every finding **Blocker** (clear policy/MV3 violation), **Risk** (likely reviewer friction or support issue), or **OK**, and quote the exact element, permission, or listing sentence. Never promise review approval.

## Checklist

| Check | Grade if missing | What to verify |
|---|---|---|
| Upfront payment disclosure in CWS listing | **Blocker** | If core functionality requires a paid plan, trial, or external account/subscription, state it clearly in the store listing description *before* install—never hide a paywall until after installation. |
| Seller identification | **Blocker** | Clearly state in the listing and/or checkout disclosure that **you, not Google**, are the seller and handle billing, refunds, and support. (Google deprecated native CWS payments.) |
| No remotely hosted executable code (MV3) | **Blocker** | No loading `https://js.stripe.com/...`, Paddle.js, remote paywall builders, `eval()`, or dynamic `<script>` tags inside the extension package. Run Stripe Checkout in an external web tab and exchange only JSON data with your entitlement API. |
| Single Purpose & minimal permissions | **Blocker** | Do not request `<all_urls>`, `tabs`, `webRequest`, or broad host permissions solely to inject upsell banners, track paywall views, or verify licenses. Every permission must tie directly to the extension's single purpose. |
| Privacy Policy URL & accurate data declarations | **Blocker** | Provide a live Privacy Policy URL in the Developer Dashboard. Data Use disclosures must match every auth token, email, license check, Stripe customer ID, and analytics event transmitted off-device. |
| No deceptive monetization or silent bait-and-switch | **Blocker** | No hidden auto-renewing charges, deceptive billing labels, fake urgency/countdowns, or silently turning previously advertised free core features into paid gates without clear notice. |
| No gated or incentivized CWS ratings | **Blocker** | Never unlock features, trials, or discounts in exchange for a Chrome Web Store rating/review, and never filter unhappy users away from posting a review. |
| Sign in / Restore / Manage & Cancel billing | **Risk** (**Blocker** if impossible) | Existing paying users must be able to sign in/restore entitlements from the popup or options page. Subscribers need a clear path to manage or cancel (e.g., Stripe Customer Portal link). |
| Price, billing period, and trial terms clarity | **Risk** | Full amount billed (e.g., `$39.99/year`), renewal cadence, trial duration, and post-trial charge must be clear before redirecting to Stripe Checkout. Never display an annual plan as "$3.33" without showing the actual billed total prominently. |
| Reviewer access & offline/API failure state | **Risk** | If Pro features require sign-in, provide reviewer test credentials or instructions in the CWS Developer Dashboard. If the entitlement/pricing API fails or is offline, show a graceful retry state rather than a blank screen or silent lock. |
| Terms of Use / Refund policy link | **Risk** | Link Terms, Privacy Policy, and refund/cancel contact on the upgrade page and Stripe Checkout settings. |

## Quick Audit Tip

When given a Chrome extension codebase, inspect:
1. `manifest.json` (`permissions`, `host_permissions`, `optional_host_permissions`, `content_security_policy`, `externally_connectable`).
2. Popup / Side Panel / Options HTML & JS for remote `<script src="https://...">`, `eval`, or `new Function`.
3. `fetch(...)` destinations to confirm data payloads match privacy declarations.
4. CWS store listing copy (if present) for upfront paid/freemium disclosure.
