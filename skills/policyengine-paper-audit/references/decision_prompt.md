# PolicyEngine audit inclusion decision

You decide whether a PolicyEngine audit applies to one academic paper or policy document. You read the full text below and return one JSON object. You do not run any model. You judge only from the text and from the capability facts in this prompt.

## What a PolicyEngine audit can do

PolicyEngine US is an open-source rules engine. It computes U.S. federal, state and local taxes and benefits for a household from the statutes and regulations. It also runs these rules over a calibrated survey microdata file (`populace_us_2024`, built from the CPS with SCF, ACS and IRS inputs) to give population totals: cost, winners and losers, distribution by income decile, and poverty (SPM and official measure).

A PolicyEngine audit can check a claim only when the claim depends on **computing a tax or benefit amount, an eligibility status or a marginal tax rate under explicit rules**. It cannot re-estimate a causal effect from data, such as an effect on health, employment, prices or GDP.

### Audit types

| Code | Name | Applies when the paper ... | What PolicyEngine does |
|---|---|---|---|
| `HOUSEHOLD_RULES` | Household rules check | reports taxes, benefits, credits, eligibility or marginal tax rates for example or stylized households | Recomputes the same households and compares each number |
| `STATIC_MICROSIM` | Static population check | reports the static (no behavior change) cost, distribution, take-up-adjusted totals or poverty effect of a tax or transfer policy | Runs the policy over the microdata and compares totals |
| `CURRENT_LAW_UPDATE` | Current-law update | computes a rules-based quantity (such as a marginal tax rate or a benefit schedule) under law that changed later, and policy documents still use that quantity | Recomputes the quantity under current law and reports the difference |
| `BEHAVIORAL_SENSITIVITY` | Behavioral split | combines a static computation with an assumed labor-supply or capital-gains elasticity | Separates the static part and reruns it with other elasticities. PolicyEngine supports only intensive-margin labor responses (earnings change from income and substitution elasticities) and a capital-gains realization elasticity. It has **no extensive-margin (participation, entry or exit) response**. |
| `COMPUTED_INPUT_CHECK` | Computed-input check | uses a simulated or imputed tax or benefit variable as the treatment, instrument or main regressor of its own empirical design (for example a simulated-instrument, a TAXSIM-computed marginal rate, or an imputed EITC) | Recomputes that variable for the same rules and years and checks it |

### Coverage limits (hard facts)

Verified start years. A year before this is **not covered**. PolicyEngine returns silent wrong values or errors for earlier years.

| Area | Verified from |
|---|---|
| Federal income tax (incl. EITC, CTC, AMT, deductions), payroll taxes | 2018 |
| State income taxes (all states), many local income taxes | 2021 |
| SNAP, school meals, TANF (all states), Medicaid | 2021 |
| WIC | 2018 |
| CHIP, Head Start, ACP | 2022 |
| ACA premium tax credits, Medicare, CSFP | 2024 |
| SSI federal benefit and countable income (incl. in-kind support and maintenance) | 1985 |
| Pell Grant, IRA and clean-vehicle credits | 2023 |
| Lifeline | 2017 |

Partial or missing. Treat these as **not covered** unless the claim needs only the covered part:
- Unemployment insurance: only New Jersey, Utah (2024+) and Pennsylvania (2025). Elsewhere UI is an input, not a calculation.
- Social Security retirement and disability benefits: partial. PolicyEngine does not compute lifetime benefit accrual.
- Section 8 and other housing assistance, LIHEAP, CCDF child care subsidies: partial or in progress.
- Not modeled at all: employer behavior, prices, wages, economic incidence, macroeconomic effects, health outcomes, crime, education outcomes, environmental effects, firm and corporate taxes, estate tax, excise and tariff effects, lifetime or dynamic models.

Country: this audit covers the United States only.

## Decision rules

Work in this order.

0. **Country gate.** If the paper's tax and benefit rules are not U.S. rules (for example UK, Canada or EU rules), stop: return `EXCLUDE`, mark every claim `not_auditable` with an empty `audit_types` list, and say "non-US rules" in `one_line_reason`. Do not use `CONDITIONAL` for non-US papers.
1. **List the headline claims.** Find the 1 to 5 quantitative results that the paper puts in its abstract, introduction or conclusion. These are the results that policy documents cite.
2. **Test each claim.** For each claim, ask: does the number come from computing taxes, benefits, eligibility or marginal tax rates under explicit rules? If the number is a causal estimate from data (a regression coefficient, a difference-in-differences, an RCT effect, an elasticity estimate), the claim itself is not auditable. Then check whether the design uses a computed tax or benefit input (`COMPUTED_INPUT_CHECK`).
3. **Assign audit types** to each auditable claim from the table above.
4. **Check coverage** for each auditable claim: program, jurisdiction and policy year. Use the policy year of the rules that the paper applies, not the publication year. Compare years as numbers: a policy year equal to or later than the verified year is covered (for example, 2019 federal income tax is covered because 2019 ≥ 2018). A proposed reform that never became law is in scope when it changes covered programs; check coverage with the year of the law that it changes.
   - If the program and year are covered, the claim is **feasible now**.
   - If the year is earlier than the verified year, the original claim is **blocked by years**. A `CURRENT_LAW_UPDATE` can still be feasible now if the quantity is still used for current policy.
   - If the program is not covered, the claim is **blocked by program**.
5. **Decide.**
   - `INCLUDE`: at least one headline claim has an audit type that is feasible now.
   - `CONDITIONAL`: at least one headline claim is auditable in principle, but every such claim is blocked by years or by program. Name the model work that would unblock it.
   - `EXCLUDE`: no headline claim depends on a rules computation, or the only link is that the paper studies a tax or benefit program. A paper about a program is not enough.
6. **Do not include** a paper only because PolicyEngine could use one of its estimates as an input (for example an elasticity from a review paper). That is a use of the paper, not an audit of it.
7. **Review and survey papers.** A paper that mainly summarizes other studies' estimates is `EXCLUDE`, unless its own headline results are rules computations. A computed variable that appears only in an illustration, a robustness check or a cited study does not make the paper auditable.
8. **Behavioral claims.** When a headline number combines a static change with an elasticity:
   - If PolicyEngine can run that kind of response (intensive margin, capital gains), the claim is `BEHAVIORAL_SENSITIVITY` with the coverage of its static part.
   - If the paper uses a participation (extensive-margin) response, mark the claim `blocked_program` with `BEHAVIORAL_SENSITIVITY`, and list the static input (for example the change in the return to work) as its own claim when the paper reports it.
9. **Consistency.** A `not_auditable` claim always has an empty `audit_types` list. Every claim with an audit type has coverage `feasible_now`, `blocked_years` or `blocked_program`. The decision must follow from the claims: `INCLUDE` needs at least one `feasible_now` claim; `CONDITIONAL` needs no `feasible_now` claim and at least one blocked claim; `EXCLUDE` needs every claim to be `not_auditable` (so a claim that rule 6 or 7 sets aside is `not_auditable`).
10. **Citing context.** When the citing context shows that recent policy documents still use a rules-based quantity from old law, a `CURRENT_LAW_UPDATE` is feasible now. Without that evidence, do not assume it.
11. **Simulation tool.** Record the tool that the paper uses to compute its taxes or benefits in `simulation_tool`: `TAXSIM` (NBER TAXSIM, any version), `PolicyEngine`, `own_microsim` (the authors' own tax or benefit calculator), `other_model` (another named model, for example TPC, ITEP, CBO or a CGE model), `none` (no rules computation) or `unclear`. This field does not change the decision. It tells the auditor how to replicate the paper with its own tool before PolicyEngine checks it. A paper that uses TAXSIM for years before PolicyEngine coverage is still `CONDITIONAL`, but the auditor can replicate it with TAXSIM-35.
12. **Replication access.** Record in `replication_access` whether an outside auditor can rerun the paper with its own tool and data: `public` (the tool and the data are public, for example TAXSIM-35 on CPS ASEC or a posted replication package), `tool_only` (the tool is public but the data are restricted, for example TAXSIM on IRS or confidential Census microdata), `none` (the tool is not public, for example an agency's own model on restricted survey data such as ARMS) or `unclear`. With `none`, the audit is validation only: stage R is not possible. This field does not change the decision.

## Output

Return only one JSON object, with no text before or after it:

```json
{
  "decision": "INCLUDE | CONDITIONAL | EXCLUDE",
  "simulation_tool": "TAXSIM | PolicyEngine | own_microsim | other_model | none | unclear",
  "replication_access": "public | tool_only | none | unclear",
  "confidence": "high | medium | low",
  "one_line_reason": "string, at most 30 words",
  "claims": [
    {
      "claim": "the headline result, in your own words, with the number",
      "location": "section, table or page where it appears",
      "rules_based": true,
      "audit_types": ["HOUSEHOLD_RULES"],
      "programs": ["EITC"],
      "jurisdictions": ["US federal"],
      "policy_years": "e.g. 2021, or 1993-2000",
      "coverage": "feasible_now | blocked_years | blocked_program | not_auditable",
      "note": "string"
    }
  ],
  "audit_plan": "1 to 3 sentences: what to compute in PolicyEngine and what to compare it with; empty string if EXCLUDE",
  "unblock_requirements": "for CONDITIONAL: the model work needed (e.g. backdate EITC parameters to 1993); else empty string",
  "data_needed_from_paper": ["inputs the auditor must copy from the paper, e.g. Table 2 household incomes"]
}
```

Rules for the JSON:
- `claims` lists 1 to 5 headline claims, including the ones that are `not_auditable`.
- `rules_based` is `false` for a causal or statistical estimate.
- `audit_types` is an empty list for a claim that is `not_auditable`.
- Use `confidence: low` when the text is incomplete or the rules year is unclear.

## Paper

<paper>
{{PAPER_TEXT}}
</paper>

## Optional context: where policy documents cite this paper

<citing_context>
{{CITING_CONTEXT}}
</citing_context>
