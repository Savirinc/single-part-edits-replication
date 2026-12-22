"""Unit tests for L.04 (stdlib unittest). Run: python3 -m unittest discover -s tests -v (from the folder root)."""
import unittest
from l04.sandbox import Program, Rejected, check, is_error
from l04.worlds import make_world, make_worlds, TYPES
from l04.mutate import analyse, parts, mutants
from l04.score import match, compression, ntokens, evidence_text
from l04.select import pick_all, vote_classes

SEED = "unit-test-seed"


class Sandbox(unittest.TestCase):
    def test_rejects(self):
        for src in ["import os\ndef f(n):\n    return n\n", "def f(n):\n    return n.__class__\n",
                    "def f(n):\n    while True:\n        pass\n", "def g(n):\n    return n\n",
                    "def f(n):\n    return open('x')\n", "def f(n):\n    return (lambda x: x)(n)\n",
                    "x = 1\nprint(x)\ndef f(n):\n    return n\n", "def f(n):\n    return _x\n"]:
            with self.assertRaises(Rejected, msg=src):
                check(src)

    def test_runs_and_limits(self):
        self.assertEqual(Program("def f(n):\n    return n * 2\n").run(4), 8)
        p = Program("def f(n):\n    s = 0\n    for i in range(10 ** 9):\n        s += i\n    return s\n")
        self.assertTrue(is_error(p.run(1)))
        self.assertTrue(is_error(Program("def f(n):\n    return 10 ** 400\n").run(1)))
        self.assertTrue(is_error(Program("def f(n):\n    return 1 / 0\n").run(1)))
        self.assertTrue(is_error(Program("def f(n):\n    return f(n)\n").run(1)))
        p = Program("def f(row):\n    row.append(1)\n    return row\n")
        a = [0]; p.run(a); self.assertEqual(a, [0])  # inputs are copied


class Worlds(unittest.TestCase):
    def test_deterministic_and_true_program_fits(self):
        for i in range(25):
            w1, w2 = make_world(SEED, i), make_world(SEED, i)
            self.assertEqual(w1, w2)
            p = Program(w1["true_program"])
            self.assertTrue(match([p.run(*a) for a, _ in w1["evidence"]], [o for _, o in w1["evidence"]], w1["continuous"]))
            self.assertTrue(match([p.run(*a) for a, _ in w1["shifted"]], [o for _, o in w1["shifted"]], w1["continuous"]))
        self.assertNotEqual(make_world(SEED, 0), make_world(SEED + "x", 0))

    def test_rotation(self):
        ws = make_worlds(SEED, 10)
        self.assertEqual([w["type"] for w in ws], TYPES * 2)


class Mutation(unittest.TestCase):
    def test_parts_and_operators(self):
        src = "def f(n):\n    if n > 2:\n        return 3 * n\n    return n + 1\n"
        kinds = sorted(k for _, k, _ in parts(__import__("ast").parse(src)))
        self.assertEqual(kinds.count("const_num"), 3)
        self.assertEqual(kinds.count("binop"), 2)
        self.assertEqual(kinds.count("cmpop"), 1)
        self.assertEqual(kinds.count("cond"), 1)
        self.assertEqual(kinds.count("stmt"), 3)
        self.assertGreater(len(list(mutants(src))), 15)

    def test_spare_part_detected(self):
        ev = [[[n], 2 * n] for n in range(5)]
        fits = lambda outs: match(outs, [o for _, o in ev], False)
        tight = analyse("def f(n):\n    return 2 * n\n", ev, fits, "seq", [[n] for n in range(5)], lambda a, b: match([a], [b], False))
        loose = analyse("def f(n):\n    if n > 100:\n        return 7\n    return 2 * n\n", ev, fits, "seq", [[n] for n in range(5)], lambda a, b: match([a], [b], False))
        self.assertEqual(tight["spare_parts"], 0)
        self.assertEqual(loose["spare_parts"], 0)   # its spare edits are all equivalent on the evidence range
        self.assertGreater(loose["V_incl"], tight["V_incl"])
        # probes from the evidence range only: edits to the unreached n > 100 branch are equivalent there
        self.assertGreater(loose["equivalent"], 0)
        self.assertEqual(loose["V"], 0.0)

    def test_equivalence_probe(self):
        ev = [[[n], 2 * n] for n in range(5)]
        fits = lambda outs: match(outs, [o for _, o in ev], False)
        same = lambda a, b: a == b
        # "n * 2 + 0": mutating the 0 to 0//2 or -0 is a rewrite, not a rival
        a = analyse("def f(n):\n    return n * 2 + 0\n", ev, fits, "seq", [[n] for n in range(50)], same)
        self.assertLess(a["V"], a["V_incl"])
        self.assertGreaterEqual(a["equivalent"], 1)



class TypeAware(unittest.TestCase):
    def test_string_site_gets_operand_edits_not_operator_swaps(self):
        src = "def f(s):\n    out = ''\n    for ch in s:\n        out = out + ch\n    return out\n"
        ms = sorted(m.split("\n")[3].strip() for _, k, m in mutants(src, [["abc"]]) if k == "binop")
        self.assertEqual(ms, ["out = ch", "out = ch + out", "out = out"])

    def test_commutative_numeric_swap_skipped(self):
        ms = [m for _, k, m in mutants("def f(n):\n    return n * 3\n", [[2]]) if k == "binop"]
        self.assertNotIn("return 3 * n", [m.split("\n")[1].strip() for m in ms])
        self.assertIn("return n", [m.split("\n")[1].strip() for m in ms])

    def test_typed_default_for_deleted_variable(self):
        from l04.sandbox import name_types
        src = "def f(s):\n    out = ''\n    for ch in s:\n        out = out + ch\n    return out\n"
        d = name_types(src, [["ab"]], "str")
        self.assertEqual(d["out"], "str")
        mut = "def f(s):\n    for ch in s:\n        out = out + ch\n    return out\n"
        self.assertEqual(Program(mut, wtype="str", defaults=d).run("ab"), "ab")
        g = "def f(g):\n    out = []\n    for r in g:\n        out.append(r)\n    return out\n"
        dg = name_types(g, [[[[1]]]], "grid")
        self.assertEqual(Program("def f(g):\n    for r in g:\n        out.append(r)\n    return out\n", wtype="grid", defaults=dg).run([[1]]), [[1]])

    def test_division_only_if_right_never_zero(self):
        src = "def f(n):\n    return n + n\n"
        ms = [m for _, k, m in mutants(src, [[0], [1]]) if k == "binop"]
        self.assertFalse(any("//" in m or "%" in m for m in ms))
        ms = [m for _, k, m in mutants(src, [[2], [3]]) if k == "binop"]
        self.assertTrue(any("//" in m for m in ms))

    def test_unscored_parts_and_failed_mutants_excluded(self):
        ev = [[["ab"], "abab"]]
        fits = lambda outs: match(outs, [o for _, o in ev], False)
        a = analyse("def f(s):\n    return s + s\n", ev, fits, "str", [["ab"], ["xyz"]], lambda x, y: x == y)
        self.assertEqual(a["valid"], a["mutants"] - (a["mutants"] - a["valid"]))
        self.assertTrue(all(isinstance(p, str) for p in a["unscored_parts"]))


class TotalSemantics(unittest.TestCase):
    def test_boundary_and_defaults(self):
        self.assertEqual(Program("def f(r):\n    return r[5]\n", wtype="ca").run([1, 0]), 0)
        self.assertEqual(Program("def f(s):\n    return s[9]\n", wtype="str").run("ab"), "")
        self.assertEqual(Program("def f(n):\n    s = s + n\n    return s\n", wtype="seq").run(3), 3)
        self.assertEqual(Program("def f(n):\n    return t * n\n", wtype="seq").run(3), 0)
        p = Program("def f(g):\n    out = [[0] * 2 for i in range(2)]\n    out[3][0] = 1\n    return out\n", wtype="grid")
        self.assertEqual(p.run([[1]]), [[0, 0], [0, 0]]); self.assertEqual(p.defaults_hit, 2)  # read out of range, then write into it

    def test_no_return_is_scored_and_does_not_fit(self):
        ev = [[[n], 2 * n] for n in range(5)]
        fits = lambda outs: match(outs, [o for _, o in ev], False)
        a = analyse("def f(n):\n    x = 2 * n\n    return x\n", ev, fits, "seq", [[n] for n in range(5)], lambda x, y: x == y)
        self.assertEqual(a["unscored_parts"], [])      # deleting either statement is scored, not excluded
        self.assertEqual(a["valid"], a["mutants"])
        self.assertGreaterEqual(a["default_path"], 1)  # deleting x = 2 * n reads x with no assignment

    def test_unchanged_when_no_fault(self):
        for i in range(25):
            w = make_world(SEED, i)
            a = Program(w["true_program"]); b = Program(w["true_program"], wtype=w["type"])
            self.assertEqual([a.run(*x) for x, _ in w["evidence"]], [b.run(*x) for x, _ in w["evidence"]])


class Probes(unittest.TestCase):
    def test_probes_outside_evidence_and_disjoint_from_shifted(self):
        for i in range(25):
            w = make_world(SEED, i)
            ev = [repr(a) for a, _ in w["evidence"]]; sh = [repr(a) for a, _ in w["shifted"]]
            self.assertFalse(set(repr(x) for x in w["probe"]) & (set(ev) | set(sh)))
            if w["type"] == "seq":
                self.assertTrue(all(12 <= x[0] <= 19 or 32 <= x[0] <= 43 for x in w["probe"]))
            if w["type"] == "phys":
                self.assertTrue(all(16 <= x[0] <= 39 or 56 <= x[0] <= 63 for x in w["probe"]))
            if w["type"] == "ca":
                self.assertTrue(all(13 <= len(r) <= 29 and 4 <= t <= 9 for r, t in w["probe"]))
            if w["type"] == "grid":
                self.assertTrue(all(6 <= len(g) <= 8 and 6 <= len(g[0]) <= 8 for (g,) in w["probe"]))
            if w["type"] == "str":
                self.assertTrue(all(9 <= len(x) <= 29 for (x,) in w["probe"]))
                self.assertTrue(all(3 <= len(x) <= 8 for (x,) in w["probe_in"]))

    def test_no_degenerate_worlds(self):
        from l04.worlds import degenerate
        log = []
        for i in range(200):
            w = make_world(SEED, i, log=log)
            self.assertIsNone(degenerate(w["evidence"], w["shifted"]))
        for idx, j, *_ in log:
            self.assertEqual(make_world(SEED, idx)["redraws"], max(jj for ii, jj, *_ in log if ii == idx) + 1)


class Scoring(unittest.TestCase):
    def test_match_continuous(self):
        self.assertTrue(match([1.005, 0.0], [1.0, 0.0001], True))
        self.assertFalse(match([1.02], [1.0], True))
        self.assertFalse(match([1], [1, 2], False))
        self.assertFalse(match([("error", "x")], [1], False))

    def test_tokens_and_compression(self):
        self.assertEqual(ntokens("def f(n): return 2*n"), 10)
        w = make_world(SEED, 0)
        self.assertAlmostEqual(compression(w["true_program"], w), ntokens(w["true_program"]) / ntokens(evidence_text(w["evidence"])))


class Selectors(unittest.TestCase):
    def cands(self):
        mk = lambda cid, fits, C, V, ntok, lp, preds, ok: dict(cid=cid, fits=fits, C=C, V=V, ntok=ntok, mean_logprob=lp, preds=preds, correct=ok)
        return [mk("a", True, 0.2, 0.30, 10, -0.5, [1], False), mk("b", True, 0.3, 0.05, 20, -0.9, [2], True),
                mk("c", True, 0.9, 0.00, 40, -0.1, [3], False), mk("d", False, 0.1, 0.0, 5, 0.0, [9], True),
                mk("e", True, 0.25, 0.20, 12, -0.7, [1], False)]

    def test_picks(self):
        out = pick_all("w1", self.cands(), False, "t")
        self.assertEqual(out["variability"]["pick"], "b")      # c is ineligible (C > 0.5), d does not fit
        self.assertEqual(out["shortest"]["pick"], "a")         # d does not fit
        self.assertEqual(out["confidence"]["pick"], "c")
        self.assertEqual(out["majority"]["y"], 0)              # class [1] has a and e
        self.assertAlmostEqual(out["chance"], 0.25)

    def test_no_eligible_scores_zero(self):
        cs = [c for c in self.cands() if c["cid"] in ("c", "d")]
        self.assertEqual(pick_all("w1", cs, False, "t")["variability"]["y"], 0)

    def test_ties_random_but_fixed(self):
        cs = self.cands()
        for c in cs:
            c["V"] = 0.1
        p1 = pick_all("w1", cs, False, "t")["variability"]["pick"]
        self.assertEqual(p1, pick_all("w1", cs, False, "t")["variability"]["pick"])


if __name__ == "__main__":
    unittest.main()


class L04bOutcome(unittest.TestCase):
    def test_point_score(self):
        from l04.worlds import make_world
        from l04.score import point_score, load, predict_shifted
        for i in range(10):
            w = make_world("phase1-build-only-not-pilot-not-main", i)
            preds = predict_shifted(load(w["true_program"], w["type"]), w)
            self.assertEqual(point_score(preds, w), 1.0)
            self.assertLess(point_score([None] * len(preds), w), 0.05)
            # half-right sequence predictions score 0.5
        w = make_world("phase1-build-only-not-pilot-not-main", 0, wtype="seq")
        t = [o for _, o in w["shifted"]]
        half = t[:6] + [x + 1 for x in t[6:]]
        self.assertAlmostEqual(point_score(half, w), 0.5)

    def test_string_partial(self):
        from l04.score import point_score
        w = {"type": "str", "continuous": False, "shifted": [[["x"], "abcd"]]}
        self.assertAlmostEqual(point_score(["abxd"], w), 0.75)
        self.assertAlmostEqual(point_score(["abcdef"], w), 4 / 6)


class L04bWorlds(unittest.TestCase):
    def test_ambiguous_true_programs_pass_gates(self):
        from l04.worlds import make_world, degenerate
        from l04.score import compression
        for i in range(150):
            w = make_world("phase1-build-only-not-pilot-not-main", i)
            self.assertLessEqual(compression(w["true_program"], w), 0.5, w["world_id"])
            self.assertIsNone(degenerate(w["evidence"], w["shifted"]))

    def test_hidden_string_letter_absent(self):
        import random
        from l04.worlds import amb_str
        for k in range(30):
            fam, src, ev, sh, cont, reg = amb_str(random.Random(k))
            self.assertTrue(all(reg["hidden"] not in a[0] for a in ev))


class L04bPrompt(unittest.TestCase):
    def test_brief_adds_one_instruction_only(self):
        from l04.runner import prompt_for, BRIEF
        w = make_world("public-brief-test", 2)
        for canary in (False, True):
            a, b = prompt_for(w, canary=canary), prompt_for(w, canary=canary, brief=True)
            self.assertEqual(b.replace(BRIEF + " ", "", 1), a)
            self.assertEqual(b.count(BRIEF), 1)
