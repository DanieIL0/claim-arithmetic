from copy import deepcopy
from decimal import Decimal, localcontext
import unittest

from claim_arithmetic import DEMO, check


class ReferenceTests(unittest.TestCase):
    def test_decimal_grid(self):
        # Denominators divide 100, so all percentage-point differences are exact.
        for a in range(11):
            for b in range(11):
                d = deepcopy(DEMO)
                d["contracts"] = d["contracts"][:1]
                d["claims"] = d["claims"][:1]
                for row, count in zip(d["evidence"], (a, b)):
                    row.update(numerator=count, denominator=10)
                d["claims"][0]["value"] = str((Decimal(b) - Decimal(a)) * 10)
                self.assertTrue(check(d)["ok"])

    def test_decimal_precision_independent(self):
        d = deepcopy(DEMO)
        d["evidence"][1]["numerator"] = 93
        d["claims"][0]["value"] = "13"
        d["claims"][1]["value"] = "16.25"
        with localcontext() as ctx:
            ctx.prec = 1
            self.assertTrue(check(d)["ok"])

    def test_empty_contracts_or_unbounded_precision(self):
        with self.assertRaises(ValueError):
            check({"claims": [], "evidence": [], "contracts": []})
        d = deepcopy(DEMO)
        d["contracts"][0]["places"] = 9999999
        with self.assertRaises(ValueError):
            check(d)
