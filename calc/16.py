#!/usr/bin/env python3
"""FAC-16 reproducible arithmetic: how many machines drift off the firmware baseline and why
(Little's law on the inflow of off-baseline parts), how much load fleet-wide Redfish polling and
batched out-of-band actions put on collectors and BMCs, how long a staged firmware rollout takes
under a drain cap and a maintenance window, how likely a random canary is to touch a rare
hardware/firmware combination, the calendar arithmetic of the CVE-2024-54085 patch cycle and the
2018 microcode rollback, and the illustrative BMC patch campaign of section 5.3.

Every number printed here is used in book/16-firmware-bmc-fleet.md or its figures.
Standard library only. Values marked "illustrative" are assumed parameters, not measurements.

  python3 calc/16.py
"""

from datetime import date, datetime, timedelta
from math import ceil

FLEET = 20_000  # illustrative fleet size used in sections 1-3


# ---------------------------------------------------------------- 1. drift (Little's law)
def drift_little(rate_per_day, wait_days):
    """Mean number of machines off the baseline: L = lambda * W (Little's law).

    rate_per_day: off-baseline parts or machines entering the fleet per day;
    wait_days: mean time until they are brought to the baseline.
    """
    return rate_per_day * wait_days


def drift_policies():
    """Illustrative: 150 new servers/week arrive with factory firmware older than the baseline,
    40 RMA replacement parts/week (boards, drives) arrive likewise; a fleet-wide upgrade campaign
    runs every 90 days. Three policies:
      A campaign only (everything waits for the next campaign);
      B new servers fixed at intake within 2 days, RMA parts wait for the campaign;
      C both fixed within 2 days of arrival or swap.
    Peak = count just before the campaign; mean via Little's law with W = 45 days for parts
    that wait for a campaign (uniform arrival over a 90-day cycle)."""
    new, rma, cycle, gate = 150 / 7, 40 / 7, 90, 2
    a_peak = (new + rma) * cycle
    a_mean = drift_little(new + rma, cycle / 2)
    b_peak = rma * cycle + new * gate
    b_mean = drift_little(rma, cycle / 2) + drift_little(new, gate)
    c_mean = drift_little(new + rma, gate)
    series = []
    for d in range(0, 91, 15):
        series.append(
            (d, (new + rma) * d, rma * d + new * min(d, gate), c_mean if d else 0)
        )
    return dict(
        new=new,
        rma=rma,
        a_peak=a_peak,
        a_mean=a_mean,
        b_peak=b_peak,
        b_mean=b_mean,
        c_mean=c_mean,
        series=series,
    )


def combos():
    """Illustrative count of possible hardware/firmware combinations:
    5 server SKUs x 3 BIOS x 3 BMC x 2 NIC firmware x 4 SSD firmware versions."""
    return 5 * 3 * 3 * 2 * 4


# ---------------------------------------------------------------- 2. polling and batch actions
def polling(n_bmc, gets_per_sweep, interval_s):
    """Collector request rate and per-BMC request rate for periodic Redfish polling."""
    total = n_bmc * gets_per_sweep / interval_s
    return total, total / n_bmc


def batch_action(n_hosts, per_op_s, concurrency):
    """Batched out-of-band action (power off, read thresholds): by Little's law throughput is
    concurrency / per-op duration, so the batch takes n * d / C seconds."""
    return n_hosts * per_op_s / concurrency


# ---------------------------------------------------------------- 3. staged rollout
def rollout(fleet, waves, soaks_days, drain_cap, cycle_min, window_h):
    """Calendar days of a staged firmware rollout (illustrative).

    waves: hosts per wave; soaks_days: observation days after each wave except the last;
    drain_cap: fraction of the fleet allowed out of service at once (capacity headroom);
    cycle_min: drain + flash + reboot + verify per host; window_h: daily maintenance window.
    Each wave's execution takes ceil(batches / batches_per_day) days, at least one.
    """
    per_batch = int(fleet * drain_cap)
    batches_per_day = int(window_h * 60 // cycle_min)
    per_day = per_batch * batches_per_day
    exec_days = [max(1, ceil(ceil(w / per_batch) / batches_per_day)) for w in waves]
    return dict(
        per_batch=per_batch,
        batches_per_day=batches_per_day,
        per_day=per_day,
        exec_days=exec_days,
        total=sum(exec_days) + sum(soaks_days),
    )


def p_canary_hits(frac, n):
    """Probability that a uniformly random canary of n hosts includes at least one host from a
    sub-population that is a fraction frac of the fleet: 1 - (1 - frac)^n."""
    return 1 - (1 - frac) ** n


def days_left(threshold_h, poh_h):
    """Days until a power-on-hour firmware defect fires (FAC-14 section 3.3 formula)."""
    return (threshold_h - poh_h) / 24


# ---------------------------------------------------------------- 4. public timelines
def span(a, b):
    """Days between two ISO dates."""
    return (date.fromisoformat(b) - date.fromisoformat(a)).days


# ---------------------------------------------------------------- 5. illustrative campaign
def campaign():
    """Section 5.3, illustrative: 8,000 BMCs; the asset database lists 6,000 on the affected BMC
    stack (two OEM brands); a scan of the management network finds 1,200 more under a third
    brand. Of the 7,200: 2% unreachable on the first pass, 0.25% fail to flash and need on-site
    recovery, 5% report the new version as Staged but not Active (BMC not yet rebooted)."""
    listed, found = 6_000, 1_200
    affected = listed + found
    unreachable = affected * 0.02
    bricked = affected * 0.0025
    staged = affected * 0.05
    done_first = affected - unreachable - bricked - staged
    return dict(
        affected=affected,
        found_share=found / affected,
        unreachable=unreachable,
        bricked=bricked,
        staged=staged,
        done_first=done_first,
        done_share=done_first / affected,
        task_share=(done_first + staged) / affected,
    )


def main():
    print("== 1. Firmware drift, Little's law (illustrative)")
    d = drift_policies()
    print(
        f"  inflow: new {d['new']:.2f}/day, RMA parts {d['rma']:.2f}/day, total {d['new'] + d['rma']:.2f}/day"
    )
    print(
        f"  A campaign every 90 d: peak {d['a_peak']:,.1f} ({d['a_peak'] / FLEET:.1%}), mean {d['a_mean']:,.1f} ({d['a_mean'] / FLEET:.1%})"
    )
    print(
        f"  B intake gate 2 d for new servers: peak {d['b_peak']:,.1f} ({d['b_peak'] / FLEET:.1%}), mean {d['b_mean']:,.1f} ({d['b_mean'] / FLEET:.1%})"
    )
    print(
        f"  C gate new servers and RMA parts within 2 d: {d['c_mean']:,.1f} ({d['c_mean'] / FLEET:.2%})"
    )
    print("  day  A        B       C")
    for day, a, b, c in d["series"]:
        print(f"  {day:3d}  {a:7.1f}  {b:6.1f}  {c:5.1f}")
    print(f"  possible combinations 5x3x3x2x4 = {combos()}")

    print("== 2. Redfish polling and batched out-of-band actions (illustrative)")
    for iv in (60, 10):
        tot, per = polling(FLEET, 8, iv)
        print(
            f"  20,000 BMCs x 8 GET every {iv} s: collector {tot:,.1f} req/s, per BMC {per:.2f} req/s"
        )
    inv = FLEET * 16
    print(
        f"  daily firmware inventory 16 GET/server: {inv:,} GET/day = {inv / 86400:.1f} req/s"
    )
    for c in (50, 200, 1000):
        t = batch_action(FLEET, 3, c)
        print(
            f"  batch action on 20,000 hosts, 3 s each, concurrency {c}: {t:,.0f} s = {t / 60:.1f} min"
        )

    print("== 3. Staged rollout (illustrative)")
    waves = [20, 200, 2_000, FLEET - 2_220]
    r = rollout(FLEET, waves, [2, 3, 3], 0.05, 75, 8)
    print(
        f"  waves {waves}; drain cap 5% = {r['per_batch']} hosts/batch; 75 min cycle, 8 h window -> {r['batches_per_day']} batches/day = {r['per_day']:,} hosts/day"
    )
    print(f"  exec days {r['exec_days']}, soak 2+3+3 -> total {r['total']} days")
    r3 = rollout(FLEET, waves, [2, 3, 3], 0.03, 75, 8)
    print(
        f"  drain cap 3% = {r3['per_batch']} hosts/batch -> {r3['per_day']:,} hosts/day, exec days {r3['exec_days']}, total {r3['total']} days"
    )
    r1 = rollout(FLEET, waves, [1, 1, 1], 0.05, 75, 8)
    print(f"  urgent: soak 1+1+1 -> total {r1['total']} days")
    for n in (20, 200, 2000):
        print(
            f"  random canary n={n:5d}: P(touch a 0.5% sub-fleet) = {p_canary_hits(0.005, n):.3%}"
        )
    print(f"  stratified canary: 120 active combinations x 2 hosts = {120 * 2} hosts")
    for poh in (38_500, 39_700):
        print(f"  POH {poh:,} h -> {days_left(40_000, poh):.1f} days to 40,000 h")

    print("== 4. Public timelines")
    print(
        f"  CVE-2023-34329 published 2023-07-18 -> CVE-2024-54085 published 2025-03-11: {span('2023-07-18', '2025-03-11')} days"
    )
    print(
        f"  AMI-SA-2025003 2025-03-11 -> KEV added 2025-06-25: {span('2025-03-11', '2025-06-25')} days"
    )
    print(
        f"  Eclypsium disclosure 2025-03-18 -> KEV added: {span('2025-03-18', '2025-06-25')} days"
    )
    print(
        f"  KEV added 2025-06-25 -> due 2025-07-16: {span('2025-06-25', '2025-07-16')} days"
    )
    print(
        f"  RHSA-2018:0093 revert 2018-01-16 -> Intel stop-deploying guidance 2018-01-22: {span('2018-01-16', '2018-01-22')} days"
    )
    start = datetime(2016, 1, 28, 0, 23)
    end = start + timedelta(hours=2, minutes=6)
    print(
        f"  GitHub 2016-01-28 00:23 UTC + 2 h 6 min = {end:%H:%M} UTC (inferred end; the postmortem "
        "counts 2 h 6 min from the initial outage, ~00:24)"
    )

    print("== 5. BMC patch campaign (illustrative, section 5.3)")
    c = campaign()
    print(
        f"  affected {c['affected']:,} (found by network scan {c['found_share']:.1%})"
    )
    print(
        f"  unreachable {c['unreachable']:.0f}, failed flash {c['bricked']:.0f}, staged-not-active {c['staged']:.0f}"
    )
    print(f"  done after first pass {c['done_first']:,.0f} ({c['done_share']:.2%})")
    print(f"  done by task status (Active + Staged): {c['task_share']:.2%}")


if __name__ == "__main__":
    main()
