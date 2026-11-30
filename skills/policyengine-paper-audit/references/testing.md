# Test record

Tests for this skill and its decision prompt. The test harness, gold labels, paper
texts and raw outputs were kept outside this repository (the papers are not
redistributable); the results are recorded here.

All tests ran on 2026-11-24 with policyengine 6.20.3 and policyengine-us 2.2.2.

## 1. Inclusion decision prompt

**Test set.** 12 real papers (full text from NBER, the authors' sites or PMC) and 4 short
synthetic documents for branches the real papers do not cover. Gold labels were written
before the first run . Citing context came from
the Policy Replication database.

| Paper | Gold | Why |
|---|---|---|
| Corinth, Meyer, Stadnicki & Wu 2021 (CTC expansion) | INCLUDE | Static poverty and cost of the 2021 CTC are rules-based and covered |
| Goldin & Michelmore 2020 (Who benefits from the CTC) | INCLUDE | Static CTC distribution, 2019–2021 law |
| Kotlikoff & Rapson 2006 (marginal taxes) | CONDITIONAL | 2005 law; policy use is the lifetime saving rate, which PolicyEngine cannot run |
| Ganong, Noel & Vavra 2020 (UI replacement rates) | CONDITIONAL | State UI in 2020 is not modeled |
| Dahl & Lochner 2012 (EITC and child achievement) | CONDITIONAL | Simulated EITC instrument, 1986–2000 |
| Hoynes & Patel 2015 (EITC and income distribution) | CONDITIONAL | Simulated EITC, 1984–2013 |
| Gray et al. 2021 (SNAP work requirements) | EXCLUDE | Causal participation effect |
| Finkelstein et al. 2012 (Oregon experiment) | EXCLUDE | RCT health and utilization effects |
| Cengiz et al. 2019 (minimum wage) | EXCLUDE | Causal employment effect |
| Romer & Romer 2010 (macro effects of taxes) | EXCLUDE | Macro time series |
| Saez, Slemrod & Giertz 2012 (ETI review) | EXCLUDE | Review of elasticities |
| Pope et al. 2002 (air pollution mortality) | EXCLUDE | Epidemiology |
| Synthetic: Georgia 2024 household brief | INCLUDE | Household amounts under covered law |
| Synthetic: UK Universal Credit note | EXCLUDE | Non-US |
| Synthetic: TAXSIM instrument, 2019–2023 | INCLUDE | Computed input in covered years |
| Synthetic: 2015 marginal-rate schedule used by a 2025 report | INCLUDE | Current-law update with evidence of current use |

**Results by prompt version.** "Accepted" means the decision is the gold label or an
accepted alternative. "Schema clean" means `scripts/validate_decision.py` found no inconsistency.

| Version | Model | Runs | Accepted | Exact | Schema clean | Change made after the run |
|---|---|---|---|---|---|---|
| v1 | Sonnet | 12 | 11 | 10 | 11 | Review-paper rule; extensive-margin rule; citing context |
| v2 | Sonnet | 36 (3 per paper) | 36 | 33 | 36 | Kotlikoff gold label changed (the model's reasoning was right) |
| v2 | Sonnet, no citing context | 12 | 12 | 11 | 12 | — |
| v2 | Haiku | 12 | 10 | 9 | 11 | Year comparison rule; proposals in scope |
| v3 | Sonnet | 32 (16 × 2) | 32 | 32 | 31 | Non-US gate; decision–claims consistency rule |
| v3 | Haiku | 32 | 30 | 28 | 29 | Parser takes the first JSON object |
| **v4 (final)** | **Sonnet** | **32** | **32** | **32** | **32** | — |
| **v4 (final)** | **Opus** | **16** | **16** | **16** | **16** | — |
| v4 (final) | Haiku | 32 | 29 | 27 | 29 | — |

**Conclusion.** Use Sonnet or Opus as the decision model. Haiku makes about 1 error in 10.
The validator catches 2 of its 3 v4 errors (inconsistent outputs), so a retry helps, but
one consistent wrong answer (Dahl & Lochner as EXCLUDE) gets through.

**Limits.** 16 documents is a small set. Synthetic documents test rule branches, not real
paper prose. The gold labels are one reviewer's judgment.

## 2. Audit skill

### 2a. Household rules (Corinth et al. 2021)

| Claim (location) | Paper | PolicyEngine | Status |
|---|---|---|---|
| Refundable CTC, 1 child, $3,500 earnings (fn 3) | $150 | $150 | MATCH |
| Refundable CTC cap per child (p. 6) | $1,400 | $1,400 | MATCH |
| Child allowance, zero earnings, ages 3/10/17 (p. 7) | $9,600 | $9,600 | MATCH |
| Phase-out starts above $75,000 single (p. 7) | yes | yes | MATCH |
| Phase-out starts above $112,500 head of household | yes | yes | MATCH |
| Phase-out starts above $150,000 joint | yes | yes | MATCH |
| Fall in return to work per child at $40,000 (p. 8) | $2,000 | $2,000 | MATCH |

Two first-run differences came from errors in the test (filing status not set, then not
passed). Both were found by reproducing the difference with one household. This is now
Phase 4 step 2 of SKILL.md.

### 2b. Static microsimulation (Corinth et al. 2021)

ARPA CTC rules ported into 2024 with `law_from_year.py`; baseline is current law.

| Claim | Paper | PolicyEngine (2024 population) | Status |
|---|---|---|---|
| Added CTC cost | +$101.3B | +$96.4B | MATCH (−4.8%, within ±10%) |
| Child SPM poverty, change | −4.6 pp (13.7% → 9.1%) | −4.8 pp (15.8% → 11.0%) | MATCH on the change |
| Child SPM poverty, level | 13.7% | 15.8% | EXPLAINED (data year and SPM thresholds) |

Run time: 19 minutes and 35 GB RAM for one year. The same run with `period=2022` failed in
28 seconds with `SPMInputError` (no county FIPS before the 2024 data year), which confirms
the skill's rule to port older rules into 2024.

### 2c. End-to-end agent test (synthetic Georgia brief)

A fresh Sonnet agent followed this skill with no other help. It found the two errors that
were put in the brief on purpose (EITC maximum shown as the received EITC; CTC refundable
cap shown as the total CTC). It flagged the other unverified numbers as candidate
discrepancies only, because the brief has no input tables. It reported 14 points where the
skill was unclear. All were fixed: missing-input rule, input entity table, monthly SNAP and
fiscal-year recipe, ambiguous-concept rule, state structural-change rule, primary sources,
template fields and checklist items.

### 2d. Facts in the skill that were checked by running code

- Federal tax for 2016 silently uses 2018 values; before 2015 it raises `ParameterNotFoundError`.
- `pe.us.calculate_household` raises `SPM_YEAR_UNAVAILABLE` for 2018–2021 and needs `county_fips`.
- `ctc` is the pre-limit amount; `ctc_value` is the credit received (checked by hand for 2018, 2020, 2021, 2022, 2026).
- An unset filing status becomes `HEAD_OF_HOUSEHOLD` for one adult with a child.
- All labor-supply and capital-gains elasticities are 0 by default; there is no extensive-margin response.
- A fiscal-year SNAP sum returns $0 for months in a year without inputs.
