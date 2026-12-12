"""Independent verification of numeric model comparison statements.

Schema:
  evidence: [{id, split, metric, unit, numerator, denominator}]
  contracts: [{id, before, after, split, metric, unit, operation, places}]
  claims: [{contract, before, after, operation, value}]

Math uses exact Fraction counts.
Rounding: half away from zero to `places` (ties away from zero).
Ops:
  percentage_points = (after - before) * 100
  relative_percent = (after - before) / before * 100 (undefined if before == 0)
"""

from __future__ import annotations

from decimal import Decimal, InvalidOperation
from fractions import Fraction

OPS = ("percentage_points", "relative_percent")

DEMO = {
    "evidence": [
        {"id": "run_a", "split": "test", "metric": "accuracy", "unit": "fraction",
         "numerator": 80, "denominator": 100},
        {"id": "run_b", "split": "test", "metric": "accuracy", "unit": "fraction",
         "numerator": 84, "denominator": 100},
    ],
    "contracts": [
        {"id": "c_pp", "before": "run_a", "after": "run_b", "split": "test",
         "metric": "accuracy", "unit": "fraction", "operation": "percentage_points",
         "places": 2},
        {"id": "c_rel", "before": "run_a", "after": "run_b", "split": "test",
         "metric": "accuracy", "unit": "fraction", "operation": "relative_percent",
         "places": 2},
    ],
    "claims": [
        {"contract": "c_pp", "before": "run_a", "after": "run_b",
         "operation": "percentage_points", "value": "4.00"},
        {"contract": "c_rel", "before": "run_a", "after": "run_b",
         "operation": "relative_percent", "value": "5.00"},
    ],
}


def _is_int(x):
    return isinstance(x, int) and not isinstance(x, bool)


def _round_frac(frac, places):
    """Round Fraction to `places` decimals, ties away from zero."""
    scale = 10 ** places
    q = frac * scale
    n, d = q.numerator, q.denominator
    if n >= 0:
        r = (2 * n + d) // (2 * d)
    else:
        r = -((2 * (-n) + d) // (2 * d))
    # Construct the decimal tuple directly so caller precision cannot round it.
    digits = Decimal(abs(r)).as_tuple().digits
    return Decimal((int(r < 0), digits, -places))


def _parse_value(s):
    try:
        d = Decimal(s.strip())
    except (InvalidOperation, ValueError, AttributeError) as e:
        raise ValueError(f"invalid_value: {s!r}") from e
    if not d.is_finite():
        raise ValueError(f"invalid_value: {s!r}")
    return d


def check(data):
    """Verify claims against evidence via contracts.

    Returns {"ok": bool, "findings": [...]}.
    Raises ValueError on malformed/invalid data.
    Findings reasons are machine-readable strings.
    """
    if not isinstance(data, dict):
        raise ValueError("invalid: data must be object")
    for k in ("evidence", "contracts", "claims"):
        if k not in data:
            raise ValueError(f"missing_key: {k}")
        if not isinstance(data[k], list):
            raise ValueError(f"invalid: {k} must be list")
    ev_list = data["evidence"]
    co_list = data["contracts"]
    cl_list = data["claims"]

    ev_by_id = {}
    for i, e in enumerate(ev_list):
        if not isinstance(e, dict):
            raise ValueError(f"invalid: evidence[{i}] must be object")
        for f in ("id", "split", "metric", "unit", "numerator", "denominator"):
            if f not in e:
                raise ValueError(f"missing_key: evidence[{i}].{f}")
        eid = e["id"]
        if not isinstance(eid, str) or not eid:
            raise ValueError(f"invalid: evidence[{i}].id")
        for f in ("split", "metric", "unit"):
            if not isinstance(e[f], str) or not e[f].strip():
                raise ValueError(f"invalid: evidence[{i}].{f}")
        num, den = e["numerator"], e["denominator"]
        if not _is_int(num) or not _is_int(den):
            raise ValueError(f"invalid_count: evidence[{i}] counts must be integers")
        if den <= 0:
            raise ValueError(f"invalid_count: evidence[{i}] denominator must be positive")
        if num < 0 or num > den:
            raise ValueError(f"invalid_count: evidence[{i}] require 0<=numerator<=denominator")
        if eid in ev_by_id:
            raise ValueError(f"duplicate_evidence: {eid}")
        ev_by_id[eid] = e

    if not co_list:
        raise ValueError("at least one approved comparison is required")
    co_by_id = {}
    for i, c in enumerate(co_list):
        if not isinstance(c, dict):
            raise ValueError(f"invalid: contracts[{i}] must be object")
        for f in ("id", "before", "after", "split", "metric", "unit", "operation", "places"):
            if f not in c:
                raise ValueError(f"missing_key: contracts[{i}].{f}")
        cid, before, after = c["id"], c["before"], c["after"]
        if not isinstance(cid, str) or not cid:
            raise ValueError(f"invalid: contracts[{i}].id")
        if not isinstance(before, str) or not before:
            raise ValueError(f"invalid: contracts[{i}].before")
        if not isinstance(after, str) or not after:
            raise ValueError(f"invalid: contracts[{i}].after")
        for f in ("split", "metric", "unit"):
            if not isinstance(c[f], str) or not c[f].strip():
                raise ValueError(f"invalid: contracts[{i}].{f}")
        if c["operation"] not in OPS:
            raise ValueError(f"unsupported_operation: {c['operation']!r}")
        if not _is_int(c["places"]) or not 0 <= c["places"] <= 18:
            raise ValueError(f"invalid: contracts[{i}].places must be an integer from 0 to 18")
        if cid in co_by_id:
            raise ValueError(f"duplicate_contract: {cid}")
        if before not in ev_by_id:
            raise ValueError(f"missing_evidence: {before}")
        if after not in ev_by_id:
            raise ValueError(f"missing_evidence: {after}")
        co_by_id[cid] = c

    seen = set()
    for i, cl in enumerate(cl_list):
        if not isinstance(cl, dict):
            raise ValueError(f"invalid: claims[{i}] must be object")
        for f in ("contract", "before", "after", "operation", "value"):
            if f not in cl:
                raise ValueError(f"missing_key: claims[{i}].{f}")
        cc = cl["contract"]
        b = cl["before"]
        a = cl["after"]
        op = cl["operation"]
        val = cl["value"]
        if not isinstance(cc, str) or not cc:
            raise ValueError(f"invalid: claims[{i}].contract")
        if not isinstance(b, str) or not isinstance(a, str):
            raise ValueError(f"invalid: claims[{i}] before/after must be strings")
        if op not in OPS:
            raise ValueError(f"unsupported_operation: {op!r}")
        if not isinstance(val, str) or not val.strip():
            raise ValueError(f"invalid_value: claims[{i}].value")
        _parse_value(val)
        if cc not in co_by_id:
            raise ValueError(f"unknown_contract: {cc}")
        key = (cc, b, a, op, val.strip())
        if key in seen:
            raise ValueError(f"duplicate_claim: {key}")
        seen.add(key)

    by_contract = {}
    for idx, cl in enumerate(cl_list):
        by_contract.setdefault(cl["contract"], []).append((idx, cl))

    findings = []
    calculations = []
    for cid, c in co_by_id.items():
        if cid not in by_contract:
            findings.append({"contract": cid, "reason": "missing_claim"})
            continue
        bev = ev_by_id[c["before"]]
        aev = ev_by_id[c["after"]]
        bad = [f for f in ("split", "metric", "unit") if bev[f] != c[f] or aev[f] != c[f]]
        if bad:
            findings.append({"contract": cid, "reason": "scope_mismatch", "fields": bad})
            continue
        before_frac = Fraction(bev["numerator"], bev["denominator"])
        after_frac = Fraction(aev["numerator"], aev["denominator"])
        diff = after_frac - before_frac
        zero_base = c["operation"] == "relative_percent" and before_frac == 0
        if zero_base:
            findings.append({"contract": cid, "reason": "zero_baseline",
                             "operation": "relative_percent"})
        for idx, cl in by_contract[cid]:
            if cl["before"] != c["before"] or cl["after"] != c["after"]:
                findings.append({"contract": cid, "claim": idx, "reason": "run_mismatch",
                                 "expected_before": c["before"], "expected_after": c["after"],
                                 "actual_before": cl["before"], "actual_after": cl["after"]})
                continue
            if cl["operation"] != c["operation"]:
                findings.append({"contract": cid, "claim": idx, "reason": "operation_mismatch",
                                 "expected": c["operation"], "actual": cl["operation"]})
                continue
            if zero_base:
                continue
            if c["operation"] == "percentage_points":
                target = diff * 100
            else:
                target = diff / before_frac * 100
            expected = _round_frac(target, c["places"])
            calculations.append({"contract": cid, "before": str(before_frac),
                                 "after": str(after_frac), "operation": c["operation"],
                                 "exact": str(target), "expected": str(expected)})
            claimed = _parse_value(cl["value"])
            if claimed != expected:
                findings.append({"contract": cid, "claim": idx, "reason": "value_mismatch",
                                 "expected": str(expected), "actual": cl["value"],
                                 "places": c["places"], "operation": c["operation"]})
    return {"ok": not findings, "findings": findings, "calculations": calculations}
