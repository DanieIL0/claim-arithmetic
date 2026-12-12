# Claim Arithmetic

**80% to 84% is a gain of four percentage points. A five percent relative gain is also correct.**

Recalculate model comparison claims against approved evidence IDs, evaluation splits and units. Everything runs locally on Python 3.10+ with no runtime dependencies.

## Try it in a clone

```sh
python -m claim_arithmetic demo
python -m claim_arithmetic example
python -m claim_arithmetic check examples/case.json
```

The demo prints a worked result. The example command prints a complete input. A check returns 0 when clear, 1 for findings, and 2 for invalid input. Read the JSON output before acting.

## What the checker verifies

| Submitted change | Correct result | Decision |
|---|---:|---|
| +4 percentage points | (84/100 − 80/100) × 100 | Accept |
| +5% relative | (84/100 − 80/100) ÷ (80/100) × 100 | Accept |
| +5 percentage points | 4 | Flag the value |
| +4 points from an unapproved experiment | Different run ID | Flag the comparison |

The demo returns two accepted calculations. The example file deliberately mixes the units and returns 1. Try correcting the first claim to `"4.00"`.

## Keep three inputs distinct

1. **Evidence.** Supply rows with unique `id`, `split`, `metric`, `unit` and integer counts. The numerator must be between zero and its positive denominator.
2. **Contracts.** Before asking a model to write anything, choose the authorised `before` and `after` row IDs, expected split, metric, unit, operation and decimal places. Use `percentage_points` or `relative_percent`. The first operates on the difference in proportions, the second divides by the baseline first.
3. **Claims.** A writer supplies a contract ID, proposed before and after IDs, operation and a decimal string. Use the [example structure](examples/case.json). Keep trusted fields in your application and inject only the proposed claims from the writer.

Each calculation reports the original fractions, exact result and rounded expectation. Rounding uses nearest with ties away from zero at 0–18 places. A relative change from zero has no defined value. Missing evidence and malformed data are input errors. An omitted claim, a wrong run, an incompatible scope and a wrong operation have separate findings.

## Use it in your workflow

```python
from claim_arithmetic import DEMO, check

result = check(DEMO)
print(result["ok"], result["findings"])
```

Install from the repository with `python -m pip install .` for the `claim-arithmetic` command. In Codex, open this repository and ask `$claim-arithmetic` to explain the [case](examples/case.json). To use it elsewhere, install the CLI and copy the [skill folder](.agents/skills/claim-arithmetic) into that project's `.agents/skills/` directory. Keep real reports local, as identifiers can be sensitive.

### Trust boundary

This checks structured claims. It cannot verify free text, prove the underlying experiments were valid, establish that samples were paired, or detect a writer who controls both the reference evidence and the claim. Use a trusted, versioned source for the contracts and counts. A matching split label alone cannot establish independence.

[SciProof](https://github.com/marketplace/actions/sciproof-verify) checks individual data claims. This tool focuses on the relationship between two authorised runs, their denominators and the requested change calculation.

## Verification

Run `python -m unittest discover -s tests -v`. The tests use synthetic fixtures and require no external services.

Developed with AI assistance. MIT licensed. The initial Git author date is a selected portfolio date. The commit and first publication are from December 2026.
