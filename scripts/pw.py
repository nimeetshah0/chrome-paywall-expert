#!/usr/bin/env python3
"""Chrome extension paywall & pricing decisions: Stripe net fees, funnel diagnosis,
multi-plan A/B verdicts, directional ranges, money impact, and decision log.
Python 3.8+, standard library only (no external packages, no network calls).

  pw.py fees     --price 2.99,4.99,9.99,39.99
  pw.py price    --old 4.99 --new 6.99 --cr 3 --users 5000
  pw.py compare  --a 2000,60,4.55 --b 2000,52,6.40
  pw.py compare  --plans-a "2000:40@4.55,20@37.54" --plans-b "2000:30@6.40,28@47.25"
  pw.py did      --before 1000,30 --after 1000,45 --ctrl-before 1000,32 --ctrl-after 1000,33 --old 4.99 --new 6.99
  pw.py size     --base 3 --lift 25 --daily 150
  pw.py bench    --metric install_paid --category productivity --value 2.2
  pw.py funnel   --category productivity --installs 2000 --views 800 --checkouts 90 --paid 45
  pw.py unit     --install-cr 3 --gross 4.99 --cpi 0.25
  pw.py worth    --users 5000 --from 2 --to 3 --gross 4.99
  pw.py log add  --app MyExt --segment US --change "4.99 -> 6.99" --decision HOLD --result "p=0.22" --next "wait"
  pw.py log list --app MyExt
Percentages are plain numbers: 3 means 3%.
"""
import argparse, datetime, json, math, os, sys
from statistics import NormalDist

N = NormalDist()

# Payment-rail fee presets (percentage + fixed USD per transaction)
PROVIDERS = {
    "stripe": (2.9, 0.30, "Stripe standard (2.9% + $0.30)"),
    "stripe_billing": (3.6, 0.30, "Stripe + Billing (3.6% + $0.30)"),
    "stripe_mor": (6.4, 0.30, "Stripe Managed Payments (~6.4% + $0.30)"),
    "paddle": (5.0, 0.50, "Paddle MoR (5.0% + $0.50)"),
    "extpay": (7.9, 0.30, "ExtensionPay + Stripe (7.9% + $0.30)"),
    "polar": (4.0, 0.40, "Polar MoR (4.0% + $0.40)"),
}

# Directional Chrome extension reference bands: (low, typical, high)
# Grade C — industry norms from public indie/extension analyses, NOT an audited percentile study.
CATS = {
    "all": "All Chrome extensions",
    "utility": "General Utility",
    "productivity": "Productivity",
    "dev_b2b": "Developer / Niche B2B",
}

BENCH = {
    "install_paid": {
        "all": (1.0, 2.5, 5.0),
        "utility": (1.0, 2.0, 4.0),
        "productivity": (2.0, 3.5, 6.0),
        "dev_b2b": (3.0, 5.0, 8.0),
    },
    "view_paid": {
        "all": (2.0, 4.0, 8.0),
        "utility": (1.5, 3.0, 6.0),
        "productivity": (2.5, 5.0, 9.0),
        "dev_b2b": (4.0, 7.0, 12.0),
    },
    "checkout_paid": {
        "all": (30.0, 50.0, 70.0),
        "utility": (30.0, 50.0, 70.0),
        "productivity": (30.0, 50.0, 70.0),
        "dev_b2b": (30.0, 50.0, 70.0),
    },
    "trial_paid": {
        "all": (15.0, 25.0, 45.0),
        "utility": (15.0, 25.0, 45.0),
        "productivity": (15.0, 25.0, 45.0),
        "dev_b2b": (15.0, 25.0, 45.0),
    },
    "reverse_trial_paid": {
        "all": (2.0, 4.5, 9.0),
        "utility": (2.0, 4.5, 9.0),
        "productivity": (2.0, 4.5, 9.0),
        "dev_b2b": (2.0, 4.5, 9.0),
    },
    "price_monthly": {
        "all": (3.0, 5.0, 10.0),
        "utility": (2.99, 4.99, 7.99),
        "productivity": (4.99, 7.99, 12.99),
        "dev_b2b": (9.0, 15.0, 29.0),
    },
    "price_annual": {
        "all": (24.0, 39.0, 79.0),
        "utility": (19.99, 34.99, 49.99),
        "productivity": (29.99, 49.99, 89.0),
        "dev_b2b": (79.0, 120.0, 240.0),
    },
    "price_lifetime": {
        "all": (19.0, 49.0, 99.0),
        "utility": (15.0, 29.0, 59.0),
        "productivity": (29.0, 49.0, 99.0),
        "dev_b2b": (79.0, 149.0, 299.0),
    },
}

PRICE_METRICS = {"price_monthly", "price_annual", "price_lifetime"}
BENCH_SOURCE = (
    "source: directional Chrome extension ranges "
    "[Grade C — industry norms, not an audited percentile study]; own history beats ranges"
)
LOG = os.environ.get("PAYWALL_LOG") or os.path.expanduser(
    "~/.chrome-paywall-expert/decisions.jsonl"
)


def die(msg):
    sys.exit("error: " + msg)


def pct(x, d=2):
    return f"{100 * x:.{d}f}%"


def add_fee_args(p):
    p.add_argument(
        "--provider",
        default="stripe",
        choices=list(PROVIDERS) + ["custom"],
        help="payment provider fee preset (default: stripe)",
    )
    p.add_argument("--fee-pct", type=float, help="override percentage fee (e.g. 2.9)")
    p.add_argument("--fee-fixed", type=float, help="override fixed fee in USD (e.g. 0.30)")
    p.add_argument(
        "--vat-pct",
        type=float,
        default=0.0,
        help="VAT/sales tax included in gross price (default: 0 = tax-exclusive)",
    )
    p.add_argument(
        "--refund-pct",
        type=float,
        default=0.0,
        help="expected refund/chargeback percent (default: 0)",
    )


def resolve_fees(a):
    if a.provider == "custom":
        if a.fee_pct is None and a.fee_fixed is None:
            die("--provider custom requires --fee-pct and/or --fee-fixed")
        fee_pct = a.fee_pct if a.fee_pct is not None else 0.0
        fee_fixed = a.fee_fixed if a.fee_fixed is not None else 0.0
        label = f"Custom ({fee_pct:g}% + ${fee_fixed:.2f})"
    else:
        base_pct, base_fixed, label = PROVIDERS[a.provider]
        fee_pct = a.fee_pct if a.fee_pct is not None else base_pct
        fee_fixed = a.fee_fixed if a.fee_fixed is not None else base_fixed
        if a.fee_pct is not None or a.fee_fixed is not None:
            label = f"{a.provider} override ({fee_pct:g}% + ${fee_fixed:.2f})"
    if not (0 <= fee_pct < 100):
        die("--fee-pct must be >= 0 and < 100")
    if fee_fixed < 0:
        die("--fee-fixed must be >= 0")
    if not (0 <= a.vat_pct < 100):
        die("--vat-pct must be >= 0 and < 100")
    if not (0 <= a.refund_pct < 100):
        die("--refund-pct must be >= 0 and < 100")
    return fee_pct, fee_fixed, a.vat_pct, a.refund_pct, label


def net_amount(gross, fee_pct, fee_fixed, vat_pct=0.0, refund_pct=0.0):
    if gross <= 0:
        die("gross price must be > 0")
    if not (0 <= fee_pct < 100) or fee_fixed < 0:
        die("invalid fee parameters")
    if not (0 <= vat_pct < 100) or not (0 <= refund_pct < 100):
        die("invalid tax or refund percentage")
    pre_tax = gross / (1.0 + vat_pct / 100.0)
    processor_fee = gross * (fee_pct / 100.0) + fee_fixed
    net = max(0.0, (pre_tax - processor_fee) * (1.0 - refund_pct / 100.0))
    eff_fee_pct = 100.0 * (1.0 - net / gross) if gross > 0 else 0.0
    return net, eff_fee_pct


def fee_note(vat_pct, refund_pct):
    parts = []
    parts.append(f"tax-inclusive {vat_pct:g}% VAT removed" if vat_pct else "tax-exclusive (0% VAT)")
    parts.append(f"{refund_pct:g}% refunds removed" if refund_pct else "refunds not removed")
    return ", ".join(parts)


def resolve_category(s):
    key = s.strip().lower().replace("-", "_")
    if key in CATS:
        return key
    aliases = {
        "all": "all",
        "general": "utility",
        "utilities": "utility",
        "util": "utility",
        "prod": "productivity",
        "dev": "dev_b2b",
        "developer": "dev_b2b",
        "b2b": "dev_b2b",
        "pro": "dev_b2b",
        "niche": "dev_b2b",
    }
    if key in aliases:
        return aliases[key]
    for k, label in CATS.items():
        if key in k or key in label.lower():
            return k
    die(f"category '{s}' not covered. Use one of: {', '.join(CATS)}")


def place_band(v, band):
    lo, typ, hi = band
    if v < lo:
        return "below typical range"
    if v > hi:
        return "above typical range"
    return "within typical range"


def check(n, k):
    if n <= 0 or k < 0 or k > n:
        die("need users > 0 and 0 <= buyers <= users")


def wilson(k, n, z=1.96):
    p, d = k / n, 1 + z * z / n
    m = p + z * z / (2 * n)
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return max(0.0, (m - h) / d), min(1.0, (m + h) / d)


def per_group(p1, p2, power=80.0):
    z = N.inv_cdf(0.975) + N.inv_cdf(power / 100.0)
    return math.ceil(z * z * (p1 * (1 - p1) + p2 * (1 - p2)) / (p1 - p2) ** 2)


def parse_nums(s, expected):
    try:
        v = [float(x.strip()) for x in s.split(",") if x.strip() != ""]
    except ValueError:
        v = []
    if len(v) != expected:
        die(f"expected {expected} comma-separated numbers, got '{s}'")
    return v


def parse_plan_arm(s):
    if ":" not in s:
        die(f"expected 'users:k1@v1,k2@v2,...', got '{s}'")
    users_part, plans_part = s.split(":", 1)
    try:
        n = float(users_part.strip())
    except ValueError:
        die(f"invalid user count in '{s}'")
    if n <= 0:
        die("users must be > 0")
    entries = []
    for item in plans_part.split(","):
        item = item.strip()
        if not item:
            continue
        if "@" not in item:
            die(f"expected 'buyers@net_value' entry, got '{item}' in '{s}'")
        k_s, v_s = item.split("@", 1)
        try:
            k, v = float(k_s.strip()), float(v_s.strip())
        except ValueError:
            die(f"invalid numbers in '{item}'")
        if k < 0 or v < 0:
            die(f"buyers and net value must be >= 0 in '{item}'")
        entries.append((k, v))
    if not entries:
        die(f"no plan entries found in '{s}'")
    total_k = sum(k for k, _ in entries)
    if total_k > n:
        die(f"sum of buyers ({total_k:g}) exceeds users ({n:g}) in '{s}'")
    return n, total_k, entries


def arm_stats(n, total_k, entries):
    p = total_k / n
    if total_k == 0:
        return p, 0.0, 0.0, 0.0
    mu = sum(k * v for k, v in entries) / total_k
    var_v = sum(k * (v - mu) ** 2 for k, v in entries) / total_k
    r = p * mu
    var_r = (p * var_v + p * (1.0 - p) * mu * mu) / n
    return p, mu, r, var_r


def cmd_fees(a):
    try:
        prices = [float(x.strip()) for x in a.price.split(",") if x.strip()]
    except ValueError:
        die("expected comma-separated numeric prices, e.g. --price 2.99,4.99,9.99,39.99")
    if not prices or any(x <= 0 for x in prices):
        die("all prices must be positive numbers")
    if not (0 <= a.vat_pct < 100) or not (0 <= a.refund_pct < 100):
        die("--vat-pct and --refund-pct must be >= 0 and < 100")

    print(f"Payment-rail net revenue comparison ({fee_note(a.vat_pct, a.refund_pct)}):")
    header = "Price   | " + " | ".join(f"{name:<15}" for name in PROVIDERS)
    print(header)
    print("-" * len(header))
    for g in prices:
        cells = []
        for fee_pct, fee_fixed, _ in PROVIDERS.values():
            net, eff = net_amount(g, fee_pct, fee_fixed, a.vat_pct, a.refund_pct)
            cells.append(f"${net:5.2f} ({eff:4.1f}%)")
        print(f"${g:<6.2f} | " + " | ".join(f"{c:<15}" for c in cells))
    print("\nPresets:")
    for name, (_, _, label) in PROVIDERS.items():
        print(f"  {name:<15} {label}")
    print("note: fixed per-transaction fees ($0.30-$0.50) create heavy drag on low-ticket monthly plans ($2.99-$4.99).")


def cmd_price(a):
    if a.old <= 0 or a.new <= 0:
        die("prices must be positive")
    if math.isclose(a.old, a.new, rel_tol=1e-9, abs_tol=1e-9):
        die("--old and --new must differ")
    fee_pct, fee_fixed, vat_pct, refund_pct, label = resolve_fees(a)
    n1, eff1 = net_amount(a.old, fee_pct, fee_fixed, vat_pct, refund_pct)
    n2, eff2 = net_amount(a.new, fee_pct, fee_fixed, vat_pct, refund_pct)
    if n1 <= 0 or n2 <= 0:
        die("net revenue per buyer must be > 0 after fees/tax/refunds")
    be = n1 / n2
    gross_ch = 100.0 * (a.new / a.old - 1.0)
    print(f"rail: {label} ({fee_note(vat_pct, refund_pct)})")
    print(
        f"gross ${a.old:.2f} -> ${a.new:.2f} ({gross_ch:+.1f}%) | "
        f"net/buyer ${n1:.4f} ({eff1:.1f}% fee) -> ${n2:.4f} ({eff2:.1f}% fee)"
    )
    print(
        f"first-payment net revenue breaks even at {be:.3f}x old conversion "
        f"({100.0 * (be - 1.0):+.1f}%)"
    )
    if a.cr is not None:
        if not (0 < a.cr < 100):
            die("--cr must be between 0 and 100")
        if a.users <= 0:
            die("--users must be > 0")
        p1 = a.cr / 100.0
        print(f"old conversion {a.cr:g}% -> net break-even at {a.cr * be:.2f}%")
        shifts = (
            (0, -5, -10, -15, -20, -25, -30, -40)
            if a.new > a.old
            else (0, 10, 20, 30, 40, 50, 75, 100)
        )
        print(
            f"\nif conversion moves by | becomes | net change per {a.users:g} users "
            f"| users/group (A/B) | per cell (DiD w/ ctrl)"
        )
        z = N.inv_cdf(0.975) + N.inv_cdf(0.8)
        for ch in shifts:
            p2 = p1 * (1.0 + ch / 100.0)
            if not (0 < p2 < 1):
                continue
            d = p2 * n2 - p1 * n1
            if abs(d) > 1e-9:
                var_sum = n1**2 * p1 * (1.0 - p1) + n2**2 * p2 * (1.0 - p2)
                n_grp = math.ceil(z * z * var_sum / (d * d))
                grp_s = f"{n_grp:,}"
                did_s = f"{2 * n_grp:,}"
            else:
                grp_s = "n/a (break-even)"
                did_s = "n/a"
            print(
                f"  {ch:+4d}% | {100 * p2:6.2f}% | ${a.users * d:+,.0f} "
                f"| {grp_s} | {did_s}"
            )
        print(
            "\nthese rows are what-ifs, not forecasts. First payment only: renewals/LTV "
            "and churn changes can move the answer."
        )
    else:
        print("first payment only; add --cr and --users to see the what-if revenue & sample-size table.")


def cmd_compare(a):
    single = a.a is not None or a.b is not None
    multi = a.plans_a is not None or a.plans_b is not None
    if single and multi:
        die("use either --a/--b OR --plans-a/--plans-b, not both")
    if single:
        if not (a.a and a.b):
            die("provide both --a and --b")
        n1, k1, v1 = parse_nums(a.a, 3)
        n2, k2, v2 = parse_nums(a.b, 3)
        if v1 < 0 or v2 < 0:
            die("net value per buyer must be >= 0")
        check(n1, k1)
        check(n2, k2)
        e1, e2 = [(k1, v1)], [(k2, v2)]
        mode = "single"
    elif multi:
        if not (a.plans_a and a.plans_b):
            die("provide both --plans-a and --plans-b")
        n1, k1, e1 = parse_plan_arm(a.plans_a)
        n2, k2, e2 = parse_plan_arm(a.plans_b)
        mode = "multi"
    else:
        die("provide either --a/--b or --plans-a/--plans-b")

    p1, mu1, r1, var_r1 = arm_stats(n1, k1, e1)
    p2, mu2, r2, var_r2 = arm_stats(n2, k2, e2)
    pool = (k1 + k2) / (n1 + n2)
    se0 = math.sqrt(pool * (1.0 - pool) * (1.0 / n1 + 1.0 / n2))
    pc = 2.0 * (1.0 - N.cdf(abs(p2 - p1) / se0)) if se0 > 0 else 1.0
    se = math.sqrt(var_r1 + var_r2)
    d = r2 - r1
    lo, hi = d - 1.96 * se, d + 1.96 * se
    rel = lambda y, x: f"{100.0 * (y / x - 1.0):+.1f}%" if x else "n/a"

    print(f"conversion      A {pct(p1)} ({k1:g}/{n1:g})  B {pct(p2)} ({k2:g}/{n2:g})  {rel(p2, p1)}  p={pc:.3f}")
    if mode == "multi":
        print(f"avg net/buyer   A ${mu1:.2f}  B ${mu2:.2f}  {rel(mu2, mu1)}  (compound multi-plan variance included)")
    print(f"net rev/user    A ${r1:.4f}  B ${r2:.4f}  {rel(r2, r1)}")
    print(f"B-A per user    {d:+.4f}  95% range {lo:+.4f} to {hi:+.4f}  (SE {se:.4f})")
    if se > 0:
        print(f"chance B earns more (normal approx): {pct(N.cdf(d / se), 0)}")

    small = min(k1, k2, n1 - k1, n2 - k2) < 25
    if small:
        verdict = "HOLD, TOO SMALL: under 25 buyers (or non-buyers) in one group; no decision possible"
    elif lo > 0:
        verdict = "SHIP B: net revenue per user is higher"
    elif hi < 0:
        verdict = "ROLL BACK to A: B earns less net revenue per user"
    else:
        verdict = "HOLD, NO CLEAR WINNER: 95% range includes zero"
    print("verdict:", verdict)

    if (lo <= 0 <= hi or small) and abs(d) > 1e-12 and se > 0:
        m = ((1.96 + 0.84) * se / d) ** 2
        if m > 1:
            print(
                f"needed: about {math.ceil(n1 * m):,} users in A and {math.ceil(n2 * m):,} in B "
                f"for 80% power on net revenue/user, if today's gap is real"
            )
        print("if the old group cannot grow, check 'size --fixed <its users>'")

    if mode == "single":
        print("assumes fixed net value per buyer; for multi-plan tests use --plans-a / --plans-b")
    print("assumes random assignment and one look at the end (no peeking)")
    if a.before_after:
        print("WARNING before/after: CWS ranking, traffic source, season or features may confound this. Use 'did' with a control.")


def cmd_did(a):
    g = [parse_nums(x, 2) for x in (a.before, a.after, a.ctrl_before, a.ctrl_after)]
    for n, k in g:
        check(n, k)
        if k == 0 or k == n:
            die("each group needs both buyers and non-buyers")
    p = [k / n for n, k in g]
    lr = math.log(p[1] / p[0]) - math.log(p[3] / p[2])
    se = math.sqrt(sum((1.0 - q) / k for q, (_, k) in zip(p, g)))
    e = lambda x: f"{100.0 * (math.exp(x) - 1.0):+.1f}%"

    if (a.old is None) != (a.new is None):
        die("give both --old and --new, above 0")
    word = "conversion"
    if a.old is not None:
        if min(a.old, a.new) <= 0:
            die("--old and --new must be > 0")
        if a.raw_net:
            n_old, n_new = a.old, a.new
            print(f"using raw net values per buyer: ${n_old:.4f} -> ${n_new:.4f}")
        else:
            fee_pct, fee_fixed, vat_pct, refund_pct, label = resolve_fees(a)
            n_old, _ = net_amount(a.old, fee_pct, fee_fixed, vat_pct, refund_pct)
            n_new, _ = net_amount(a.new, fee_pct, fee_fixed, vat_pct, refund_pct)
            if n_old <= 0 or n_new <= 0:
                die("net values must be > 0 after fees")
            print(
                f"rail: {label} ({fee_note(vat_pct, refund_pct)}) | "
                f"net/buyer ${n_old:.4f} -> ${n_new:.4f}"
            )
        lr += math.log(n_new / n_old)
        word = "first-payment net revenue per user"

    lo, hi = lr - 1.96 * se, lr + 1.96 * se
    pv = 2.0 * (1.0 - N.cdf(abs(lr) / se)) if se > 0 else 1.0
    print(f"changed group   {pct(p[0])} -> {pct(p[1])} ({e(math.log(p[1] / p[0]))})")
    print(f"control group   {pct(p[2])} -> {pct(p[3])} ({e(math.log(p[3] / p[2]))})")
    print(f"effect on {word}, control move removed: {e(lr)}  95% range {e(lo)} to {e(hi)}  p={pv:.3f}")

    if min(min(k, n - k) for n, k in g) < 25:
        print("verdict: HOLD, TOO SMALL: under 25 buyers or non-buyers in one cell")
    elif lo > 0:
        print("verdict:", ("SHIP: " if a.old is not None else "") + f"{word} went up")
    elif hi < 0:
        print("verdict:", ("ROLL BACK: " if a.old is not None else "") + f"{word} went down")
    else:
        print("verdict: HOLD, NO CLEAR EFFECT")

    if a.old is None:
        print("conversion only; for a price change add --old and --new (with --provider or --raw-net)")
    print("invalid if acquisition channel, CWS ranking, or features changed in one group only.")


def cmd_size(a):
    if not (50 < a.power < 100):
        die("--power must be between 50 and 100 (exclusive)")
    p1 = a.base / 100.0
    p2 = p1 * (1.0 + a.lift / 100.0)
    if not (0 < p1 < 1 and 0 < p2 < 1 and a.lift != 0):
        die("base and base*(1+lift%) must be between 0 and 100%, and lift != 0")
    z = N.inv_cdf(0.975) + N.inv_cdf(a.power / 100.0)
    if (a.net_a is None) != (a.net_b is None):
        die("give both --net-a and --net-b")
    if a.net_a is not None:
        if a.fixed or a.control:
            die("--net-a/--net-b cannot be combined with --fixed or --control")
        if a.net_a < 0 or a.net_b < 0:
            die("--net-a and --net-b must be >= 0")
        r1, r2 = p1 * a.net_a, p2 * a.net_b
        if abs(r1 - r2) < 1e-9:
            die("both groups would earn the same per user; nothing to detect")
        n = math.ceil(
            z * z * (a.net_a**2 * p1 * (1 - p1) + a.net_b**2 * p2 * (1 - p2)) / (r1 - r2) ** 2
        )
        print(
            f"{n:,} users per group ({2 * n:,} total) to detect net revenue/user "
            f"${r1:.4f} -> ${r2:.4f} ({100 * (r2 / r1 - 1):+.1f}%) at {a.power:g}% power"
        )
        if a.daily:
            if a.daily <= 0:
                die("--daily must be > 0")
            print(f"about {math.ceil(2 * n / a.daily)} days at {a.daily:g} users/day; run whole weeks")
        return

    n = per_group(p1, p2, a.power)
    if a.fixed and a.control:
        die("use --fixed or --control, not both")
    if a.fixed:
        if a.fixed <= 0:
            die("--fixed must be > 0")
        room = ((p1 - p2) / z) ** 2 - p1 * (1 - p1) / a.fixed
        if room <= 0:
            print(
                f"IMPOSSIBLE: with the old group fixed at {a.fixed:g} users, no amount of new data "
                f"can detect {pct(p1)} -> {pct(p2)} at {a.power:g}% power"
            )
            print("collect more baseline data or accept detecting only a larger change")
            return
        n_new = math.ceil(p2 * (1 - p2) / room)
        print(f"{n_new:,} users needed in the new group (old group fixed at {a.fixed:g})")
        if a.daily:
            print(f"about {math.ceil(n_new / a.daily)} days at {a.daily:g} users/day")
        return
    if a.control:
        print(
            f"{2 * n:,} users in each of the 4 cells (changed & control, before & after) "
            f"to detect {pct(p1)} -> {pct(p2)} at {a.power:g}% power"
        )
        if a.daily:
            print(
                f"about {math.ceil(2 * n / a.daily)} days before and again after, "
                f"at {a.daily:g} users/day per group"
            )
        print("rough: assumes both groups have similar baseline conversion")
        return
    print(f"{n:,} users per group ({2 * n:,} total) to detect {pct(p1)} -> {pct(p2)} at {a.power:g}% power")
    if a.daily:
        if a.daily <= 0:
            die("--daily must be > 0")
        print(f"about {math.ceil(2 * n / a.daily)} days at {a.daily:g} users/day; run whole weeks")


def cmd_bench(a):
    cat = resolve_category(a.category)
    band = BENCH[a.metric][cat]
    is_price = a.metric in PRICE_METRICS
    fmt = (lambda x: f"${x:.2f}") if is_price else (lambda x: f"{x:g}%")
    if a.fx is not None:
        if not is_price:
            die("--fx only applies to price metrics")
        if a.fx <= 0:
            die("--fx must be > 0")
    print(f"{a.metric} | {CATS[cat]} (Chrome extension directional range, Grade C)")
    print(f"low {fmt(band[0])} | typical {fmt(band[1])} | high {fmt(band[2])}")
    if a.value is not None:
        val = a.value / a.fx if (is_price and a.fx) else a.value
        rel = f" ({val / band[1]:.2f}x typical)" if band[1] else ""
        if is_price and not a.fx:
            print("note: value read as USD; for another currency add --fx <local units per 1 USD>")
        print(f"yours {fmt(val)}: {place_band(val, band)}{rel}")
    print(BENCH_SOURCE)


def cmd_funnel(a):
    cat = resolve_category(a.category)
    if a.views is None and a.installs is None:
        die("provide at least --views or --installs")
    if a.paid < 0:
        die("--paid must be >= 0")

    steps = []
    if a.cws_views is not None:
        if a.installs is None:
            die("--cws-views requires --installs")
        check(a.cws_views, a.installs)
        steps.append(("cws_install", a.installs, a.cws_views, "CWS visitors"))
    if a.installs is not None and a.views is not None:
        check(a.installs, a.views)
        steps.append(("install_view", a.views, a.installs, "installs"))
    if a.views is not None and a.trials is not None:
        check(a.views, a.trials)
        steps.append(("view_trial", a.trials, a.views, "viewers"))
    if a.trials is not None and a.trial_paid is not None:
        check(a.trials, a.trial_paid)
        if a.trial_paid > a.paid:
            die("--trial-paid cannot exceed --paid")
        steps.append(("trial_paid", a.trial_paid, a.trials, "trials"))
    if a.views is not None and a.checkouts is not None:
        check(a.views, a.checkouts)
        steps.append(("view_checkout", a.checkouts, a.views, "viewers"))
    if a.checkouts is not None:
        check(a.checkouts, a.paid)
        steps.append(("checkout_paid", a.paid, a.checkouts, "checkouts"))
    if a.views is not None:
        check(a.views, a.paid)
        steps.append(("view_paid", a.paid, a.views, "viewers"))
    if a.installs is not None:
        check(a.installs, a.paid)
        steps.append(("install_paid", a.paid, a.installs, "installs"))

    print(f"Chrome extension funnel | {CATS[cat]}")
    low = {}
    flags = []
    for name, k, n, unit_lbl in steps:
        r = k / n
        lo, hi = wilson(k, n)
        line = f"{name:<14} {pct(r)} ({k:g}/{n:g}, 95% CI {pct(lo)}-{pct(hi)})"
        if name in BENCH:
            band = BENCH[name][cat]
            verdict = place_band(100 * r, band)
            line += f"  [range {band[0]:g}-{band[2]:g}%, typ {band[1]:g}% -> {verdict}]"
            if band[1] > 0 and 100 * hi < band[1]:
                low[name] = (100 * r) / band[1]
            elif 100 * lo <= band[1] <= 100 * hi:
                line += "  (typical inside CI)"
        if name == "install_view" and r < 0.20:
            flags.append(f"low paywall reach ({pct(r)} of installs see the paywall — check placement/discovery)")
        if name == "checkout_paid" and r < 0.30:
            flags.append(f"low checkout completion ({pct(r)} — check Stripe tab handoff, auth friction, or price shock)")
        print(line)

    print("\nusers needed to detect a +20% relative lift (A/B per group | DiD per cell):")
    for name, k, n, unit_lbl in steps:
        p = k / n
        if 0 < p and 1.2 * p < 1:
            s = per_group(p, 1.2 * p)
            print(f"  {name:<14} {pct(p)} -> {pct(1.2 * p)}: {s:,} | {2 * s:,} {unit_lbl}")

    if flags:
        print("\nflags:")
        for fl in flags:
            print("  -", fl)
    if low:
        w = min(low, key=low.get)
        print(f"weakest benchmarked step: {w} ({low[w]:.2f}x typical)")
    else:
        print("weakest benchmarked step: none clearly below typical range (check CI width & reach)")
    print(BENCH_SOURCE)


def cmd_unit(a):
    if a.install_cr is not None and (a.view_cr is not None or a.reach is not None):
        die("use either --install-cr OR (--view-cr and --reach), not both")
    if a.install_cr is not None:
        if not (0 < a.install_cr <= 100):
            die("--install-cr must be between 0 and 100")
        install_cr = a.install_cr / 100.0
        cr_desc = f"install -> paid {a.install_cr:g}%"
    elif a.view_cr is not None and a.reach is not None:
        if not (0 < a.view_cr <= 100) or not (0 < a.reach <= 100):
            die("--view-cr and --reach must be between 0 and 100")
        install_cr = (a.view_cr / 100.0) * (a.reach / 100.0)
        cr_desc = f"view -> paid {a.view_cr:g}% x reach {a.reach:g}% = install -> paid {pct(install_cr)}"
    else:
        die("provide either --install-cr OR both --view-cr and --reach")

    if (a.net is None) == (a.gross is None):
        die("provide either --net OR --gross (not both)")
    if a.gross is not None:
        fee_pct, fee_fixed, vat_pct, refund_pct, label = resolve_fees(a)
        net, eff = net_amount(a.gross, fee_pct, fee_fixed, vat_pct, refund_pct)
        print(f"rail: {label} ({fee_note(vat_pct, refund_pct)}) | gross ${a.gross:.2f} -> net ${net:.4f} ({eff:.1f}% fee)")
    else:
        net = a.net
    if net <= 0:
        die("net value per buyer must be > 0")

    rev_per_install = install_cr * net
    print(f"{cr_desc} | net/buyer ${net:.4f}")
    print(f"net revenue per install: ${rev_per_install:.4f} (= break-even CPI / CAC)")
    if a.cpi is not None:
        if a.cpi <= 0:
            die("--cpi must be > 0")
        print(
            f"at CPI ${a.cpi:.2f}: ROAS {rev_per_install / a.cpi:.2f}x, "
            f"profit/install ${rev_per_install - a.cpi:+.4f}, "
            f"break-even install -> paid {100 * a.cpi / net:.2f}%"
        )
    print("use one currency; first-payment net only unless --net represents LTV")


def cmd_worth(a):
    if a.users <= 0:
        die("--users must be > 0")
    if (a.net is None) == (a.gross is None):
        die("provide either --net OR --gross (not both)")
    if a.gross is not None:
        fee_pct, fee_fixed, vat_pct, refund_pct, label = resolve_fees(a)
        net, eff = net_amount(a.gross, fee_pct, fee_fixed, vat_pct, refund_pct)
        print(f"rail: {label} ({fee_note(vat_pct, refund_pct)}) | gross ${a.gross:.2f} -> net ${net:.4f} ({eff:.1f}% fee)")
    else:
        net = a.net
    if net <= 0:
        die("net value per buyer must be > 0")
    d = a.users * (a.to - a.frm) / 100.0 * net
    print(
        f"{a.users:g} users/month, {a.frm:g}% -> {a.to:g}% at ${net:.4f} net/buyer: "
        f"${d:+,.2f} net/month, ${12 * d:+,.2f}/year"
    )
    print("first payment only, same traffic (size of the prize, not a forecast).")


def cmd_log(a):
    seg = a.segment or a.market
    if a.action == "add":
        if not (a.app and a.change and a.decision):
            die("log add needs --app, --change and --decision")
        row = {
            "date": datetime.date.today().isoformat(),
            "app": a.app,
            "segment": seg,
            "change": a.change,
            "decision": a.decision,
            "result": a.result,
            "next": a.next,
        }
        os.makedirs(os.path.dirname(os.path.abspath(LOG)), exist_ok=True)
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
        print("saved to", LOG)
        return
    rows = (
        [json.loads(l) for l in open(LOG, encoding="utf-8") if l.strip()]
        if os.path.exists(LOG)
        else []
    )
    rows = [
        r
        for r in rows
        if (not a.app or a.app.lower() in str(r.get("app", "")).lower())
        and (
            not seg
            or seg.lower() == str(r.get("segment") or r.get("market") or "").lower()
        )
    ]
    if not rows:
        print("no decisions logged yet")
        return
    for r in rows:
        s = r.get("segment") or r.get("market")
        vals = [r.get("date"), r.get("app"), s, r.get("decision"), r.get("change"), r.get("result"), r.get("next")]
        print(" | ".join(str(x or "-") for x in vals))


def owner_rules():
    here = os.path.dirname(os.path.abspath(__file__))
    rules = []
    for f in (
        os.path.expanduser("~/.chrome-paywall-expert/rules.md"),
        os.path.join(here, "..", "references", "local-context.md"),
    ):
        if os.path.exists(f):
            with open(f, encoding="utf-8") as h:
                rules += [l.strip() for l in h if l.startswith("- ")]
    if rules:
        print(
            "\nOWNER'S STANDING DECISIONS (override general advice):\n"
            + "\n".join(rules)
        )


def main():
    P = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    S = P.add_subparsers(dest="cmd", required=True)

    p = S.add_parser("fees", help="compare net revenue across payment rails")
    p.set_defaults(f=cmd_fees)
    p.add_argument("--price", required=True, help="comma-separated gross USD prices")
    p.add_argument("--vat-pct", type=float, default=0.0)
    p.add_argument("--refund-pct", type=float, default=0.0)

    p = S.add_parser("price", help="break-even & what-if table for price rises or drops")
    p.set_defaults(f=cmd_price)
    p.add_argument("--old", type=float, required=True)
    p.add_argument("--new", type=float, required=True)
    p.add_argument("--cr", type=float, help="current conversion rate, percent")
    p.add_argument("--users", type=float, default=10000, help="users per month")
    add_fee_args(p)

    p = S.add_parser("compare", help="A/B verdict (single-price or multi-plan compound SE)")
    p.set_defaults(f=cmd_compare)
    p.add_argument("--a", help="users,buyers,net_value_per_buyer")
    p.add_argument("--b", help="users,buyers,net_value_per_buyer")
    p.add_argument("--plans-a", help="users:k1@v1,k2@v2,...")
    p.add_argument("--plans-b", help="users:k1@v1,k2@v2,...")
    p.add_argument("--before-after", action="store_true")

    p = S.add_parser("did", help="before/after difference-in-differences with control")
    p.set_defaults(f=cmd_did)
    for x in ("--before", "--after", "--ctrl-before", "--ctrl-after"):
        p.add_argument(x, required=True, help="users,buyers")
    p.add_argument("--old", type=float, help="old price (gross unless --raw-net)")
    p.add_argument("--new", type=float, help="new price (gross unless --raw-net)")
    p.add_argument("--raw-net", action="store_true", help="treat --old/--new as net values already")
    add_fee_args(p)

    p = S.add_parser("size", help="sample size calculator")
    p.set_defaults(f=cmd_size)
    p.add_argument("--base", type=float, required=True, help="baseline conversion, percent")
    p.add_argument("--lift", type=float, required=True, help="relative lift, percent (e.g. 25 or -10)")
    p.add_argument("--daily", type=float)
    p.add_argument("--fixed", type=float, help="old group size that cannot grow")
    p.add_argument("--net-a", type=float, help="net value per buyer in A")
    p.add_argument("--net-b", type=float, help="net value per buyer in B")
    p.add_argument("--control", action="store_true", help="whole-group change read with did")
    p.add_argument("--power", type=float, default=80.0)

    p = S.add_parser("bench", help="directional Chrome extension reference ranges")
    p.set_defaults(f=cmd_bench)
    p.add_argument("--metric", required=True, choices=list(BENCH))
    p.add_argument("--category", default="all")
    p.add_argument("--value", type=float)
    p.add_argument("--fx", type=float, help="local currency units per 1 USD (price metrics only)")

    p = S.add_parser("funnel", help="Chrome extension funnel diagnosis")
    p.set_defaults(f=cmd_funnel)
    p.add_argument("--category", default="all")
    p.add_argument("--cws-views", type=float)
    p.add_argument("--installs", type=float)
    p.add_argument("--views", type=float, help="users who saw a paywall")
    p.add_argument("--checkouts", type=float, help="users who opened Stripe Checkout")
    p.add_argument("--trials", type=float)
    p.add_argument("--trial-paid", type=float)
    p.add_argument("--paid", type=float, required=True, help="total buyers")

    p = S.add_parser("unit", help="unit economics & break-even CPI/CAC")
    p.set_defaults(f=cmd_unit)
    p.add_argument("--install-cr", type=float, help="install -> paid conversion, percent")
    p.add_argument("--view-cr", type=float, help="paywall view -> paid conversion, percent")
    p.add_argument("--reach", type=float, help="percent of installs that see the paywall")
    p.add_argument("--net", type=float, help="net revenue per buyer")
    p.add_argument("--gross", type=float, help="gross price per buyer (net computed via fee flags)")
    p.add_argument("--cpi", type=float, help="cost per install")
    add_fee_args(p)

    p = S.add_parser("worth", help="monthly net value of a conversion shift")
    p.set_defaults(f=cmd_worth)
    p.add_argument("--users", type=float, required=True, help="users per month")
    p.add_argument("--from", dest="frm", type=float, required=True)
    p.add_argument("--to", type=float, required=True)
    p.add_argument("--net", type=float, help="net value per buyer")
    p.add_argument("--gross", type=float, help="gross price per buyer (net computed via fee flags)")
    add_fee_args(p)

    p = S.add_parser("log", help="decision log")
    p.set_defaults(f=cmd_log)
    p.add_argument("action", choices=["add", "list"])
    p.add_argument("--decision", choices=["SHIP", "HOLD", "ROLL BACK", "FIX FIRST"])
    p.add_argument("--segment")
    p.add_argument("--market", help="alias for --segment")
    for x in ("app", "change", "result", "next"):
        p.add_argument("--" + x)

    a = P.parse_args()
    a.f(a)
    owner_rules()


if __name__ == "__main__":
    main()
