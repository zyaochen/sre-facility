#!/usr/bin/env python3
"""FAC-11 reproducible arithmetic: physical fault domains.

Every number printed here is used in book/11-physical-fault-domains.md or its figures.
Standard library only. Parameters marked "illustrative" are assumptions for the worked
examples, not measurements of any provider.

  python3 calc/11.py
"""

import math
from datetime import datetime

C_KM_S = 299_792.458  # speed of light in vacuum, km/s (exact SI value)
N_FIBER = (
    1.468  # Corning SMF-28e effective group index: 1.4677 @1310 nm, 1.4682 @1550 nm
)
MIN_PER_YEAR = 525_600
HOURS_PER_YEAR = 8_760


def fiber_delay(n=N_FIBER):
    """Group velocity in single-mode fiber and the per-km delays.

    v = c / n_group; one-way delay = 1 / v; round trip = 2 / v.
    Source of n: Corning SMF-28e product information sheet PI1344 (2005).
    Returns (v_km_s, one_way_us_per_km, rtt_us_per_km).
    """
    v = C_KM_S / n
    one_way_us = 1e6 / v
    return v, one_way_us, 2 * one_way_us


def rtt_ms(d_km, route_factor, overhead_ms=0.2):
    """Inter-site round-trip time for straight-line distance d_km.

    RTT = 2 * route_factor * d * (n / c) + overhead.
    route_factor converts straight-line km into fiber km (illustrative 1.0 / 1.5 / 2.0);
    overhead_ms covers transponders, switches and host stacks (illustrative 0.2 ms).
    """
    _, _, rtt_us = fiber_delay()
    return route_factor * d_km * rtt_us / 1000 + overhead_ms


def max_distance_km(budget_ms, route_factor, overhead_ms=0.2):
    """Largest straight-line separation whose RTT stays within budget_ms (inverse of rtt_ms)."""
    _, _, rtt_us = fiber_delay()
    return (budget_ms - overhead_ms) * 1000 / rtt_us / route_factor


def both_hit_fraction(d_km, radius_km):
    """Share of disk-shaped events that hit site A and also hit site B.

    Model (illustrative): an event is a disk of radius R whose center falls uniformly
    over a large area. Site A is hit when the center lies within R of A; both sites are hit
    when the center lies in the lens where the two R-disks around A and B overlap.
      q(d, R) = lens(d, R) / (pi R^2) = (2/pi) * (acos(x) - x * sqrt(1 - x^2)),  x = d / 2R
    q = 0 when d >= 2R. q is an upper bound on the common-cause share that this hazard
    class contributes to two sites d km apart.
    """
    x = d_km / (2 * radius_km)
    if x >= 1:
        return 0.0
    return (2 / math.pi) * (math.acos(x) - x * math.sqrt(1 - x * x))


def joint_two(u, beta):
    """Probability that two zones are down at the same time, beta-factor style split.

    Each zone has unavailability u (illustrative). A share beta of it comes from a shock
    that takes both zones down (shared substation, campus, conduit); the rest, (1-beta)u,
    is independent per zone. Treating the shocks as independent:
      U_both = beta*u + (1 - beta*u) * ((1 - beta) * u)^2
    beta = 0 gives the textbook u^2.
    """
    common = beta * u
    indep = (1 - beta) * u
    return common + (1 - common) * indep**2


def beta_for_target(u, target):
    """Common-cause share beta at which joint_two(u, beta) reaches target (bisection)."""
    lo, hi = 0.0, 1.0
    for _ in range(200):
        mid = (lo + hi) / 2
        if joint_two(u, mid) < target:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def quorum_2of3(u, beta_region=0.0):
    """Probability that a 3-replica majority quorum (one replica per building) loses quorum.

    Quorum is lost when 2 or more of the 3 buildings are down. A regional shock with
    probability beta_region*u takes all three down; otherwise each building is down
    independently with probability w = (1 - beta_region) * u:
      P = beta_region*u + (1 - beta_region*u) * (3 w^2 - 2 w^3)
    """
    common = beta_region * u
    w = (1 - beta_region) * u
    return common + (1 - common) * (3 * w**2 - 2 * w**3)


def quorum_two_in_one_building(u):
    """Quorum loss when 2 of 3 replicas sit in building X and 1 in building Y.

    Losing X alone removes 2 replicas, so quorum is lost with probability u_X = u.
    If X is up, its two replicas still form a majority, whatever happens to Y.
    """
    return u


def route_unavailability(cuts_per_year, mttr_h):
    """Unavailability of one fiber route: cuts per year * hours to repair / hours per year."""
    return cuts_per_year * mttr_h / HOURS_PER_YEAR


def two_routes(cuts_per_year, mttr_h, shared_cuts_per_year, shared_mttr_h):
    """Two diverse routes, optionally sharing one segment (a bridge, a manhole, a chamber).

    Independent parts fail together with U1^2; the shared segment adds its own
    unavailability Us, which cuts both routes at once:
      U = 1 - (1 - U1^2) * (1 - Us)
    """
    u1 = route_unavailability(cuts_per_year, mttr_h)
    us = route_unavailability(shared_cuts_per_year, shared_mttr_h)
    return u1, u1**2, us, 1 - (1 - u1**2) * (1 - us)


def exposure(cuts_per_year, days):
    """Chance that the surviving route is cut while the other one waits for repair.

    Poisson cuts at rate lambda per year: P = 1 - exp(-lambda * days / 365).
    """
    return 1 - math.exp(-cuts_per_year * days / 365)


def minutes_between(t0, t1):
    """Minutes between two 'YYYY-MM-DD HH:MM' timestamps given in the same time zone."""
    fmt = "%Y-%m-%d %H:%M"
    return (
        datetime.strptime(t1, fmt) - datetime.strptime(t0, fmt)
    ).total_seconds() / 60


def hm(minutes):
    m = int(round(minutes))
    return f"{m} min = {m // 60} h {m % 60} min"


def main():
    print("== 1. Fiber delay and RTT vs distance ==")
    v, ow, rt = fiber_delay()
    print(f"  n={N_FIBER}: v={v:,.1f} km/s, one-way {ow:.3f} us/km, RTT {rt:.3f} us/km")
    print(
        f"  100 km fiber: one-way {100 * ow / 1000:.3f} ms, RTT {100 * rt / 1000:.3f} ms"
    )
    dists = [0, 10, 25, 50, 75, 100, 150]
    for k in (1.0, 1.5, 2.0):
        vals = ", ".join(f"{d}:{rtt_ms(d, k):.2f}" for d in dists)
        print(f"  route factor {k:.1f}, overhead 0.2 ms -> RTT ms by km {vals}")
    for k in (1.0, 1.5, 2.0):
        print(
            f"  2 ms budget, route factor {k:.1f}: d_max = {max_distance_km(2.0, k):.1f} km straight"
        )
    print(
        f"  1 ms budget, route factor 1.5: d_max = {max_distance_km(1.0, 1.5):.1f} km straight"
    )

    print("\n== 2. Disk-shaped hazard: share of events hitting A that also hit B ==")
    for r in (5, 25, 50):
        vals = ", ".join(
            f"{d}km:{both_hit_fraction(d, r):.1%}" for d in [1, 2, 5, 10, 20, 50, 100]
        )
        print(f"  R={r} km -> {vals}")

    print(
        "\n== 3. Two zones, common-cause share beta (u = 1e-3 per zone, illustrative) =="
    )
    u = 1e-3
    print(
        f"  single zone: u={u:g} -> {u * MIN_PER_YEAR:.1f} min/yr ({u * HOURS_PER_YEAR:.2f} h/yr)"
    )
    base = joint_two(u, 0)
    for beta in (0, 0.005, 0.01, 0.02, 0.05, 0.10):
        j = joint_two(u, beta)
        print(
            f"  beta={beta:.1%}: U_both={j:.3e} -> {j * MIN_PER_YEAR:.2f} min/yr, x{j / base:.1f} vs independent, "
            f"common-cause share of U_both {beta * u / j:.1%}"
        )
    target = 1e-5
    print(
        f"  five nines (U=1e-5, {target * MIN_PER_YEAR:.2f} min/yr) is crossed at beta = {beta_for_target(u, target):.2%}"
    )

    print(
        "\n== 4. Three-building majority quorum (u = 1e-3 per building, illustrative) =="
    )
    q0 = quorum_2of3(u)
    q1 = quorum_2of3(u, 0.01)
    q2 = quorum_two_in_one_building(u)
    print(
        f"  one replica per building, independent: {q0:.3e} -> {q0 * MIN_PER_YEAR:.2f} min/yr"
    )
    print(
        f"  one replica per building, regional beta 1%: {q1:.3e} -> {q1 * MIN_PER_YEAR:.2f} min/yr"
    )
    print(
        f"  two replicas in one building: {q2:.3e} -> {q2 * MIN_PER_YEAR:.1f} min/yr, x{q2 / q0:.0f} vs correct placement"
    )

    print(
        "\n== 5. Fiber routes: shared segment and unrepaired backup (illustrative) =="
    )
    u1, u2, us, ush = two_routes(2, 12, 0.2, 12)
    print(
        f"  one route, 2 cuts/yr x 12 h: U={u1:.3e} -> {u1 * MIN_PER_YEAR:.0f} min/yr"
    )
    print(f"  two independent routes: {u2:.3e} -> {u2 * MIN_PER_YEAR:.2f} min/yr")
    print(f"  shared segment 0.2 cuts/yr x 12 h alone: {us * MIN_PER_YEAR:.1f} min/yr")
    print(
        f"  two routes with shared segment: {ush * MIN_PER_YEAR:.2f} min/yr, x{ush / u2:.1f} vs fully diverse"
    )
    for days in (1, 7, 30, 90):
        print(
            f"  backup unrepaired {days} d, primary 2 cuts/yr: P(primary cut in window) = {exposure(2, days):.2%}"
        )

    print("\n== 6. Incident timelines (minutes recomputed from official timestamps) ==")
    t0 = "2023-04-25 16:46"
    for t, what in [
        ("2023-04-25 17:31", "europe-west9 alert"),
        ("2023-04-25 18:37", "europe-west9 preemptive power-down decision"),
        ("2023-04-25 19:14", "europe-west9 smoke detected"),
        ("2023-04-25 22:45", "europe-west9 fire water supply ran out"),
        ("2023-04-25 23:04", "europe-west9 building emergency shutdown"),
        ("2023-04-25 23:29", "europe-west9 building fully powered down"),
        ("2023-04-26 03:38", "europe-west9 removed from GCE region list"),
        ("2023-04-26 12:47", "europe-west9 regional Spanner quorum restored"),
        ("2023-04-26 19:00", "europe-west9 GCE control plane restored in all zones"),
        ("2023-04-26 20:00", "europe-west9 incident end"),
    ]:
        print(f"  {what}: +{hm(minutes_between(t0, t))}")
    print(
        f"  europe-west9 shutdown 23:04 -> Spanner quorum 12:47: {hm(minutes_between('2023-04-25 23:04', '2023-04-26 12:47'))}"
    )
    print(
        f"  europe-west9 smoke 19:14 -> re-ignition risk cleared 04-26 11:00: "
        f"{minutes_between('2023-04-25 19:14', '2023-04-26 11:00')} min (the report's 'nearly 16 hours')"
    )
    m0 = "2023-08-14 16:11"
    for t, what in [
        ("2023-08-15 01:06", "Montreal yul-zone1-1944 restored"),
        ("2023-08-15 11:22", "Montreal yul-zone2-1944 restored"),
        ("2023-08-16 14:55", "Montreal full redundancy restored"),
    ]:
        print(f"  {what}: +{hm(minutes_between(m0, t))}")
    c0 = "2020-04-15 15:31"
    for t, what in [
        ("2020-04-15 19:52", "Cloudflare dashboard/API restored"),
        ("2020-04-15 20:31", "Cloudflare fully redundant connectivity"),
    ]:
        print(f"  {what}: +{hm(minutes_between(c0, t))}")


if __name__ == "__main__":
    main()
