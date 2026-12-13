#!/usr/bin/env python3
"""FAC-01 reproducible arithmetic: power-chain redundancy, efficiency chain, availability.

Every number printed here is used in book/01-power-chain.md or its figures.
Standard library only. Values marked "illustrative" are assumed parameters, not measurements.

  python3 calc/01.py
"""

from datetime import datetime


def module_load_limit(n, r=1):
    """Highest per-module load (fraction of module rating) in a parallel N+r UPS group.

    N modules carry the critical load; r extra modules are redundant. All N+r share the
    load evenly, and after r modules drop out the remaining N must carry everything at
    100 %, so each module may run at most N / (N + r) in normal operation.
    Source of the configuration and of the 2x240 / 3x120 / 4x80 / 5x60 kW table:
    Schneider Electric White Paper 75, Table 2 (240 kW load).
    """
    return n / (n + r)


def path_load_limit(k):
    """Highest per-system load for k equal systems that must survive the loss of any one.

    2N is k = 2 (each path <= 1/2); a three-system distributed redundant design is
    k = 3 (each <= 2/3). After one system is lost, the k - 1 survivors carry the load.
    """
    return (k - 1) / k


def load_after_loss(per_system_load, k):
    """Per-system load after one of k equally loaded systems drops out: x * k / (k - 1)."""
    return per_system_load * k / (k - 1)


def two_n_plus_one_module_load(n):
    """Per-module load in 2(N+1): two buses of N+1 modules, each module rated load / N.

    Normal: each bus carries half the load over N+1 modules -> N / (2 (N + 1)).
    One bus lost: the other bus carries all of it over N+1 modules -> N / (N + 1).
    One bus lost and one more module failed: N modules -> 1.0.
    White Paper 75 Figure 7 example: 300 kW load, four 300 kW modules (N = 1).
    """
    return n / (2 * (n + 1)), n / (n + 1), 1.0


def rack_side_loads(total_kw, share_a, side_rating_kw):
    """Load on rack PDU sides A and B and after side A is lost (illustrative numbers).

    total_kw is the rack load, share_a the fraction drawn from side A, side_rating_kw the
    rating of one side. Returns (A fraction, B fraction, B fraction after losing A).
    Continuous-load derating (e.g. the NEC 80 % rule) is left to FAC-03.
    """
    a = total_kw * share_a
    b = total_kw - a
    return a / side_rating_kw, b / side_rating_kw, total_kw / side_rating_kw


def chain_efficiency(*stages):
    """Overall efficiency of conversion stages in series: the product of the stage values.

    Stage values from LBNL 2008 (Tables ES2/ES3) and Barroso et al. 2019 (Figure 4.5).
    """
    out = 1.0
    for s in stages:
        out *= s
    return out


def input_for_output(output_kw, efficiency):
    """Input power needed to deliver output_kw through a chain of the given efficiency."""
    return output_kw / efficiency


def series(*avail):
    """Availability of elements in series: product of the availabilities."""
    out = 1.0
    for a in avail:
        out *= a
    return out


def parallel(*avail):
    """Availability of independent redundant elements in parallel: 1 - prod(1 - A_i)."""
    out = 1.0
    for a in avail:
        out *= 1 - a
    return 1 - out


def downtime_minutes(avail, minutes_per_year=525600):
    """Expected unavailable minutes per year: (1 - A) * 525,600 (365 days)."""
    return (1 - avail) * minutes_per_year


def minutes_between(t0, t1):
    """Minutes between two 'YYYY-MM-DD HH:MM' timestamps in the same zone."""
    fmt = "%Y-%m-%d %H:%M"
    return (
        datetime.strptime(t1, fmt) - datetime.strptime(t0, fmt)
    ).total_seconds() / 60


def main():
    print("== 1. Parallel N+1: per-module load limit (WP75 Table 2, 240 kW load)")
    for n, size in [(1, 240), (2, 120), (3, 80), (4, 60)]:
        print(
            f"  {n + 1} x {size} kW: N={n}, limit = {module_load_limit(n):.1%}, "
            f"actual = {240 / ((n + 1) * size):.1%}"
        )
    print(
        f"  OCP HPR V2 shelf: 6 x 12 kW = {6 * 12} kW installed, N+1 output = {5 * 12} kW"
    )

    print("== 2. k systems surviving one loss: per-system limit")
    for k, name in [(2, "2N"), (3, "3-way DR"), (4, "4-way DR")]:
        print(f"  {name}: {path_load_limit(k):.1%}")
    print("  load after one loss (illustrative pre-loads):")
    for x, k, name in [
        (0.5, 2, "2N"),
        (0.6, 2, "2N"),
        (2 / 3, 3, "3-way DR"),
        (0.7, 3, "3-way DR"),
    ]:
        print(f"    {name} at {x:.1%} each -> {load_after_loss(x, k):.1%}")

    print("== 3. 2(N+1), N = 1 (WP75 Figure 7: 300 kW load, 4 x 300 kW)")
    normal, one_bus, bus_and_module = two_n_plus_one_module_load(1)
    print(
        f"  normal {normal:.0%}, one bus lost {one_bus:.0%}, bus + module lost {bus_and_module:.0%}"
    )
    print(f"  each module normally carries {300 * normal:.0f} kW")

    print("== 4. Rack PDU A/B (illustrative: 230 V x 32 A per side, 8.0 kW rack)")
    side = 230 * 32 / 1000
    print(f"  side rating = {side:.2f} kVA (= kW at power factor 1)")
    a, b, after = rack_side_loads(8.0, 0.5, side)
    print(f"  even split: A {a:.1%}, B {b:.1%}, after A lost B = {after:.1%}")
    a, b, after = rack_side_loads(8.0, 0.7, side)
    print(
        f"  70/30 split: A {8.0 * 0.7:.1f} kW = {a:.1%}, B {8.0 * 0.3:.1f} kW = {b:.1%}, after A lost B = {after:.1%}"
    )
    print(f"  largest rack load one side can carry alone = {side:.2f} kW")

    print("== 5. Efficiency chains")
    chains = {
        "LBNL 2008 typical AC (UPS 85% x xfmr 98% x PSU 73%)": (0.85, 0.98, 0.73),
        "LBNL 2008 measured AC (90% x 98% x 90%)": (0.90, 0.98, 0.90),
        "LBNL 2008 measured DC, System B used in the text (92% x 100% x 92%)": (
            0.92,
            1.00,
            0.92,
        ),
        "LBNL 2008 measured DC, System A (94% x 100% x 92%)": (0.94, 1.00, 0.92),
        "Barroso 2019 AC, state of the art (97% x 97% x 94% x 96%)": (
            0.97,
            0.97,
            0.94,
            0.96,
        ),
        "Barroso 2019 DC, state of the art (99% x 98% x 96% x 96%)": (
            0.99,
            0.98,
            0.96,
            0.96,
        ),
        "Barroso AC with UPS at 99% (eco-mode, illustrative)": (0.99, 0.97, 0.94, 0.96),
    }
    results = {}
    for name, st in chains.items():
        e = chain_efficiency(*st)
        results[name] = e
        print(f"  {name}: {e:.1%}")
    for name in [
        "LBNL 2008 typical AC (UPS 85% x xfmr 98% x PSU 73%)",
        "Barroso 2019 AC, state of the art (97% x 97% x 94% x 96%)",
        "Barroso AC with UPS at 99% (eco-mode, illustrative)",
    ]:
        inp = input_for_output(1000, results[name])
        print(
            f"    1,000 kW delivered -> input {inp:.0f} kW, loss {inp - 1000:.0f} kW  [{name[:22]}]"
        )
    saved = input_for_output(
        1000, results["Barroso 2019 AC, state of the art (97% x 97% x 94% x 96%)"]
    ) - input_for_output(
        1000, results["Barroso AC with UPS at 99% (eco-mode, illustrative)"]
    )
    print(f"    eco-mode swap saves {saved:.0f} kW of input per 1,000 kW delivered")

    print("== 6. Dual PSU sharing (illustrative 400 W server, 2 x 800 W PSU)")
    print(f"  shared evenly: each PSU at {200 / 800:.0%} of rating")
    print(f"  hot spare: active PSU at {400 / 800:.0%}, the other asleep")

    print("== 7. Availability (illustrative element values)")
    elems = {"xfmr": 0.9999, "ups": 0.9995, "pdu": 0.9999, "rack_pdu": 0.9998}
    a_path = series(*elems.values())
    a_2n = parallel(a_path, a_path)
    shared = 0.99995
    a_2n_shared = series(a_2n, shared)
    for name, a in [
        ("single path", a_path),
        ("2N independent", a_2n),
        ("2N + shared switchgear", a_2n_shared),
    ]:
        print(f"  {name}: A = {a:.7f}, downtime = {downtime_minutes(a):.2f} min/yr")
    print(f"  shared element alone: downtime = {downtime_minutes(shared):.2f} min/yr")

    print("== 8. Transfer times")
    print(f"  ITIC dropout 20 ms - STS 4-8 ms -> margin {20 - 8}-{20 - 4} ms")

    print("== 9. Incident timelines (from the public summaries)")
    print(
        f"  AWS 2012 on UPS 19:57 -> 20:04 PDT: {minutes_between('2012-06-29 19:57', '2012-06-29 20:04'):.0f} min"
    )
    print(
        f"  AWS 2012 servers dark 20:04 -> 20:14: {minutes_between('2012-06-29 20:04', '2012-06-29 20:14'):.0f} min; full 20:24 -> {minutes_between('2012-06-29 20:04', '2012-06-29 20:24'):.0f} min"
    )
    print(
        f"  AWS 2011 10:41 -> 11:54 PDT: {minutes_between('2011-08-07 10:41', '2011-08-07 11:54'):.0f} min"
    )
    m = minutes_between("2023-11-02 11:44", "2023-11-04 04:25")
    print(
        f"  Cloudflare 11-02 11:44 -> 11-04 04:25 UTC: {m:.0f} min = {int(m // 60)} h {int(m % 60)} min"
    )
    print(
        f"  Cloudflare 08:50 feed lost -> ~11:40 ground fault (approx.): {minutes_between('2023-11-02 08:50', '2023-11-02 11:40'):.0f} min"
    )
    print(
        f"  Cloudflare 11:40 -> 12:48 generators back: {minutes_between('2023-11-02 11:40', '2023-11-02 12:48'):.0f} min"
    )
    print(
        "  Cloudflare batteries began failing after ~4 min (report: expected ~10 min)"
    )


if __name__ == "__main__":
    main()
