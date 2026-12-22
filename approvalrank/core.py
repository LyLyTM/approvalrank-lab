"""Exact small-scale approval-ranking lab.

Reconstruction from the abstract of "Efficient and Proportional
Approval Ranking" (arXiv:2612.35194).  Only the abstract was read, so
the definitions below are the standard committee definitions, stated
explicitly:

* A profile is a tuple of approval ballots, each a bitmask over
  ``m`` candidates.  A ranking is a permutation; its prefix of size
  ``k`` is a committee of size ``k``.
* JR (justified representation) for a committee ``W`` of size ``k``:
  every group of at least ``n/k`` voters sharing a common approved
  candidate contains a voter approving some member of ``W``.
  Equivalently, no candidate has ``ceil(n/k)`` or more supporters
  that are all unrepresented by ``W``.
* PJR: every group ``S`` with ``|S| >= ell*n/k`` and at least ``ell``
  commonly approved candidates has at least ``ell`` members of ``W``
  approved by somebody in ``S``.
* EJR: under the same hypothesis, some voter in ``S`` approves at
  least ``ell`` members of ``W``.
* PO (Pareto optimality): no other committee of the same size gives
  every voter at least as many approved members and some voter more.
* wPO (weak PO): no other committee of the same size gives every
  voter strictly more approved members.

A ranking satisfies prefix-X when every prefix committee satisfies X.
Existence and counting of such rankings is exact dynamic programming
over the subset lattice.  Pure standard library; ``Fraction`` where
a rule needs exact rational scores.
"""

from fractions import Fraction
from itertools import combinations
from math import ceil
import random

KEYS = ("jr", "pjr", "ejr", "po", "wpo")
COMBOS = {
    "JR+PO": ("jr", "po"),
    "JR+wPO": ("jr", "wpo"),
    "PJR+PO": ("pjr", "po"),
    "PJR+wPO": ("pjr", "wpo"),
    "EJR+PO": ("ejr", "po"),
    "EJR+wPO": ("ejr", "wpo"),
    "JR": ("jr",),
    "PJR": ("pjr",),
    "EJR": ("ejr",),
    "PO": ("po",),
    "wPO": ("wpo",),
}


def ballot(candidates):
    """Bitmask ballot from an iterable of candidate indices."""
    mask = 0
    for c in candidates:
        mask |= 1 << c
    return mask


def show_ballots(ballots, m):
    return [tuple(c for c in range(m) if a >> c & 1) for a in ballots]


def approval_scores(ballots, m):
    return [sum(1 for a in ballots if a >> c & 1) for c in range(m)]


def committee_props(ballots, m, need=KEYS):
    """Exact JR/PJR/EJR/PO/wPO status of every committee (bitmask).

    Returns ``{mask: {"jr": bool, ..., "u": utility tuple}}`` for the
    requested keys plus utilities.  PJR/EJR use exact supporter-set
    characterisations (see below); PO/wPO check all same-size
    committees.
    """
    n = len(ballots)
    need = set(need)
    # Supporters of every candidate subset T, for the PJR/EJR checks.
    # EJR fails iff some ell-subset T has >= ceil(ell*n/k) supporters
    # each approving < ell committee members (take S to be exactly
    # those supporters; their common candidates include T).  PJR
    # fails iff some ell-subset T and some U subset of W with
    # |U| < ell have >= ceil(ell*n/k) supporters of T whose approved
    # committee members all lie in U.  Both characterisations are
    # exact and avoid enumerating voter subsets.
    supporters = None
    if "pjr" in need or "ejr" in need:
        supporters = {}
        for tmask in range(1, 1 << m):
            supporters[tmask] = [
                i for i, a in enumerate(ballots) if a & tmask == tmask
            ]
    out = {}
    for mask in range(1 << m):
        k = mask.bit_count()
        u = tuple((a & mask).bit_count() for a in ballots)
        d = {"u": u}
        if "jr" in need:
            jr = True
            if k:
                thr = ceil(n / k)
                cnt = [0] * m
                for a in ballots:
                    if not (a & mask):
                        aa = a
                        while aa:
                            b = aa & -aa
                            cnt[b.bit_length() - 1] += 1
                            aa ^= b
                jr = all(v < thr for v in cnt)
            d["jr"] = jr
        if supporters is not None:
            pjr = ejr = True
            if k:
                members = [c for c in range(m) if mask >> c & 1]
                for ell in range(1, k + 1):
                    quota = ceil(ell * n / k)
                    small_subsets = [
                        ballot(U)
                        for j in range(ell)
                        for U in combinations(members, j)
                    ]
                    for T in combinations(range(m), ell):
                        supp = supporters[ballot(T)]
                        if len(supp) < quota:
                            continue
                        if "ejr" in need and ejr:
                            if (
                                sum(1 for i in supp if u[i] < ell)
                                >= quota
                            ):
                                ejr = False
                        if "pjr" in need and pjr:
                            for umask in small_subsets:
                                if (
                                    sum(
                                        1
                                        for i in supp
                                        if (ballots[i] & mask) | umask
                                        == umask
                                    )
                                    >= quota
                                ):
                                    pjr = False
                                    break
                        if not pjr and not ejr:
                            break
                    if not pjr and not ejr:
                        break
            d["pjr"] = pjr
            d["ejr"] = ejr
        if "po" in need:
            d["po"] = True
        if "wpo" in need:
            d["wpo"] = True
        out[mask] = d
    if "po" in need or "wpo" in need:
        byk = {}
        for mask in range(1 << m):
            byk.setdefault(mask.bit_count(), []).append(mask)
        for masks in byk.values():
            us = [out[mask]["u"] for mask in masks]
            for mask in masks:
                u = out[mask]["u"]
                for u2 in us:
                    if (
                        "po" in need
                        and out[mask]["po"]
                        and all(a >= b for a, b in zip(u2, u))
                        and any(a > b for a, b in zip(u2, u))
                    ):
                        out[mask]["po"] = False
                    if (
                        "wpo" in need
                        and out[mask]["wpo"]
                        and all(a > b for a, b in zip(u2, u))
                    ):
                        out[mask]["wpo"] = False
    return out


def _good(props, mask, keys):
    return all(props[mask][key] for key in keys)


def count_rankings(props, m, keys):
    """Exact number of rankings whose every prefix satisfies keys."""
    dp = {0: 1}
    for k in range(1, m + 1):
        ndp = {}
        for mask in range(1 << m):
            if mask.bit_count() != k or not _good(props, mask, keys):
                continue
            total = 0
            mm = mask
            while mm:
                b = mm & -mm
                total += dp.get(mask ^ b, 0)
                mm ^= b
            if total:
                ndp[mask] = total
        dp = ndp
        if not dp:
            return 0
    return sum(dp.values())


def find_ranking(props, m, keys):
    """One ranking whose every prefix satisfies keys, or None."""
    parent = {0: None}
    layers = [{0}]
    for k in range(1, m + 1):
        layer = set()
        for mask in range(1 << m):
            if mask.bit_count() != k or not _good(props, mask, keys):
                continue
            mm = mask
            while mm:
                b = mm & -mm
                if mask ^ b in layers[-1]:
                    parent[mask] = mask ^ b
                    layer.add(mask)
                    break
                mm ^= b
        if not layer:
            return None
        layers.append(layer)
    mask = (1 << m) - 1
    ranking = []
    while mask:
        prev = parent[mask]
        ranking.append((mask ^ prev).bit_length() - 1)
        mask = prev
    return tuple(reversed(ranking))


def max_satisfied_prefixes(props, m, keys):
    """Largest number of prefixes of one ranking satisfying keys."""
    dp = {0: 0}
    for k in range(1, m + 1):
        ndp = {}
        for mask in range(1 << m):
            if mask.bit_count() != k:
                continue
            sat = 1 if _good(props, mask, keys) else 0
            best = -1
            mm = mask
            while mm:
                b = mm & -mm
                if mask ^ b in dp:
                    best = max(best, dp[mask ^ b] + sat)
                mm ^= b
            if best >= 0:
                ndp[mask] = best
        dp = ndp
    return max(dp.values())


def existence(ballots, m):
    """{combo name: ranking exists} for every combo in COMBOS."""
    props = committee_props(ballots, m)
    return {
        name: count_rankings(props, m, keys) > 0
        for name, keys in COMBOS.items()
    }


def evaluate_ranking(ballots, m, ranking, props=None):
    """Per-prefix property status of a ranking."""
    if props is None:
        props = committee_props(ballots, m)
    rows = []
    mask = 0
    for pos, c in enumerate(ranking, start=1):
        mask |= 1 << c
        rows.append(
            (pos, c, {key: props[mask][key] for key in KEYS})
        )
    return rows


def ranking_welfare(ballots, m, ranking):
    """Sum over prefixes of total approved members.

    Equals sum_c score(c) * (m - position(c) + 1); rewards putting
    broadly approved candidates early.
    """
    scores = approval_scores(ballots, m)
    return sum(
        scores[c] * (m - pos) for pos, c in enumerate(ranking)
    )


def max_welfare_ranking(ballots, m, keys=(), props=None):
    """Max-welfare ranking subject to prefix keys (exact subset DP).

    Returns (welfare, ranking) or (None, None) if infeasible.
    """
    scores = approval_scores(ballots, m)
    if keys and props is None:
        props = committee_props(ballots, m, need=keys)
    dp = {0: (0, None)}
    layers = [dp]
    for k in range(1, m + 1):
        ndp = {}
        for mask in range(1 << m):
            if mask.bit_count() != k:
                continue
            if keys and not _good(props, mask, keys):
                continue
            best = None
            mm = mask
            while mm:
                b = mm & -mm
                c = b.bit_length() - 1
                prev = mask ^ b
                if prev in layers[-1]:
                    value = layers[-1][prev][0] + scores[c] * (m - k + 1)
                    if best is None or value > best[0]:
                        best = (value, prev)
                mm ^= b
            if best is not None:
                ndp[mask] = best
        if not ndp:
            return None, None
        layers.append(ndp)
    full = (1 << m) - 1
    welfare = layers[m][full][0]
    ranking = []
    mask = full
    for k in range(m, 0, -1):
        prev = layers[k][mask][1]
        ranking.append((mask ^ prev).bit_length() - 1)
        mask = prev
    return welfare, tuple(reversed(ranking))


# ---------------------------------------------------------------- rules

def score_order(ballots, m):
    """Approval Voting order: decreasing approval score."""
    scores = approval_scores(ballots, m)
    return tuple(sorted(range(m), key=lambda c: (-scores[c], c)))


def coverage_order(ballots, m):
    """Greedy coverage: maximise newly represented voters each step."""
    scores = approval_scores(ballots, m)
    represented = [False] * len(ballots)
    remaining = set(range(m))
    ranking = []
    while remaining:
        def key(c):
            newly = sum(
                1
                for i, a in enumerate(ballots)
                if not represented[i] and a >> c & 1
            )
            return (-newly, -scores[c], c)

        c = min(remaining, key=key)
        ranking.append(c)
        remaining.remove(c)
        for i, a in enumerate(ballots):
            if a >> c & 1:
                represented[i] = True
    return tuple(ranking)


def seq_pav_order(ballots, m):
    """Sequential PAV: marginal sum of 1/(1+represented count)."""
    rep = [0] * len(ballots)
    remaining = set(range(m))
    ranking = []
    while remaining:
        def gain(c):
            return sum(
                Fraction(1, 1 + rep[i])
                for i, a in enumerate(ballots)
                if a >> c & 1
            )

        c = min(remaining, key=lambda c: (-gain(c), c))
        ranking.append(c)
        remaining.remove(c)
        for i, a in enumerate(ballots):
            if a >> c & 1:
                rep[i] += 1
    return tuple(ranking)


def phragmen_order(ballots, m):
    """Sequential Phragmen: minimise the maximal voter load.

    Choosing candidate c raises every supporter's load to
    t = (1 + sum of supporter loads) / |supporters|; pick the
    smallest such t (candidates without supporters go last).
    """
    loads = [Fraction(0)] * len(ballots)
    remaining = set(range(m))
    ranking = []
    while remaining:
        def level(c):
            supp = [i for i, a in enumerate(ballots) if a >> c & 1]
            if not supp:
                return None
            return (1 + sum(loads[i] for i in supp)) / len(supp)

        with_supp = [c for c in remaining if level(c) is not None]
        if with_supp:
            c = min(with_supp, key=lambda c: (level(c), c))
            t = level(c)
            for i, a in enumerate(ballots):
                if a >> c & 1 and loads[i] < t:
                    loads[i] = t
        else:
            c = min(remaining)
        ranking.append(c)
        remaining.remove(c)
    return tuple(ranking)


def weighted_coverage_order(ballots, m):
    """Coverage of the unrepresented + weighted approval scores.

    Reconstruction-flavoured heuristic for the algorithm sketched in
    the abstract: unrepresented voters carry weight 1, represented
    voters weight 1/(1+rep)^2, and each step picks the candidate
    with the largest weighted approval score (ties by raw score).
    """
    scores = approval_scores(ballots, m)
    rep = [0] * len(ballots)
    remaining = set(range(m))
    ranking = []
    while remaining:
        def gain(c):
            return sum(
                Fraction(1) if rep[i] == 0 else Fraction(1, (1 + rep[i]) ** 2)
                for i, a in enumerate(ballots)
                if a >> c & 1
            )

        c = min(remaining, key=lambda c: (-gain(c), -scores[c], c))
        ranking.append(c)
        remaining.remove(c)
        for i, a in enumerate(ballots):
            if a >> c & 1:
                rep[i] += 1
    return tuple(ranking)


RULES = {
    "score": score_order,
    "coverage": coverage_order,
    "seq_pav": seq_pav_order,
    "phragmen": phragmen_order,
    "weighted_cov": weighted_coverage_order,
}


def rule_violations(ballots, m, ranking, props=None):
    """{key: number of prefixes violating key} for a ranking."""
    rows = evaluate_ranking(ballots, m, ranking, props=props)
    return {
        key: sum(1 for _, _, status in rows if not status[key])
        for key in KEYS
    }


# ------------------------------------------------------------- profiles

def random_profile(rng, n, m, p):
    return tuple(
        ballot(c for c in range(m) if rng.random() < p)
        for _ in range(n)
    )


def party_profile(sizes, party_candidates):
    """Disjoint parties: party j has sizes[j] voters approving
    exactly party_candidates[j] (a list of candidate lists)."""
    ballots = []
    for size, cands in zip(sizes, party_candidates):
        ballots.extend([ballot(cands)] * size)
    return tuple(ballots)


def cyclic_profile(n, m, width):
    """Voter i approves width consecutive candidates starting at i."""
    return tuple(
        ballot((i + t) % m for t in range(width)) for i in range(n)
    )


def certificate(ballots, m, keys):
    """JSON-able certificate that no ranking satisfies prefix keys.

    Lists, for every committee size, the committees that satisfy the
    keys and are reachable through good prefixes; an empty reachable
    layer proves impossibility.
    """
    props = committee_props(ballots, m, need=keys)
    layers = []
    reach = {0}
    for k in range(1, m + 1):
        good = [
            mask
            for mask in range(1 << m)
            if mask.bit_count() == k and _good(props, mask, keys)
        ]
        reach = {
            mask
            for mask in good
            if any(
                mask ^ (1 << c) in reach
                for c in range(m)
                if mask >> c & 1
            )
        }
        layers.append(
            {
                "k": k,
                "good_committees": [
                    [c for c in range(m) if mask >> c & 1]
                    for mask in sorted(good)
                ],
                "reachable": [
                    [c for c in range(m) if mask >> c & 1]
                    for mask in sorted(reach)
                ],
            }
        )
        if not reach:
            break
    return {
        "ballots": [list(b) for b in show_ballots(ballots, m)],
        "m": m,
        "keys": list(keys),
        "layers": layers,
        "impossible": not reach,
    }
