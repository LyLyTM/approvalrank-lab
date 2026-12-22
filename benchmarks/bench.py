"""Benchmarks for approvalrank-lab: 8 tables, exact small scale.

Run: python3 -m benchmarks.bench
"""

import itertools
import random
import statistics
import time

from approvalrank.core import (
    COMBOS,
    KEYS,
    RULES,
    ballot,
    committee_props,
    count_rankings,
    cyclic_profile,
    max_welfare_ranking,
    party_profile,
    random_profile,
    ranking_welfare,
    rule_violations,
    show_ballots,
)

COMBO_NAMES = ["JR+PO", "JR+wPO", "PJR+PO", "PJR+wPO", "EJR+PO", "EJR+wPO"]


def table1_census():
    print("== Table 1: census, existence of prefix rankings ==")
    for n, m in [(3, 4), (3, 5)]:
        ballots_space = list(range(1 << m))
        impossible = {name: 0 for name in COMBO_NAMES}
        min_count = {name: None for name in COMBO_NAMES}
        total = 0
        for ballots in itertools.product(ballots_space, repeat=n):
            total += 1
            props = committee_props(ballots, m)
            for name in COMBO_NAMES:
                c = count_rankings(props, m, COMBOS[name])
                if c == 0:
                    impossible[name] += 1
                if min_count[name] is None or c < min_count[name]:
                    min_count[name] = c
        print(f"n={n} m={m} profiles={total}")
        for name in COMBO_NAMES:
            print(
                f"  {name}: impossible {impossible[name]}/{total}, "
                f"min #valid rankings {min_count[name]}"
            )


def table2_random_existence():
    print("== Table 2: random profiles, existence rates ==")
    rng = random.Random(20261223)
    for n, m, p, trials in [
        (8, 7, 0.2, 120),
        (8, 7, 0.35, 120),
        (8, 7, 0.5, 120),
        (12, 8, 0.3, 80),
        (16, 9, 0.25, 40),
    ]:
        impossible = {name: 0 for name in COMBO_NAMES}
        counts = {name: [] for name in COMBO_NAMES}
        for _ in range(trials):
            ballots = random_profile(rng, n, m, p)
            # keep ballots nonempty, as in the usual model
            ballots = tuple(
                b or ballot([rng.randrange(m)]) for b in ballots
            )
            props = committee_props(ballots, m)
            for name in COMBO_NAMES:
                c = count_rankings(props, m, COMBOS[name])
                counts[name].append(c)
                if c == 0:
                    impossible[name] += 1
        print(f"n={n} m={m} p={p} trials={trials}")
        for name in COMBO_NAMES:
            print(
                f"  {name}: impossible {impossible[name]}/{trials}, "
                f"median #valid {statistics.median(counts[name]):.0f}, "
                f"min {min(counts[name])}"
            )


def _hill_climb(rng, n, m, p, keys, restarts, steps):
    best = None
    for _ in range(restarts):
        ballots = [
            ballot(c for c in range(m) if rng.random() < p)
            or ballot([rng.randrange(m)])
            for _ in range(n)
        ]
        cur = count_rankings(
            committee_props(ballots, m, need=keys), m, keys
        )
        for _ in range(steps):
            if cur == 0:
                break
            i = rng.randrange(n)
            c = rng.randrange(m)
            old = ballots[i]
            ballots[i] ^= 1 << c
            if ballots[i] == 0:
                ballots[i] = old
                continue
            s = count_rankings(
                committee_props(ballots, m, need=keys), m, keys
            )
            if s <= cur or rng.random() < 0.003:
                cur = s
            else:
                ballots[i] = old
        if best is None or cur < best[0]:
            best = (cur, tuple(ballots))
        if best[0] == 0:
            break
    return best


def table3_hill_climb():
    print("== Table 3: hill-climbing hunt for counterexamples ==")
    print("(objective: number of valid rankings; 0 = counterexample)")
    rng = random.Random(99)
    for name, keys in [("JR+PO", ("jr", "po")), ("EJR+wPO", ("ejr", "wpo"))]:
        for n, m, p, restarts, steps in [
            (8, 6, 0.35, 8, 1000),
            (12, 7, 0.3, 5, 1000),
        ]:
            count, ballots = _hill_climb(
                rng, n, m, p, keys, restarts, steps
            )
            print(
                f"{name} n={n} m={m}: min #valid rankings {count}, "
                f"profile {show_ballots(ballots, m)}"
            )


def table4_rules():
    print("== Table 4: rules, mean prefix violations per ranking ==")
    rng = random.Random(777)
    for n, m, p, trials in [(12, 9, 0.3, 80), (20, 10, 0.25, 30)]:
        totals = {
            rule: {key: 0 for key in KEYS} for rule in RULES
        }
        clean = {rule: 0 for rule in RULES}
        for _ in range(trials):
            ballots = random_profile(rng, n, m, p)
            ballots = tuple(
                b or ballot([rng.randrange(m)]) for b in ballots
            )
            props = committee_props(ballots, m)
            for rule_name, rule in RULES.items():
                violations = rule_violations(
                    ballots, m, rule(ballots, m), props=props
                )
                for key in KEYS:
                    totals[rule_name][key] += violations[key]
                if violations["jr"] == 0 and violations["wpo"] == 0:
                    clean[rule_name] += 1
        print(f"n={n} m={m} p={p} trials={trials}")
        for rule_name in RULES:
            means = " ".join(
                f"{key}={totals[rule_name][key] / trials:.2f}"
                for key in KEYS
            )
            print(
                f"  {rule_name}: {means}, "
                f"JR+wPO clean {clean[rule_name]}/{trials}"
            )


def table5_welfare_price():
    print("== Table 5: welfare price of prefix constraints ==")
    rng = random.Random(4242)
    n, m, p, trials = 10, 8, 0.3, 60
    ratios = {name: [] for name in COMBO_NAMES}
    for _ in range(trials):
        ballots = random_profile(rng, n, m, p)
        ballots = tuple(b or ballot([rng.randrange(m)]) for b in ballots)
        free, _ = max_welfare_ranking(ballots, m)
        props = committee_props(ballots, m)
        for name in COMBO_NAMES:
            constrained, ranking = max_welfare_ranking(
                ballots, m, keys=COMBOS[name], props=props
            )
            if ranking is not None and free:
                ratios[name].append(constrained / free)
    print(f"n={n} m={m} p={p} trials={trials}")
    for name in COMBO_NAMES:
        values = ratios[name]
        print(
            f"  {name}: feasible {len(values)}/{trials}, "
            f"welfare ratio mean {statistics.mean(values):.4f}, "
            f"min {min(values):.4f}"
        )


def table6_structured():
    print("== Table 6: structured families ==")
    families = []
    for sizes in [(5, 5), (7, 3), (4, 3, 3), (6, 2, 2), (3, 3, 2, 2)]:
        cands = []
        start = 0
        for _ in sizes:
            cands.append([start, start + 1])
            start += 2
        families.append(
            (f"party sizes={sizes}", party_profile(sizes, cands), start)
        )
    for n, m, width in [(8, 8, 2), (8, 8, 3), (12, 9, 3), (12, 12, 4)]:
        families.append(
            (f"cyclic n={n} m={m} w={width}", cyclic_profile(n, m, width), m)
        )
    for label, ballots, m in families:
        props = committee_props(ballots, m)
        counts = {
            name: count_rankings(props, m, COMBOS[name])
            for name in COMBO_NAMES
        }
        rule_clean = []
        for rule_name, rule in RULES.items():
            v = rule_violations(ballots, m, rule(ballots, m), props=props)
            rule_clean.append(f"{rule_name}:jr{v['jr']}/po{v['po']}")
        print(f"{label}: #valid {counts}")
        print(f"    rules violations {' '.join(rule_clean)}")


def table7_committee_level():
    print("== Table 7: committee-level property fractions by size k ==")
    rng = random.Random(1357)
    n, m, p, trials = 10, 8, 0.3, 40
    totals = {}
    counts = {}
    for _ in range(trials):
        ballots = random_profile(rng, n, m, p)
        ballots = tuple(b or ballot([rng.randrange(m)]) for b in ballots)
        props = committee_props(ballots, m)
        for mask, d in props.items():
            k = mask.bit_count()
            if k == 0:
                continue
            counts[k] = counts.get(k, 0) + 1
            for key in KEYS:
                totals[(k, key)] = totals.get((k, key), 0) + d[key]
    print(f"n={n} m={m} p={p} trials={trials}")
    for k in range(1, m + 1):
        fracs = " ".join(
            f"{key}={totals[(k, key)] / counts[k]:.3f}" for key in KEYS
        )
        print(f"  k={k}: {fracs}")


def table8_perturbations():
    print("== Table 8: scaling voters / dummy & universal candidates ==")
    rng = random.Random(2468)
    n, m, p, trials = 8, 7, 0.35, 40
    variants = ["base", "voters x2", "voters x3", "+dummy", "+universal"]
    impossible = {v: {name: 0 for name in COMBO_NAMES} for v in variants}
    for _ in range(trials):
        ballots = random_profile(rng, n, m, p)
        ballots = tuple(b or ballot([rng.randrange(m)]) for b in ballots)
        cases = {
            "base": (ballots, m),
            "voters x2": (ballots * 2, m),
            "voters x3": (ballots * 3, m),
            "+dummy": (ballots, m + 1),
            "+universal": (
                tuple(b | (1 << m) for b in ballots),
                m + 1,
            ),
        }
        for variant, (b, mm) in cases.items():
            props = committee_props(b, mm)
            for name in COMBO_NAMES:
                if count_rankings(props, mm, COMBOS[name]) == 0:
                    impossible[variant][name] += 1
    print(f"n={n} m={m} p={p} trials={trials} (impossible counts)")
    for variant in variants:
        print(f"  {variant}: {impossible[variant]}")


def main():
    start = time.time()
    table1_census()
    table2_random_existence()
    table3_hill_climb()
    table4_rules()
    table5_welfare_price()
    table6_structured()
    table7_committee_level()
    table8_perturbations()
    print(f"total {time.time() - start:.1f}s")


if __name__ == "__main__":
    main()
