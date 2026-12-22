import itertools
import random
import unittest

from approvalrank.core import (
    COMBOS,
    KEYS,
    RULES,
    ballot,
    certificate,
    committee_props,
    count_rankings,
    cyclic_profile,
    evaluate_ranking,
    existence,
    find_ranking,
    max_satisfied_prefixes,
    max_welfare_ranking,
    party_profile,
    random_profile,
    ranking_welfare,
    rule_violations,
)


class TestDefinitions(unittest.TestCase):
    def test_jr_threshold(self):
        # 4 voters, candidate 0 approved by voters 0,1 only.
        ballots = (ballot([0]), ballot([0]), ballot([1]), ballot([1]))
        props = committee_props(ballots, 2)
        # k=1: quota 4, any singleton is JR.
        self.assertTrue(props[ballot([0])]["jr"])
        # k=2: full committee is JR.
        self.assertTrue(props[ballot([0, 1])]["jr"])
        # 6 voters: 3 approve only 0, 3 approve only 1; W={1} at k=2
        # leaves 3 unrepresented supporters of 0, quota ceil(6/2)=3.
        ballots = tuple([ballot([0])] * 3 + [ballot([1])] * 3)
        props = committee_props(ballots, 3)
        self.assertFalse(props[ballot([1, 2])]["jr"])
        self.assertFalse(props[ballot([0, 2])]["jr"])
        self.assertTrue(props[ballot([0, 1])]["jr"])

    def test_implication_chain(self):
        rng = random.Random(4)
        for _ in range(60):
            ballots = random_profile(rng, 6, 5, 0.4)
            props = committee_props(ballots, 5)
            for d in props.values():
                if d["ejr"]:
                    self.assertTrue(d["pjr"])
                if d["pjr"]:
                    self.assertTrue(d["jr"])
                if d["po"]:
                    self.assertTrue(d["wpo"])

    def test_po_and_wpo(self):
        # Candidate 0 approved by everyone, 1 by voter 0 only:
        # {1} is dominated by {0} (voter 0 equal, others better),
        # but not weakly dominated (voter 0 is not strictly better).
        ballots = (ballot([0, 1]), ballot([0]), ballot([0]))
        props = committee_props(ballots, 2)
        self.assertFalse(props[ballot([1])]["po"])
        self.assertTrue(props[ballot([1])]["wpo"])
        self.assertTrue(props[ballot([0])]["po"])

    def test_full_committee_always_good(self):
        rng = random.Random(9)
        for _ in range(30):
            ballots = random_profile(rng, 5, 5, 0.4)
            props = committee_props(ballots, 5)
            full = props[(1 << 5) - 1]
            for key in KEYS:
                self.assertTrue(full[key])


class TestRankings(unittest.TestCase):
    def test_count_matches_brute_force(self):
        rng = random.Random(12)
        for _ in range(25):
            m = 5
            ballots = random_profile(rng, 5, m, 0.4)
            props = committee_props(ballots, m)
            for keys in COMBOS.values():
                brute = 0
                for perm in itertools.permutations(range(m)):
                    mask = 0
                    ok = True
                    for c in perm:
                        mask |= 1 << c
                        if not all(props[mask][key] for key in keys):
                            ok = False
                            break
                    brute += ok
                self.assertEqual(count_rankings(props, m, keys), brute)

    def test_find_ranking_valid(self):
        rng = random.Random(3)
        for _ in range(40):
            ballots = random_profile(rng, 7, 6, 0.35)
            props = committee_props(ballots, 6)
            ranking = find_ranking(props, 6, ("jr", "wpo"))
            self.assertIsNotNone(ranking)
            rows = evaluate_ranking(ballots, 6, ranking)
            for _, _, status in rows:
                self.assertTrue(status["jr"])
                self.assertTrue(status["wpo"])

    def test_unique_jr_po_ranking_regression(self):
        # Hill-climbing found profiles with exactly one JR+PO ranking;
        # pin one down so the counting DP cannot silently drift.
        ballots = (
            ballot([0, 1]),
            ballot([0, 1, 5]),
            ballot([0, 1, 3, 5]),
            ballot([0, 1, 2, 3, 4, 5]),
            ballot([1]),
            ballot([0, 1, 3, 4, 5]),
            ballot([0, 1, 5]),
            ballot([1]),
        )
        props = committee_props(ballots, 6, need=("jr", "po"))
        self.assertEqual(count_rankings(props, 6, ("jr", "po")), 1)
        self.assertEqual(
            find_ranking(props, 6, ("jr", "po")), (1, 0, 5, 3, 4, 2)
        )
        self.assertEqual(max_satisfied_prefixes(props, 6, ("jr", "po")), 6)

    def test_existence_keys(self):
        ballots = cyclic_profile(6, 6, 3)
        result = existence(ballots, 6)
        self.assertEqual(set(result), set(COMBOS))
        self.assertTrue(result["JR+wPO"])


class TestRulesAndWelfare(unittest.TestCase):
    def test_rules_return_permutations(self):
        rng = random.Random(21)
        for _ in range(30):
            ballots = random_profile(rng, 8, 7, 0.35)
            for rule in RULES.values():
                self.assertEqual(sorted(rule(ballots, 7)), list(range(7)))

    def test_score_order_maximises_welfare(self):
        rng = random.Random(8)
        for _ in range(30):
            ballots = random_profile(rng, 7, 6, 0.4)
            welfare, _ = max_welfare_ranking(ballots, 6)
            brute = max(
                ranking_welfare(ballots, 6, perm)
                for perm in itertools.permutations(range(6))
            )
            self.assertEqual(welfare, brute)

    def test_constrained_welfare_not_above_unconstrained(self):
        rng = random.Random(15)
        for _ in range(30):
            ballots = random_profile(rng, 7, 6, 0.4)
            free, _ = max_welfare_ranking(ballots, 6)
            constrained, ranking = max_welfare_ranking(
                ballots, 6, keys=("jr", "wpo")
            )
            self.assertIsNotNone(ranking)
            self.assertLessEqual(constrained, free)

    def test_rule_violations_shape(self):
        ballots = party_profile([3, 3], [[0, 1], [2, 3]])
        violations = rule_violations(ballots, 4, (0, 1, 2, 3))
        self.assertEqual(set(violations), set(KEYS))
        # Prefix {0,1} leaves party 2 unrepresented at k=2, quota 3.
        self.assertGreaterEqual(violations["jr"], 1)


class TestCertificate(unittest.TestCase):
    def test_certificate_feasible(self):
        ballots = cyclic_profile(5, 5, 2)
        cert = certificate(ballots, 5, ("jr", "wpo"))
        self.assertFalse(cert["impossible"])
        self.assertEqual(len(cert["layers"]), 5)
        self.assertTrue(cert["layers"][-1]["reachable"])


if __name__ == "__main__":
    unittest.main()


class TestPjrEjrCharacterisation(unittest.TestCase):
    def test_matches_naive_voter_subset_definition(self):
        rng = random.Random(31)
        for _ in range(120):
            n = rng.randint(2, 7)
            m = rng.randint(2, 6)
            ballots = random_profile(rng, n, m, 0.45)
            props = committee_props(ballots, m)
            for mask in range(1 << m):
                k = mask.bit_count()
                u = [(a & mask).bit_count() for a in ballots]
                pjr = ejr = True
                for r in range(1, n + 1):
                    for S in itertools.combinations(range(n), r):
                        common = (1 << m) - 1
                        union = 0
                        for i in S:
                            common &= ballots[i]
                            union |= ballots[i]
                        for ell in range(1, k + 1):
                            if r * k >= ell * n and common.bit_count() >= ell:
                                if (union & mask).bit_count() < ell:
                                    pjr = False
                                if max(u[i] for i in S) < ell:
                                    ejr = False
                self.assertEqual(props[mask]["pjr"], pjr)
                self.assertEqual(props[mask]["ejr"], ejr)
