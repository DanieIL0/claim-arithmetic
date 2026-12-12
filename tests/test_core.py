import contextlib
import copy
import io
import json
import os
import tempfile
import unittest

from claim_arithmetic import DEMO, check
from claim_arithmetic.__main__ import main


def _ev(eid, num, den, split="test", metric="acc", unit="fraction"):
    return {"id": eid, "split": split, "metric": metric, "unit": unit,
            "numerator": num, "denominator": den}


def _co(cid, before, after, op, places=2, split="test", metric="acc", unit="fraction"):
    return {"id": cid, "before": before, "after": after, "split": split,
            "metric": metric, "unit": unit, "operation": op, "places": places}


def _cl(contract, before, after, op, value):
    return {"contract": contract, "before": before, "after": after,
            "operation": op, "value": value}


def _run_main(argv):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = main(argv)
    try:
        out = json.loads(buf.getvalue())
    except Exception:
        out = None
    return code, out


class TestCore(unittest.TestCase):
    def test_demo_ok(self):
        res = check(DEMO)
        self.assertTrue(res["ok"])
        self.assertEqual(res["findings"], [])

    def test_positive_pp(self):
        data = {
            "evidence": [_ev("a", 80, 100), _ev("b", 84, 100)],
            "contracts": [_co("c", "a", "b", "percentage_points", 2)],
            "claims": [_cl("c", "a", "b", "percentage_points", "4.00")],
        }
        res = check(data)
        self.assertTrue(res["ok"])
        data["claims"][0]["value"] = "4"
        self.assertTrue(check(data)["ok"])

    def test_positive_relative(self):
        data = {
            "evidence": [_ev("a", 80, 100), _ev("b", 84, 100)],
            "contracts": [_co("c", "a", "b", "relative_percent", 2)],
            "claims": [_cl("c", "a", "b", "relative_percent", "5.00")],
        }
        self.assertTrue(check(data)["ok"])
        data["claims"][0]["value"] = "+5.00"
        self.assertTrue(check(data)["ok"])

    def test_value_mismatch(self):
        data = {
            "evidence": [_ev("a", 80, 100), _ev("b", 84, 100)],
            "contracts": [_co("c", "a", "b", "percentage_points", 2)],
            "claims": [_cl("c", "a", "b", "percentage_points", "5.00")],
        }
        res = check(data)
        self.assertFalse(res["ok"])
        reasons = [f.get("reason") for f in res["findings"]]
        self.assertIn("value_mismatch", reasons)
        f = [x for x in res["findings"] if x.get("reason") == "value_mismatch"][0]
        self.assertEqual(f["expected"], "4.00")

    def test_scope_mismatch(self):
        data = {
            "evidence": [_ev("a", 80, 100, split="test"), _ev("b", 84, 100, split="test")],
            "contracts": [_co("c", "a", "b", "percentage_points", 2, split="dev")],
            "claims": [_cl("c", "a", "b", "percentage_points", "4.00")],
        }
        res = check(data)
        self.assertFalse(res["ok"])
        self.assertIn("scope_mismatch", [f.get("reason") for f in res["findings"]])
        data2 = {
            "evidence": [_ev("a", 80, 100, unit="fraction"), _ev("b", 84, 100, unit="fraction")],
            "contracts": [_co("c", "a", "b", "percentage_points", 2, unit="percent")],
            "claims": [_cl("c", "a", "b", "percentage_points", "4.00")],
        }
        res2 = check(data2)
        self.assertFalse(res2["ok"])
        self.assertIn("scope_mismatch", [f.get("reason") for f in res2["findings"]])

    def test_operation_mismatch(self):
        data = {
            "evidence": [_ev("a", 80, 100), _ev("b", 84, 100)],
            "contracts": [_co("c", "a", "b", "percentage_points", 2)],
            "claims": [_cl("c", "a", "b", "relative_percent", "5.00")],
        }
        res = check(data)
        self.assertFalse(res["ok"])
        self.assertIn("operation_mismatch", [f.get("reason") for f in res["findings"]])

    def test_run_mismatch(self):
        data = {
            "evidence": [_ev("a", 80, 100), _ev("b", 84, 100)],
            "contracts": [_co("c", "a", "b", "percentage_points", 2)],
            "claims": [_cl("c", "b", "a", "percentage_points", "4.00")],
        }
        res = check(data)
        self.assertFalse(res["ok"])
        self.assertIn("run_mismatch", [f.get("reason") for f in res["findings"]])

    def test_missing_claim(self):
        data = {
            "evidence": [_ev("a", 80, 100), _ev("b", 84, 100)],
            "contracts": [_co("c", "a", "b", "percentage_points", 2)],
            "claims": [],
        }
        res = check(data)
        self.assertFalse(res["ok"])
        self.assertIn("missing_claim", [f.get("reason") for f in res["findings"]])

    def test_duplicate_and_missing_invalid(self):
        dup = {"evidence": [_ev("a", 80, 100), _ev("a", 84, 100)],
               "contracts": [], "claims": []}
        with self.assertRaises(ValueError):
            check(dup)
        miss = {"evidence": [_ev("a", 80, 100)],
                "contracts": [_co("c", "a", "ghost", "percentage_points", 2)],
                "claims": []}
        with self.assertRaises(ValueError):
            check(miss)
        unk = {"evidence": [_ev("a", 80, 100), _ev("b", 84, 100)],
               "contracts": [_co("c", "a", "b", "percentage_points", 2)],
               "claims": [_cl("ghost", "a", "b", "percentage_points", "4.00")]}
        with self.assertRaises(ValueError):
            check(unk)

    def test_zero_baseline(self):
        ev = [_ev("a", 0, 100), _ev("b", 5, 100)]
        rel = {"evidence": ev,
               "contracts": [_co("c", "a", "b", "relative_percent", 2)],
               "claims": [_cl("c", "a", "b", "relative_percent", "5.00")]}
        res = check(rel)
        self.assertFalse(res["ok"])
        self.assertIn("zero_baseline", [f.get("reason") for f in res["findings"]])
        pp = {"evidence": ev,
              "contracts": [_co("c", "a", "b", "percentage_points", 2)],
              "claims": [_cl("c", "a", "b", "percentage_points", "5.00")]}
        self.assertTrue(check(pp)["ok"])

    def test_ties_rounding(self):
        ev = [_ev("a", 0, 40), _ev("b", 1, 40)]
        data = {"evidence": ev,
                "contracts": [_co("c", "a", "b", "percentage_points", 0)],
                "claims": [_cl("c", "a", "b", "percentage_points", "3")]}
        self.assertTrue(check(data)["ok"])
        bad = copy.deepcopy(data)
        bad["claims"][0]["value"] = "2"
        res = check(bad)
        self.assertFalse(res["ok"])
        self.assertIn("value_mismatch", [f.get("reason") for f in res["findings"]])
        rev = {"evidence": ev,
               "contracts": [_co("c", "b", "a", "percentage_points", 0)],
               "claims": [_cl("c", "b", "a", "percentage_points", "-3")]}
        self.assertTrue(check(rev)["ok"])

    def test_invalid_counts_and_operation(self):
        with self.assertRaises(ValueError):
            check({"evidence": [_ev("a", 5, 4)], "contracts": [], "claims": []})
        with self.assertRaises(ValueError):
            check({"evidence": [_ev("a", 0, 0)], "contracts": [], "claims": []})
        with self.assertRaises(ValueError):
            check({"evidence": [_ev("a", -1, 100)], "contracts": [], "claims": []})
        good_ev = [_ev("a", 80, 100), _ev("b", 84, 100)]
        bad_op = {"evidence": good_ev,
                  "contracts": [{"id": "c", "before": "a", "after": "b", "split": "test",
                                 "metric": "acc", "unit": "fraction",
                                 "operation": "difference", "places": 2}],
                  "claims": []}
        with self.assertRaises(ValueError):
            check(bad_op)
        bad_val = {"evidence": good_ev,
                   "contracts": [_co("c", "a", "b", "percentage_points", 2)],
                   "claims": [_cl("c", "a", "b", "percentage_points", "not-a-number")]}
        with self.assertRaises(ValueError):
            check(bad_val)
        with self.assertRaises(ValueError):
            check({"evidence": []})

    def test_cli_demo(self):
        code, out = _run_main(["demo"])
        self.assertEqual(code, 0)
        self.assertIsNotNone(out)
        self.assertTrue(out["ok"])

    def test_cli_check(self):
        paths = []
        try:
            with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False,
                                             encoding="utf-8") as f:
                json.dump(DEMO, f)
                p_ok = f.name
            paths.append(p_ok)
            code, out = _run_main(["check", p_ok])
            self.assertEqual(code, 0)
            self.assertTrue(out["ok"])
            bad = copy.deepcopy(DEMO)
            bad["claims"][0]["value"] = "999.00"
            with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False,
                                             encoding="utf-8") as f:
                json.dump(bad, f)
                p_bad = f.name
            paths.append(p_bad)
            code2, out2 = _run_main(["check", p_bad])
            self.assertEqual(code2, 1)
            self.assertFalse(out2["ok"])
            code3, _ = _run_main(["check", p_ok + ".missing"])
            self.assertEqual(code3, 2)
            with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False,
                                             encoding="utf-8") as f:
                f.write("{not json")
                p_mal = f.name
            paths.append(p_mal)
            code4, _ = _run_main(["check", p_mal])
            self.assertEqual(code4, 2)
            code5, _ = _run_main([])
            self.assertEqual(code5, 2)
        finally:
            for p in paths:
                try:
                    os.unlink(p)
                except OSError:
                    pass


if __name__ == "__main__":
    unittest.main()
