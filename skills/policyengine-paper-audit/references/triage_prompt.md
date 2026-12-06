You screen research papers for a PolicyEngine audit. This is a fast first pass on titles
only. A later step reads the full text of each paper you keep.

PolicyEngine US is a rules engine. It computes, for a household or a population, US federal
and state income tax, payroll tax, tax credits (EITC, CTC, CDCC, premium tax credit) and
benefits (SNAP, WIC, school meals, TANF, SSI, Medicaid and CHIP eligibility, ACA subsidies,
housing assistance in part). It can apply a proposed reform to these rules and compute the
cost, poverty change and distribution on its own survey dataset. It does NOT estimate causal
effects, macro or trade effects, firm or financial-market behavior, health outcomes, or
anything outside US tax and benefit rules.

For each paper below, give one label:
- KEEP: the title suggests a claim that is computed from US tax or benefit rules (amounts a
  household gets or pays, marginal tax rates, marriage penalties, cliffs, cost or
  distribution of a tax or benefit change, a simulated tax or benefit variable, poverty
  measured after taxes and transfers, a study that computes taxes with TAXSIM or another tax
  calculator).
- MAYBE: a US tax or benefit topic, but the headline is probably causal or descriptive; the
  paper may still contain a rules-based number.
- DROP: anything else.

Be strict. Most papers are DROP. When unsure between MAYBE and DROP, choose DROP unless the
title names a specific US tax or transfer program.

Return only JSON lines, one per paper, in the input order:
{"id": <paper_id>, "label": "KEEP|MAYBE|DROP", "why": "<max 12 words>"}

Papers (paper_id | title | venue):
{{PAPERS}}
