---
name: policyengine-paper-audit
description: |
  Run a PolicyEngine audit of an academic paper or policy document: check the paper's
  tax and benefit computations (household amounts, marginal tax rates, static cost,
  distribution and poverty effects, simulated tax inputs) against PolicyEngine US, and
  report each claim as MATCH, EXPLAINED, DISCREPANCY or PE_GAP with evidence.
  Also screens a list of papers fast (titles first, then full text) to find the ones to
  audit. Triggers: "audit this paper with PolicyEngine", "replicate the paper's numbers",
  "policy replication sprint", "which papers can PolicyEngine audit", "screen these
  papers", "check the paper's tax calculations", "does the paper's CTC/EITC/SNAP number
  hold up", "paper audit".
  NOT for: re-estimating causal effects (RCTs, diff-in-diff, regressions), non-US papers,
  or scoring a new reform from scratch (use /analyze-policy).
metadata:
  category: analysis
---

# PolicyEngine paper audit

An audit checks whether a paper's **rules-based numbers** are right. PolicyEngine recomputes
taxes, benefits, eligibility and marginal tax rates from statute. It does not re-estimate
causal effects. Every number in the report comes from a PolicyEngine run.

Load these skills first: `policyengine` (Python API), `policyengine-us` (entities, parameter
tree), and `policyengine-writing` (neutral language for the report).

## Step A: Screen a list of papers (when you start from a list)

Do not read every paper. Screen in two steps:

1. **Title triage.** Run `python scripts/triage_titles.py papers.json` on the site's JSON
   export (or any JSON list with `paper_id`, `title`, `venue`). It sends titles in batches
   to [`references/triage_prompt.md`](references/triage_prompt.md) and labels each paper
   KEEP, MAYBE or DROP. In testing it screened 1,415 titles in about 1 minute and kept 3.
2. **Full-text decision.** Get the full text of every KEEP paper (and of MAYBE papers that
   name a specific US tax or transfer program), then run the decision prompt below.

Look for an open copy in this order: the site's stored PDF, the DOI's working-paper version
(NBER, IZA, EconStor, SSRN, the author's site), then OpenAlex `locations`. If a publisher
blocks the download, record "no open copy" and move on. Do not work around the block.

## Inputs

1. The full text of the paper.
2. The inclusion decision JSON (`decision`, `claims`, `audit_plan`). If you do not have it,
   make it: fill `{{PAPER_TEXT}}` and `{{CITING_CONTEXT}}` in
   [`references/decision_prompt.md`](references/decision_prompt.md), call a Sonnet- or
   Opus-class model, and check the output with `python scripts/validate_decision.py
   output.txt`. On `INVALID`, call the model once more; if it fails again, send the paper to
   a person. In testing, Sonnet and Opus matched the gold labels on all 48 runs and Haiku on
   29 of 32 (see [`references/testing.md`](references/testing.md)).
3. Optional: the policy documents that cite the paper (from the Policy Replication database).

## Phase 0: Gate

| Decision | Action |
|---|---|
| `EXCLUDE` | Stop. Write one line: "Not auditable with PolicyEngine:" and the reason. |
| `CONDITIONAL` | Do not run PolicyEngine for blocked claims as if they were in coverage. Write the unblock report (Phase 6). If `simulation_tool` is `TAXSIM`, still run stage R (next section). If the paper's method can run on current law, you can also run a method-level replication (Phase 3, METHOD_REPLICATION) and label it as such. |
| `INCLUDE` | Continue with the `feasible_now` claims only. List the blocked claims in the report. |

Check the decision yourself before you continue. Confirm each `feasible_now` claim against
the coverage table below. The decision model can be wrong.

## Two stages: replicate, then validate

An audit has two stages. Keep them apart in the spec and in the report.

1. **Replication (stage R).** Rerun the paper with the tool that the paper used, and try to
   get the paper's own numbers. A match tells you exactly what the authors did. The decision
   JSON gives the tool in `simulation_tool`:

   | `simulation_tool` | Stage R |
   |---|---|
   | `TAXSIM` | Run NBER TAXSIM-35 through `policyengine-taxsim taxsim input.csv` (from [policyengine-taxsim](https://github.com/PolicyEngine/policyengine-taxsim)). TAXSIM-35 covers tax years from the 1960s, so **stage R runs even when the decision is `CONDITIONAL` for years**. Build the TAXSIM input CSV from the paper's households or sample. |
   | `PolicyEngine` | Pin the policyengine-us version that the paper names and rerun its code or households. |
   | `own_microsim` | Run the authors' replication package if it is public. If it is not, record "no replication package" and skip stage R. When `replication_access` is `none` (an agency model on restricted data, for example the ERS tax model on ARMS), mark the audit **validation only** in the spec and the report title before you start. |
   | `other_model`, `none`, `unclear` | Skip stage R. Record the reason. |

   Stage R can fail because the tool changed since the paper (TAXSIM has no version
   history). Record that as a possible cause, not as a paper error.
2. **Validation (stage V).** Rerun the same computation with PolicyEngine (phases 1 to 4) and
   explain each difference. For a TAXSIM paper, `policyengine-taxsim compare input.csv`
   gives both engines on the same input. A difference between TAXSIM and PolicyEngine on
   the same household is a finding about the tools, and it can change the paper's result.

   **Caution:** `compare` runs PolicyEngine for every year in the input, also for years
   before coverage, and it does not warn. Give it covered years only (federal 2018 and
   later, state 2021 and later). In testing, a 2016 household got a $303 state credit from
   PolicyEngine that did not exist in 2016, and TAXSIM and PolicyEngine matched to the cent
   for 2023. For stage R, use the `taxsim` subcommand, which runs only TAXSIM-35.

   **Caution:** the `policyengine` subcommand and the stdin mode (`policyengine-taxsim <
   input.csv`) do the opposite. They send every row before 2021 to the TAXSIM binary, and
   say so only in one log line ("routed to TAXSIM"). For a 2018–2020 stage V, their output is
   TAXSIM output. In testing, a 2019 CPS run gave a file identical to the `taxsim` output.
   For 2018–2020, call the runner from Python:
   `StitchedRunner(df, pe_min_year=2018).run()` (from
   `policyengine_taxsim.runners.stitched_runner`), or use `compare`.

An audit result does not need to be negative to be useful. Report what each stage found.

## Coverage table (policyengine-us `programs.yaml`)

Never run a policy year before the verified year. **PolicyEngine does not stop you.** For
example, federal income tax for 2016 returns the 2018 standard deduction ($12,000 instead of
$6,300 plus a $4,050 exemption), and years before 2015 raise `ParameterNotFoundError`.

| Area | Verified from |
|---|---|
| Federal income tax (EITC, CTC, AMT, deductions), payroll tax | 2018 |
| State income tax, most local income taxes | 2021 |
| SNAP, school meals, TANF, Medicaid | 2021 |
| WIC | 2018 |
| CHIP, Head Start, ACP | 2022 |
| ACA premium tax credit, Medicare, CSFP | 2024 |
| SSI (federal) | 1985 |
| Unemployment insurance | NJ, UT 2024+; PA 2025 only. Elsewhere UI is an input. |

Re-read `programs.yaml` (`verified_start_year`, `verified_years`) of the installed version
before each audit. It is in the installed package:
`python -c "import policyengine_us, pathlib; print(pathlib.Path(policyengine_us.__file__).parent / 'programs.yaml')"`.
The table above is from policyengine-us 2.2.x.

## Phase 1: Extract the audit spec

For each `feasible_now` claim, write one entry in `audit_spec.yaml`. Copy the numbers from
the paper. Do not round them.

```yaml
- id: C1
  claim: "Refundable CTC is $150 for one child and $3,500 of earnings"
  location: "p. 6, footnote 3"
  audit_type: HOUSEHOLD_RULES          # or STATIC_MICROSIM, CURRENT_LAW_UPDATE, ...
  policy: "TCJA CTC"                   # the law the paper applies
  policy_year: 2020                    # the year of the rules, not the publication year
  unit: "tax unit"                     # person, tax unit, SPM unit, household
  inputs: {earnings: 3500, children: [8], filing_status: HEAD_OF_HOUSEHOLD, state: TX}
  paper_value: 150
  paper_value_unit: "USD per year"
  tolerance: "±$1"                     # see Phase 4
```

Rules:
- **Start from the citation.** Audit the claim that the policy document uses, not only the
  paper's headline. The Policy Replication site gives each citation's quote, section and
  document: `https://policyreplications.jordanwick.com/paper/<paper_id>?format=json`
  (`citations[].context_sentence`, `section`, `org`, `date`). In testing, two audited papers were
  cited for other claims than their headline (an underreporting remark, and an estate tax
  number that PolicyEngine does not model). Mark each spec entry `cited: true` or `false`.
- **Check the version.** Search for a newer version of the paper (journal version, revised
  working paper) and for a replication package or results repository. If the numbers
  changed between the version the policy document cites and the latest version, report
  both. A policy document that uses superseded numbers is a finding in its own right.
- **Check the paper against itself.** When the paper gives a total in one table and a
  share, a count and a mean in another, compute share × count × mean and compare it with
  the total. In testing, ERR-328's Table 13 CTC totals were about half of what its Table 5
  implies, and its childless EITC total was about 1/140 of what Table 8 implies. Report such
  a gap as an internal inconsistency. It does not depend on PolicyEngine, so it holds even
  when stage R and stage V are weak.
- Find the exact law year. If the paper says "$1,400 refundable maximum", that is 2018–2020
  law, not 2022 ($1,500). Use the paper's stated rules to pin the year.
- Record the paper's income concept (AGI, earnings, cash income, SPM resources), its unit of
  analysis and its data source. Most explained differences come from these.
- When the paper models a proposal, write its provisions as parameter changes (Phase 2).
- **Missing inputs.** When the paper does not state an input that the result needs (ages,
  rent, utility costs, how earnings split between spouses), do not stop. Choose a value,
  list it under `assumed_inputs` in the spec, and test whether the result depends on it
  (run 2 or 3 values). A claim whose result depends on an assumed input can be at most
  `EXPLAINED` or a candidate `DISCREPANCY`, never a confirmed one.

## Phase 2: Map the claim to PolicyEngine

1. Find the variables. Use the amount after all limits, not the intermediate amount:

   | Paper concept | Use | Do not use |
   |---|---|---|
   | CTC received | `ctc_value` (or `refundable_ctc` + used `non_refundable_ctc`) | `ctc` (the maximum before refundability limits) |
   | EITC | `eitc` | |
   | Income tax after credits | `income_tax` (negative = net refund) | |
   | Net income | `household_net_income` | |
   | SPM poverty | `spm_unit_is_in_spm_poverty` (map to person for rates) | |
   | Marginal tax rate | `marginal_tax_rate` (person level, adult earnings +$delta) | |

   Read the variable's formula in `policyengine_us/variables/` when you are not sure what it
   contains.
2. Find the parameters. Use the `parameter-locator` agent or search
   `policyengine_us/parameters/`.
3. Build the reform dict for a proposal or for past law applied in another year. To port an
   earlier law, run the helper and **review every line it prints**:

   ```bash
   python skills/policyengine-paper-audit/scripts/law_from_year.py gov.irs.credits.ctc --from-year 2021 --to-year 2022
   ```

   The helper copies every parameter under the prefix whose value differs between the two
   years. Remove inflation-indexed amounts that the paper does not change (for example
   `refundable.individual_max` when the credit is fully refundable), and say so in the report.
4. Set every household input that the paper states: ages, earnings, **filing status**,
   state, county, rent, childcare. PolicyEngine chooses the best filing status when you leave
   it out (one adult with a child becomes `HEAD_OF_HOUSEHOLD`, not `SINGLE`).

   Where common inputs go (wrong entity raises `SituationParsingError`):

   | Input | Entity | Period |
   |---|---|---|
   | `age`, `employment_income`, `self_employment_income`, `rent` | person | year |
   | `filing_status` | tax unit | year |
   | `heating_cooling_expense`, `childcare_expenses` | SPM unit | year |
   | `state_code`, `county_fips` | household | year |

   Check any other input with `grep -n "entity\|definition_period"` on its variable file.
5. **The amount the paper reports may not match one variable.** When the paper's number
   could be several concepts (total credit, refundable part, maximum), compute each
   candidate variable, report all of them, and say which one the paper's number matches.

## Phase 3: Run

### Which API

| Policy year | Household API | Notes |
|---|---|---|
| 2022 and later | `pe.us.calculate_household(...)` | Pass `household={"state_code": ..., "county_fips": "48201"}`. The county FIPS is required for SPM. |
| 2018–2021 | `policyengine_us.Simulation(situation=...)` | `calculate_household` raises `SPM_YEAR_UNAVAILABLE` before 2022. Use the model package installed with `policyengine[us]`, and record its version. |

Record `policyengine` and `policyengine-us` versions in the report
(`importlib.metadata.version(...)`).

### HOUSEHOLD_RULES

<!-- verify -->
```python
from policyengine_us import Simulation
from policyengine_core.reforms import Reform

Y = 2020  # TCJA CTC with a $1,400 refundable cap: 2018-2020 law


def run(earnings, reform_dict=None):
    sit = {
        "people": {"p": {"age": {Y: 30}, "employment_income": {Y: earnings}},
                   "c": {"age": {Y: 8}}},
        # Set the filing status the paper states; do not let the model choose it.
        "tax_units": {"t": {"members": ["p", "c"], "filing_status": {Y: "HEAD_OF_HOUSEHOLD"}}},
        "households": {"h": {"members": ["p", "c"], "state_code": {Y: "TX"}}},
    }
    reform = Reform.from_dict(
        {k: {f"{Y}-01-01.{Y}-12-31": v} for k, v in reform_dict.items()}, country_id="us"
    ) if reform_dict else None
    return Simulation(situation=sit, reform=reform)


# Corinth et al. (2021), fn 3: one child, $3,500 of earnings -> refundable CTC of $150.
assert float(run(3_500).calculate("refundable_ctc", Y)[0]) == 150
# `ctc` is the maximum before the refundability limit; `ctc_value` is the credit received.
zero = run(0)
assert float(zero.calculate("ctc", Y)[0]) == 2_000
assert float(zero.calculate("ctc_value", Y)[0]) == 0
# A reform: full refundability gives the zero earner the whole $2,000.
full = run(0, {"gov.irs.credits.ctc.refundable.fully_refundable": True})
assert float(full.calculate("ctc_value", Y)[0]) == 2_000
```

For 2022 and later, the `pe.us.calculate_household` form in the `policyengine` skill is
shorter. For a schedule (a marginal-rate or benefit curve), use `axes` and compare at the
paper's exact earnings points.

The two APIs take reforms in different forms. `pe.us.calculate_household(reform=...)` takes
a flat dict `{path: value}`. `policyengine_us.Simulation` needs
`Reform.from_dict({path: {"YYYY-01-01.YYYY-12-31": value}}, country_id="us")`, as above.

**Monthly programs and fiscal years.** `snap` (and other monthly variables) has a monthly
period. A yearly call sums the 12 calendar months. When the paper reports a fiscal year
(SNAP FY2024 = October 2023 to September 2024), sum the months yourself:

Caution: give every input (including `state_code`) for **both** calendar years that the
fiscal year touches. A month in a year with no inputs silently returns $0 (in testing, an
input set only for 2024 gave $2,835 for FY2024 instead of $3,780).

```python
months = [f"{y}-{m:02d}" for y, m in [(2023, m) for m in range(10, 13)] + [(2024, m) for m in range(1, 10)]]
snap_fy2024 = sum(float(sim.calculate("snap", m)[0]) for m in months)
```

**State law that changed in structure** (for example a graduated tax that became a flat
tax). Use the comparison the paper states: either the prior year's law in the prior year, or
the prior structure applied in the current year (toggle the structural parameter, such as
`gov.states.ga.tax.income.main.flat_applies`). These can give results with opposite signs.
If the paper does not say which, run both and report both.

### STATIC_MICROSIM

Use the managed microsimulation (see the `policyengine` skill). Compute baseline and reform
in the same run, and report the change.

```python
import policyengine as pe
Y = 2024  # earliest data year; see the first bullet below
base = pe.us.managed_microsimulation()
ref = pe.us.managed_microsimulation(reform=reform_dict)
child = base.calc("age", period=Y) < 18
pov_b = base.calc("spm_unit_is_in_spm_poverty", period=Y, map_to="person")[child].mean()
```

- The certified dataset starts in 2024 (`ensure_datasets` default years 2024–2028). A
  `period` before 2024 fails (in testing, 2022 raised `SPMInputError: County selection has
  no county FIPS input`). For a 2018–2023 claim, port the rules into 2024 with
  `law_from_year.py`, run them in 2024, and label the result "rules of year X on the 2024
  population". That is a data-year difference, not a paper error.
- Never scale or extrapolate one run to stand for another scenario (see `policyengine`
  skill). Run each scenario.
- Microsimulation uses tens of GB of RAM. Run one pipeline at a time. In testing, one year of
  baseline plus reform took 19 minutes and 35 GB on a 128 GB machine.
- PolicyEngine always runs on its own dataset (default `populace_us_2024`), never on the
  paper's. A paper built on another dataset (ACS, SIPP, PSID, IRS tax microdata) can differ
  in levels for that reason alone. Record the paper's dataset in the spec and compare
  changes first.
- Compare changes as well as levels. A different data year moves the baseline level (for
  example child SPM poverty 15.8% in the 2024 data against 13.7% in a paper using older
  data), while the change from the policy can still match (−4.8 pp against −4.6 pp).

### CURRENT_LAW_UPDATE

Run the paper's households or population under current law for the current year. Report the
paper's value, the current-law value and the policy documents that still use the paper's
value. This audit does not claim the paper was wrong. It shows the value is out of date.

### BEHAVIORAL_SENSITIVITY

1. Reproduce the static part first (STATIC_MICROSIM or HOUSEHOLD_RULES).
2. PolicyEngine has intensive-margin labor responses only. All of these are 0 by default,
   so a default run has no behavioral response:
   - `gov.simulation.labor_supply_responses.elasticities.income`
   - `gov.simulation.labor_supply_responses.elasticities.substitution.all` (overrides the
     per-decile values when set), or
     `...substitution.by_position_and_decile.{primary,secondary}.{1..10}`
   - `gov.simulation.capital_gains_responses.elasticity`

   Run the paper's elasticities and at least one alternative set, and report each run.
3. It has **no participation (extensive-margin) response**. For a paper whose headline is
   "N people stop working", audit the static input to that estimate (for example the change
   in the return to work) and say that the participation step is out of scope.

### COMPUTED_INPUT_CHECK

Recompute the paper's simulated variable (simulated instrument, TAXSIM rate, imputed EITC)
for the cells the paper describes, in covered years only. Compare means by year or by cell
with the paper's table. Out-of-coverage years go to the unblock report.

### METHOD_REPLICATION (CONDITIONAL papers)

Use this when the paper's years are out of coverage, but its method is a computation on
taxes and transfers that PolicyEngine can run (a progressivity index, an average or
marginal tax rate by decile, a share of income paid in tax).

1. Copy the paper's estimator and sample rules exactly (age limits, earnings floor, income
   definition, weights, dropped observations).
2. Run them on the default dataset under current law. Label every number "<law year> rules
   on the <data year> population".
3. Compare with the paper. Classify a close value as `MATCH` only with the label above, and
   explain that law, data and income concept all differ, so a match does not confirm the
   paper's own computation. Explain each large difference with a one-household check (for
   example a state credit that did not exist in the paper's year).
4. Report each component the paper includes that PolicyEngine does not model (sales,
   property, excise or corporate taxes) as `PE_GAP` (out of scope).

Example (2025 run): Fleck, Heathcote, Storesletten & Violante (2025), HSV progressivity τ.
Paper (2015/2016): federal income tax 0.104, federal after transfers 0.198, state income
tax 0.013. PolicyEngine (2024 rules, `populace_us_2024`): 0.105, 0.189, 0.017. The run
took 3 minutes and 13 GB. The larger state value comes from refundable state credits added
after 2016 (Colorado's Family Affordability Tax Credit, for example).

## Phase 4: Compare and classify

Tolerances, unless the paper reports less precision:
- Household amounts: ±$1 (or the paper's rounding). For SNAP and other benefits that
  depend on expenses the paper does not state, use the range from the assumed-input test.
- Rates and shares: ±0.5 percentage points.
- Aggregate cost: ±10%. Poverty rates: ±1 percentage point.

Classify each claim:

| Status | Meaning |
|---|---|
| `MATCH` | Within tolerance. |
| `EXPLAINED` | Outside tolerance, and a documented difference explains it: law year, data year, dataset (for example ACS, SIPP, PSID or IRS tax microdata against PolicyEngine's `populace_us_2024`), income concept, unit of analysis, take-up assumption, or a rule that the paper states differently on purpose. Name the difference. |
| `DISCREPANCY` | Outside tolerance, and no documented difference explains it. A candidate paper error. |
| `PE_GAP` | PolicyEngine is missing or wrong on the rule. File it as a model issue, not a paper finding. |

**Population test.** When PolicyEngine has no exact proxy for the paper's population (for
example farm households, small-business owners or a program's caseload), a population
difference can absorb almost any gap. Before you write `EXPLAINED` for a population reason:
1. Define 2 or 3 proxy groups (for example any nonzero Schedule F income, Schedule F income of
   at least $10,000, and Schedule F income of at least 25% of total income).
2. Rerun every claim on each group, and report the group's size, mean income and the share
   above $200,000 AGI next to the paper's values.
3. Write `EXPLAINED` for population only when the gap moves with the group in a way that
   the group profile explains. A gap that stays the same in all groups is not a population
   difference: check one household by hand (for example a rates reform on a joint couple
   with and without children).
4. A total that matches only because a larger population offsets a smaller mean is
   `EXPLAINED`, not `MATCH`. Report both parts.

**Before you write `DISCREPANCY`, do all of these:**
1. Reproduce the difference in a small, separate script with one household.
2. Check your own test inputs (filing status, ages, year, the reform dict). Most first-run
   differences in testing this skill were errors in the test, not in the paper or the model.
3. Read the statute or the IRS/agency table for that year, and cite the section. Decide
   whether the paper or PolicyEngine follows it. Use primary sources: the IRS Revenue
   Procedure for that year's inflation adjustments (for example Rev. Proc. 2023-34 for 2024),
   IRS Publication 596 (EITC) and 972/Schedule 8812 instructions (CTC), USDA FNS COLA memos
   (SNAP), and the state's income-tax instruction booklet for that year. The `reference`
   field of each PolicyEngine parameter YAML links to its source. Search summaries are not
   enough.
4. Check `ctc` against `ctc_value`-type traps: are you comparing the same concept?

Only a difference that survives all four steps is a `DISCREPANCY`. If PolicyEngine is the
one that differs from the statute, it is a `PE_GAP`.

## Phase 5: Report

Write a **replication package**: one folder per paper that lets another person rerun the
audit. It holds `audit_spec.yaml`, the scripts and input CSVs, `audit_report.md`,
`audit_results.json`, and a `versions.txt` with the tool versions (policyengine,
policyengine-us, policyengine-taxsim, dataset bundle id) and the run date. In the report,
give stage R and stage V results in separate columns.

```markdown
# PolicyEngine audit: <paper title> (<authors>, <year>)

Decision: INCLUDE · Audit types: HOUSEHOLD_RULES, STATIC_MICROSIM
PolicyEngine: policyengine 6.20.3, policyengine-us 2.2.2, dataset <bundle id, or "none (household only)">
Cited by: <policy documents, from the Policy Replication database>

## Assumed inputs
<every input the paper did not state, the value used, and whether results depend on it>

## Summary
<2-4 sentences: how many claims, how many MATCH / EXPLAINED / DISCREPANCY / PE_GAP.>

## Claims
| ID | Claim (location) | Paper | Stage R (paper's tool) | Stage V (PolicyEngine) | Status | Note |
|---|---|---|---|---|---|---|

## Differences explained
<one paragraph per EXPLAINED or DISCREPANCY claim, with the statute citation>

## Not audited
<blocked and not_auditable claims, with the reason>

## Reproduce
<commands and the reform dict>
```

Follow `policyengine-writing`: neutral language, no advocacy, no claim that a policy is good
or bad. Say "the paper reports X; PolicyEngine computes Y under <law, year>", not "the
paper is wrong".

## Phase 6: Unblock report (CONDITIONAL claims)

For each blocked claim, write: the program, the years needed, the parameters or variables
that are missing, and a size estimate (number of parameter files to backdate). Do not
backdate parameters inside an audit. Model work goes to a policyengine-us issue or PR.

## Checklist

- [ ] Inclusion decision checked against the coverage table
- [ ] Newer paper versions and results repository checked
- [ ] Stage R run with the paper's own tool, or the reason it was skipped recorded
- [ ] Replication package folder complete, with `versions.txt`
- [ ] Every policy year is on or after the verified year
- [ ] Filing status and all stated inputs set explicitly
- [ ] Unstated inputs listed as assumed, with a sensitivity check
- [ ] Monthly programs summed over the paper's period (fiscal or calendar year)
- [ ] Variables are post-limit amounts (`ctc_value`, not `ctc`)
- [ ] Ported-law reform dict reviewed line by line
- [ ] Every number in the report comes from a model run
- [ ] Each DISCREPANCY passed the four checks
- [ ] Paper totals checked against its own shares, counts and means
- [ ] Population-based EXPLAINED claims tested on 2 or 3 proxy groups
- [ ] Versions and dataset recorded
