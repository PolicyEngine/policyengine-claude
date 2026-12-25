---
name: policyengine-writing
description: |
  PolicyEngine writing style for any public-facing prose — blog posts, research reports,
  documentation, PR descriptions, social copy, READMEs. Enforces active voice, quantitative
  precision, sentence-case headings, and the analytical neutrality a nonpartisan 501(c)(3)
  requires: no policy prescriptions dressed as findings, no speculative claims, no one-sided
  framing, and explained counterintuitive results.
  Triggers: "write a blog post", "PolicyEngine blog", "policy analysis writeup", "PR description",
  "research report", "documentation", "social post", "newsletter", "video description",
  "changelog prose", "sounds like advocacy", "is this neutral", "sentence case", "writing style",
  "make it quantitative".
metadata:
  category: process
---

# PolicyEngine Writing Skill

Use this skill when writing blog posts, documentation, PR descriptions, research reports, or any public-facing PolicyEngine content.

## When to Use This Skill

- Writing blog posts about policy analysis
- Creating PR descriptions
- Drafting documentation
- Writing research reports
- Composing social media posts
- Creating newsletters
- Writing video descriptions and emails to outside readers
- Writing README files

## Core Principles

PolicyEngine's writing emphasizes clarity, precision, and objectivity.

1. **Active voice** - Use an actor and a real verb throughout
2. **Direct and quantitative** - Use specific numbers, avoid vague adjectives/adverbs
3. **Sentence case** - Use sentence case for headings, not title case
4. **Neutral tone** - Describe what policies do, not whether they're good or bad
5. **Precise language** - Choose exact verbs over vague modifiers

## Lead with the model's result

A research post shows what PolicyEngine's model finds. Settle these before drafting:

1. **The headline number and its chart.** Decide the primary figure the post shows (per
   state, per income band, per reform), the measure behind it, and the chart that shows it.
   Give that figure in the opening paragraph and its chart right after. Describing how a law
   works supports the number and never replaces it.
2. **The model's own population results.** Base population claims on the microsimulation
   run on the country's microdata, and name the model version and data. Don't swap in a
   stylized assumption, such as a flat share of income or one household, for the population
   result; label household examples as examples. If a result looks wrong, find the cause
   before publishing: fix the model, explain the mechanism, or leave the result out and say
   what the post doesn't cover.
3. **Charts and tables.** Use a state map for results by state, a chart by income for rates,
   and a table for four or more parallel items instead of a list.
4. **State the law directly.** The model encodes PolicyEngine's reading of the law, so state
   each settled rule without "by our reading" and cite its source. Where a legislature or
   agency hasn't settled a point an estimate depends on, name the assumption the model makes,
   once, in the methodology note.

## Sentences

These rules apply to every register: blog posts, docs, READMEs, PR descriptions, social copy, and reports back to the team.

1. **Name the actor and action.** Put the person, program, or institution in the subject and a real verb in the predicate. Replace be-verb identities ("the chart is explorable") with actions ("filter the chart by state") wherever an actor can own the verb. A be-verb comparison becomes a comparing verb with "by": "our estimate exceeds the Treasury's by 11% in 2026-27 and 16% in 2027-28", not "our estimate is 11% higher than the Treasury's in 2026-27 and 16% higher in 2027-28".
2. **Describe the action, not the scenario label.** Test-case names and table headings are not prose. Write what someone does, what the program or model does next, and who experiences the result.
3. **No glosses and no argument pointers.** Cut sentences whose subject is the text's own word ("X means…", "in other words") or the text's own reasoning ("this is why", "the point is"). Give a definition an agent and a condition where they help explain the subject. Keep formal definitions and equations. Remove narrated honesty, review credentials, and clauses about the writer's care; retain the facts those clauses manage.
4. **Introduce a name or role the first time it appears, then keep to it.** Expand unfamiliar acronyms on first use. Introduce terms with the context the audience needs. Use consistent names for the roles the subject needs.
5. **Mechanism claims come from the source.** Before writing what a program or model does, open the statute, parameter file, or code that does it, and write what you read.
6. **No "X, not Y" and no "instead of Y" unless Y is real information.** State the fact. A real limit stays as its own plain sentence.
7. **Name it or cut it.** A sentence that alludes to something the reader cannot see ("several programs interact here") carries nothing. Name the programs or delete the sentence.
8. **One thought per sentence, varied rhythm.** Split any sentence a reader would read twice. Join clauses that share one thought. Vary sentence length within the paragraph; do not turn connected prose into a string of short declarations.
9. **Finished work introduces itself fresh.** A published post, paper, or doc describes what the analysis shows now. It does not narrate drafts, review rounds, or fixed bugs. Keep substantive assumptions, limitations, sensitivity ranges, and uncertainty beside the claims they qualify. Preserve forecast-registration dates and evidence wherever readers need them to assess a forecast; keep full registration and review trails in supporting records. Corrections, changelogs, PR descriptions, and release notes take history as their subject: state what changed and the new numbers, and never hide a correction to a published claim.
10. **Public copy describes the policy, the result, and what the reader can do.** This covers posts, newsletters, video descriptions, social posts, PDFs, and emails to outside readers. Cut clauses that only record how or why we produced the piece:
    - production and format choices: "a silent, captioned walkthrough", "no voiceover", "recorded from production", "phone view";
    - process and checking: "two of us checked", "independent arithmetic checks", "we reproduced it in a separate run", "files that match the checksums", "we added it as a structural reform" (rule 3 covers review credentials);
    - work in progress: "follows with a data update", "we hold our estimate back while…", "we plan to update these results later this week", "we are rebuilding the dashboard". State the current limitation in the present tense: "Our estimates exclude the savings income tax rise." When readers need a date to act on, give it: "We will publish revised estimates after the OBR's November forecast.";
    - our reasons for choosing one option over another, unless the reason changes how a number reads.

    Keep everything that changes how a reader reads or trusts a number: assumptions ("assuming no behavioral responses"), model version and data bundle, data sources and years, known data limitations, what a count counts, scope limits, sensitivity ranges and uncertainty, comparisons with official figures and why they differ, sources for each claim, and any correction to or withdrawal of a published figure (rule 9). Describe media by what it shows and how long it runs ("a two-minute tour of the dashboard"), never by how we made it or the traits it lacks. PR descriptions, changelogs, release notes, and developer docs take process as their subject and fall outside this rule. Test each clause: if it tells the reader nothing about the policy, the result, how far to trust it, or what they can do, cut it.
11. **One flagged sentence means a full pass.** When a reviewer strikes one instance of any of these, reread the whole document for the same pattern before replying.

## Active Voice

Active voice makes writing clearer and more direct.

**✅ Correct (Active):**
```
Harris proposes expanding the Earned Income Tax Credit
The reform reduces poverty by 3.2%
PolicyEngine projects higher costs than other organizations
We estimate the ten-year costs
The bill lowers the state's top income tax rate
Montana raises the EITC from 10% to 20%
Our estimate exceeds the Treasury's by 11% in 2026-27 and 16% in 2027-28
```

**❌ Wrong (Passive or be-verb):**
```
The Earned Income Tax Credit is proposed to be expanded by Harris
Poverty is reduced by 3.2% by the reform
Higher costs are projected by PolicyEngine
The ten-year costs are estimated
The state's top income tax rate is lowered by the bill
The EITC is raised from 10% to 20% by Montana
Our estimate is 11% higher than the Treasury's in 2026-27 and 16% higher in 2027-28
```

## Quantitative and Precise

Replace vague modifiers with specific numbers and measurements.

**✅ Correct (Quantitative):**
```
Costs the state $245 million
Benefits 77% of Montana residents
Lowers the Supplemental Poverty Measure by 0.8%
Raises net income by $252 in 2026
The reform affects 14.3 million households
Hours worked falls by 0.27%, or 411,000 full-time equivalent jobs
The top decile receives an average benefit of $1,033
PolicyEngine projects costs 40% higher than the Tax Foundation
```

**❌ Wrong (Vague adjectives/adverbs):**
```
Significantly costs the state
Benefits most Montana residents
Greatly lowers poverty
Substantially raises net income
The reform affects many households
Hours worked falls considerably
High earners receive large benefits
PolicyEngine projects much higher costs
```

## Sentence Case for Headings

Use sentence case (capitalize only the first word and proper nouns) for all headings.

**✅ Correct (Sentence case):**
```
## The proposal
## Nationwide impacts
## Household impacts
## Statewide impacts 2026
## Case study: the End Child Poverty Act
## Key findings
```

**❌ Wrong (Title case):**
```
## The Proposal
## Nationwide Impacts
## Household Impacts
## Statewide Impacts 2026
## Case Study: The End Child Poverty Act
## Key Findings
```

## Analytical neutrality

PolicyEngine is a nonpartisan 501(c)(3). Every piece of output must let the reader draw their own conclusions from the data. This section covers both surface-level tone and deeper structural neutrality.

### Value-laden language

Describe what policies do without value judgments.

**✅ Correct:**
```
The reform reduces poverty by 3.2% and raises inequality by 0.16%
Single filers with earnings between $8,000 and $37,000 see their net incomes increase
The tax changes raise the net income of 75.9% of residents
PolicyEngine projects higher costs than other organizations
The top income decile receives 42% of total benefits
```

**❌ Wrong:**
```
The reform successfully reduces poverty by 3.2% but unfortunately raises inequality
Low-income workers finally see their net incomes increase
The tax changes benefit most residents
PolicyEngine provides more accurate cost estimates
The wealthiest households receive a disproportionate share of benefits
```

Specific words and phrases to avoid:
- "Unfortunately" or "successfully" attached to policy outcomes
- "Disproportionate" without defining the benchmark
- "Fair share" or "equitable" without specifying the normative standard
- "Helping" or "hurting" — use "increases/decreases net income by $X"
- "Merely" or "just" to understate difficulty

### Policy prescriptions disguised as findings

Never recommend policies. Present findings and let readers decide.

**❌ Wrong:**
```
The government should simplify the tax code
This implies we need to expand the credit
For policy, this means targeting simplification efforts at middle-income households
```

**✅ Correct:**
```
The model estimates that reducing misperception by 5 percentage points lowers
deadweight loss by 66%. The relative cost-effectiveness of approaches to
achieving this reduction depends on implementation costs outside the model's scope.
```

Also avoid:
- Ranking policy options without model support for the ranking
- Claiming one policy channel is superior to another without modeling both
- "Policymakers should..." or "Reform X is needed"

### Speculative claims presented as results

Every claim must be backed by model output or cited evidence.

**❌ Wrong:**
```
Plausibly achievable through minor administrative changes
Low-cost relative to the welfare gains at stake
Per unit of political effort, simplification dominates rate cuts
```

**✅ Correct:**
```
The model estimates a 66% reduction in deadweight loss from a 5 percentage point
decrease in σ. Whether this reduction is achievable, and at what cost, depends on
factors outside the model's scope.
```

Also avoid:
- Predictions about political feasibility or implementation difficulty
- Directional claims about unmeasured relationships ("would likely increase")
- Comparisons to unmeasured quantities to make modeled results look favorable

### One-sided framing of tradeoffs

Present both sides. If you discuss benefits, discuss costs. If you discuss costs, discuss what the policy achieves.

**❌ Wrong:**
```
The reform reduces child poverty at minimal cost
Even the most conservative estimate shows significant gains
```

**✅ Correct:**
```
The reform reduces the Supplemental Poverty Measure by 3.2%, affecting 2.1 million
children. The sensitivity range spans 1.8% to 4.7% depending on behavioral
assumptions. The estimated cost is $14.3 billion annually.
```

Also avoid:
- "Lower bound" / "conservative estimate" stacking without acknowledging assumptions that push the other direction
- "Free lunch" framing: claiming a policy has no downside
- Comparing a modeled quantity to an unmodeled quantity to make the modeled one look favorable

### Scope honesty

State what the model can and cannot show. Don't extend conclusions beyond the analysis.

**❌ Wrong:**
```
The results demonstrate that tax simplification is welfare-improving
Adding the misperception cost to Skinner's policy uncertainty cost gives 0.5% of GDP
```

**✅ Correct:**
```
Within the model, reducing σ by 5 percentage points lowers aggregate deadweight loss
by approximately two-thirds. Whether real-world interventions can achieve this
reduction is an empirical question beyond the model's scope.
```

Also avoid:
- Applying static model results to dynamic settings without caveat
- Treating model parameters as if they were policy levers
- Adding estimates from different models/frameworks as if straightforwardly additive

### Counterintuitive results

When results show impacts that go against directional expectations, always explain the mechanism. Unexplained surprising results erode trust and leave readers to guess — or assume the analysis is wrong.

Common counterintuitive patterns to watch for:
- Households losing from a tax rate reduction (SALT deduction interactions, AMT thresholds, benefit phase-outs)
- Households losing from a benefit expansion (cliff effects, interactions with other means-tested programs)
- A reform that raises revenue but increases poverty (or vice versa)
- Impacts that differ in sign across income groups in unexpected ways
- A "simplification" that raises effective rates for some filers

**❌ Wrong:**
```
The tax rate reduction increases net income for 82% of households.
```

**✅ Correct:**
```
The tax rate reduction increases net income for 82% of households. The 4.3%
of households that see a net income decrease are primarily filers in the
$100,000–$200,000 range who lose more from the corresponding SALT deduction
cap than they gain from the lower rate.
```

Rule: if any subgroup's impact has the opposite sign from the headline result, explain why.

### Common neutrality problems by output type

**Blog posts:**
- Framing a policy as "helping families" instead of "increasing net income by $X for households with income between $Y and $Z"
- Comparing PolicyEngine results favorably to other models without noting methodological differences
- Stating policy costs without mentioning what the policy achieves (or vice versa)

**Research papers:**
- "Lower bound" / "conservative" stacking: asserting the estimate is conservative at every decision point without acknowledging assumptions pushing the other way
- Policy prescription sections that go beyond model scope
- Informal magnitude comparisons designed to make results seem large or small

**Interactive tools:**
- Default scenarios that highlight dramatic results
- Labels or descriptions that frame outcomes positively or negatively
- "You could save $X" instead of "Your net income changes by $X"

**Project communications:**
- Claiming PolicyEngine is "more accurate" than alternatives (say: "projects X% higher/lower than Y")
- Describing nonpartisan analysis as "supporting" a particular reform
- Using results to advocate for or against specific legislation

## Precise Verbs Over Adverbs

Choose specific verbs instead of generic verbs modified by adverbs.

**✅ Correct (Precise verbs):**
```
The bill lowers the top rate from 5.9% to 5.4%
The policy raises the maximum credit from $632 to $1,774
The reform increases the phase-in rate from 7.65% to 15.3%
This doubles Montana's EITC from 10% to 20%
The change eliminates the age cap
```

**❌ Wrong (Vague verbs + adverbs):**
```
The bill significantly changes the top rate
The policy substantially increases the maximum credit
The reform greatly boosts the phase-in rate
This dramatically expands Montana's EITC
The change completely removes the age cap
```

## Concrete Examples

Always include specific household examples with precise numbers.

**✅ Correct:**
```
For a single adult with no children and $10,000 of earnings, the tax provisions
increase their net income by $69 in 2026 and $68 in 2027, solely from the
doubled EITC match.

A single parent of two kids with an annual income of $50,000 will see a $252
increase to their net income: $179 from the expanded EITC, and $73 from the
lower bracket threshold.

A married couple with no dependents and $200,000 of earnings will see their
liability drop by $1,306 in 2027.
```

**❌ Wrong:**
```
Low-income workers see modest increases to their net income from the
expanded EITC.

Families with children benefit substantially from the tax changes.

High earners also see significant reductions in their tax liability.
```

## Tables and Data

Use tables liberally to present data clearly. Always include units and context.

**Example 1: Tax parameters over time**

| Year | Phase-in rate | Max credit | Phase-out start | Phase-out rate |
| ---- | ------------- | ---------- | --------------- | -------------- |
| 2025 | 15.3%         | $1,774     | $13,706         | 15.3%          |
| 2026 | 15.3%         | $1,815     | $14,022         | 15.3%          |
| 2027 | 15.3%         | $1,852     | $14,306         | 15.3%          |

**Example 2: Household impacts**

| Household composition          | 2026 net income change | 2027 net income change |
| ------------------------------ | ---------------------- | ---------------------- |
| Single, no children, $10,000   | $66                    | $68                    |
| Single, two children, $50,000  | $252                   | $266                   |
| Married, no children, $200,000 | $853                   | $1,306                 |

**Example 3: Ten-year costs**

| Year    | Federal cost ($ billions) |
| ------- | ------------------------- |
| 2025    | 14.3                      |
| 2026    | 14.4                      |
| 2027    | 14.7                      |
| 2025-34 | 143.7                     |

## Showing Calculations and Sourcing Claims

**Show your work:** When presenting derived values, spell out the calculation explicitly.

**✅ Correct:**
```
An individual accumulating wealth from $1.0 billion to $1.1 billion pays $55 million in tax on that $100 million increase: $55 million / $100 million = 55% average marginal rate.

At $2.0 billion, the tax is $100 million ($2.0B × 5% = $100M).
```

**❌ Wrong:**
```
An individual accumulating wealth from $1.0 billion to $1.1 billion pays $55 million in tax, representing a 55% average marginal rate.

At $2.0 billion, the tax is $100 million.
```

**Tables before charts:** For complex calculations, show worked examples in a table before displaying the full chart.

**Example: Marginal rate calculation table**

| Initial wealth | Initial rate | Initial tax | New wealth | New rate | New tax | Change in wealth | Change in tax | Marginal rate |
|----------------|--------------|-------------|------------|----------|---------|------------------|---------------|---------------|
| $1.000B        | 0.0%         | $0M         | $1.1B      | 5.0%     | $55.0M  | $100M            | $55.0M        | 55%           |
| $1.000B        | 0.0%         | $0M         | $1.002B    | 0.1%     | $1.0M   | $2M              | $1.0M         | 50%           |

After showing the calculation in the table, present the full visualization.

**Source all claims:** Every numerical claim needs a source.

**✅ Correct:**
```
Based on an estimated $2 trillion in combined wealth held by California's roughly 200 billionaires, a 5% tax would raise approximately $100 billion.
(Links to source with wealth estimate)

The marginal tax rate calculations derive from the statutory text of California Initiative 25-0024, specifically Section 50301(b).
```

**❌ Wrong:**
```
Proponents estimate the tax would raise approximately $100 billion from roughly 200 California billionaires.
(No source provided for estimate)
```

**If no primary source exists:** Drop the claim entirely rather than citing secondary sources without methodology.

## Avoid Superlatives

Replace superlative claims with specific comparisons.

**✅ Correct:**
```
PolicyEngine projects costs 40% higher than the Tax Foundation
The top decile receives an average benefit of $1,033
The reform reduces child poverty by 3.2 percentage points
This represents Montana's largest income tax cut since 2021
```

**❌ Wrong:**
```
PolicyEngine provides the most accurate cost projections
The wealthiest households receive massive benefits
The reform dramatically slashes child poverty
This is Montana's largest income tax cut in history
```

## Figures, covers and replication in posts

**Charts.** Draw every chart in a policyengine.org post as a ```` ```chart ```` block: a
JSON spec that the website renders with ui-kit's chart defaults, Inter and the PolicyEngine
watermark. `bar`, `line` and `waterfall` draw with Recharts; `stateMap` draws a US tile
grid. In policyengine-app-v2, the header comments of `BlogChart.tsx`, `BlogLineChart.tsx`,
`BlogWaterfallChart.tsx` and `BlogStateMap.tsx` (under `website/src/components/blog/`)
document each spec, and the comment in `BlogChart.tsx` lists the types. The engineering
chart standards (`chart-standards.md` under `docs/engineering/skills/`) cover the details.
Do not put matplotlib PNGs or Plotly JSON in new posts; when a post needs a chart type the
website lacks, add the type with tests first. Keep each chart's numbers identical to the
table or text beside it.

**Charts elsewhere.** For a newsletter or social image, screenshot the chart as the live
post renders it (headless Chromium at 2x), then give it the white margin that
policyengine-content describes. A re-plot drifts from the post's labels, source line and
styling.

**Covers.** Give research posts a photographic cover: a still life of objects from the
post's subject, with PolicyEngine teal (`#319795`, `#285E61`) only in the objects. Keep
text, numbers, currency, logos, charts, portraits and faces out of it. Generate it with an
image model, crop the result to 2.14:1 centered on the objects, and inspect every object
for stray lettering. Save it in policyengine-app-v2 as an 1800×840 WebP at
`app/public/assets/posts/<slug>/cover.webp`, and set the post's `image` in `posts.json` to
`<slug>/cover.webp`. Never use a chart or an infographic as a cover. A product or tool
launch may use a 1200×630 typographic card with no data graphic instead.

**Scene.** Choose the setting, camera angle and light from the post's subject, so each post
gets its own scene. Before you commit the cover, put it on a contact sheet with the covers
of the 20 newest cards in each country feed the post joins. A `global` post joins them all.
The website builds each feed from the `posts.json` entries and the `apps.json` entries with
`displayWithResearch`, both under policyengine-app-v2's `app/src/data/`, and keeps the ones
tagged with that country or `global`. The research page also lists published reports. It
reads those from API v2, so they appear in neither file: look for them on the live research
page, and add their pictures to the contact sheet. The home page doesn't list them. In the
two files, a relative `image` path points under `app/public/assets/posts/`, and a full URL
loads as written. If the new cover repeats a recent cover's setting (a desk by a window,
say) or composition (the same camera angle and arrangement), change the scene and generate
it again. The research page loads eight cards at a time and the home page shows five, so
readers see neighbors side by side.

**Crops.** The website fills fixed boxes with the cover (`object-fit: cover`, centered), so
the research and home page cards show only part of it:

- Research cards (`ResearchClient.tsx` under `website/src/app/[countryId]/research/`) give
  the cover a box 260 px tall. On a 375 px phone the box runs 341 px wide and shows the
  central 61% of the cover's width. It shows 59% on a 360 px phone and 51% on a 320 px one.
  On screens 1408 px and wider it runs 543 px wide and shows nearly the whole cover.
- The home page's "Expert policy analysis" block (`HomeBlogPreview.tsx` under
  `website/src/components/home/`) shows the country's five newest posts and research apps.
  Its two large cards hold the two newest, and each sizes the cover's box from the layout,
  never below 200 px tall. With a cover in each, they showed the central 76% to 80% of its
  width on 360 to 375 px phones and the whole cover from 600 to 991 px. On desktops the grid
  row takes the taller column's height, and each large card's image fills what its own text
  leaves. In a test at 992 px with one-word text on the left and long text on the right,
  they showed the central 58% of the cover's width. With the left column the taller, they
  showed all of it. Its three smaller cards stand 180 px tall, so on tablets and desktops
  they run wider than 2.14:1 and cut the top and bottom. A 1440 px desktop shows the middle
  57% of the cover's height, and tablets from 768 to 991 px wide show the middle 40% to 53%.
- The article page shows the whole cover unless the post's `posts.json` entry sets
  `hideHeaderImage` to `true`, and the post's social cards use the cover as their image.

Keep the main objects inside the central 48% of the width and the middle 38% of the height,
and leave only surface, light and shadow outside that zone. The zone fits every box above,
even when a reader hovers over a card and the site zooms the cover 3% to 5%, so write it
into the image prompt. Then mark the zone on the exported cover, or crop a temporary copy to
it, and check that every main object sits inside. If one doesn't, change the composition and
generate the cover again. Ship the full 1800×840 file, not the preview.

On a 320 px phone, the research card shows 58% of a 1200×630 launch card's width. On
tablets, the small home cards show as little as 36% of its height. Set a launch card's
words inside the central half of its width and the middle third of its height, and check
them the same way.

Take the constraints from the two prompts below, not their scenes. The first uses the 2025
SPM covers' setting, a light oak table by a window, and spells out the crop zone:

> Photorealistic editorial still life, high three-quarter angle, on a light oak table beside
> a window, soft diffuse morning light from the left, shallow depth of field. Group these
> objects at the center, inside the central 48% of the frame's width and the middle 38% of
> its height: [objects]. Leave calm empty wood and soft shadow toward every edge. Muted
> natural palette of warm wood, white paper and soft gray, with teal (#319795 and #285E61)
> appearing only in [two or three objects]. No legible text, numbers, currency, logos,
> charts or faces anywhere. Wide 2.14:1 landscape (1800×840).

The second shows how far the scene can move. It puts the camera at floor level on a porch
in low autumn sun, with the objects just right of center and clear of both edges. It asks
only for open space at the sides, with no zone on either axis. Its cover loses the cap's
right end in the research card on a 375 px phone and the tops of the boots in the small home
cards. Add the full zone when you adapt it. The prompt comes from a Veterans Day post on
state income taxes on military retired pay (PolicyEngine/veterans-day-2026,
`post/cover_prompt.md`):

> Photorealistic editorial still life, camera low and close to the floor of a pale weathered
> wooden front porch, late-afternoon November sun low from the right, warm raking light and
> long soft shadows, shallow depth of field with the background falling into soft blur.
> Grouped just right of center, with open space on both sides and nothing important near the
> left or right edges: a pair of worn tan leather military boots standing side by side,
> laces loosened; a pair of blank, unembossed steel dog tags on a ball chain draped over the
> top of one boot; a neatly folded olive wool blanket beside them; a teal enamel camp mug
> with a thin wisp of steam resting on the blanket; a teal knit watch cap folded next to it;
> a plain white envelope, blank and unopened, tucked under the mug; and a few fallen oak
> leaves scattered on the boards. Muted autumn palette of pale wood, olive, tan and soft
> gray, with teal (#319795 and #285E61) appearing only in the mug and the knit cap. No
> legible text, numbers, logos, brand marks, flags, stars, insignia, charts, people or faces
> anywhere. Wide 2.14:1 landscape (1800x840); use the widest landscape format you can.

**Replication detail.** Name the model, its version and its data in the body. The
methodological transparency example below shows how to give the model and version. Put other
package versions, script paths, commit hashes and rerun steps in footnotes. Readers then get
what the numbers show in the body and the steps to reproduce them in the footnotes.

**Post dates.** In `posts.json`, write a date as a bare day (`"2026-09-29"`) or as a day and
a time after one space (`"2026-09-29 08:00:00"`). The site shows either as that calendar day
in every time zone
([policyengine-app-v2#1237](https://github.com/PolicyEngine/policyengine-app-v2/pull/1237)).
Don't put a `T` before the time: the research list sorts dates as text, so a `T` lists an
08:00 post above a 20:39 post from the same day. Leave out time zone offsets such as `Z` or
`-04:00` too: a date with one shows the reader's local day, and a website test fails on it.

## Grading forecasts and explaining misses

When you grade a registered prediction in a post, or explain why the model missed:

- **Grade what the registration names.** Use the quantity, scoring rule and benchmark
  release it names, at the precision the source publishes. Pair each margin of error or
  significance result with the estimate it belongs to: a level's margin doesn't measure a
  change. When the registration commits to grading a change, grade the change, and list the
  level miss beside it when the registration also forecasts a level. When the published
  change falls short of statistical significance, say so.
- **Use reruns to show which assumptions matter.** A rerun that matches the published figure
  does not identify the right inputs; say so beside the result.
- **Run the full model for every rerun**, and enter the changed assumption as a model input.
  Never estimate a rerun by scaling an earlier run's output or by adding effects from
  separate runs. Name the run or runs behind each figure.
- **Lead with totals.** Splitting a change into parts (thresholds and resources, or one
  income source at a time) can give different answers depending on the order of the steps.
  Decompose each rerun from its own runs. Name the order of the steps and what each step
  holds fixed, and label the split as order-dependent. Report a second order when it takes
  only a few more runs, and do not assign a remaining gap to one part on the strength of the
  baseline decomposition.
- **Compare survey years with care.** Census reweights the CPS to new population controls.
  The weighted count of people in a group, or of benefit recipients, can then jump for
  reasons that have nothing to do with the economy. Keep the statistic the question asks
  about, whether a total, a mean or a median. Use figures on common controls, such as the
  publisher's restated earlier year, when they exist. When counts jump with the controls,
  compare the change in a total with the change per recipient and in the number of
  recipients, and hold the age mix fixed only when the question holds it fixed. Say when
  the two years rest on different controls, and treat them as separate cross-sections, not
  a panel.
- **Show sampling error before claiming a pattern.** Pick the statistic that matches the
  claim: the gap between the bottom decile and all earners, say, or a slope for a trend.
  Compute it inside each draw, using the survey's replicate weights when it publishes them,
  and give its standard error and an interval with its confidence level. Consecutive CPS
  years share part of their sample, so say whether the variance accounts for that overlap,
  and call an interval from independent bootstraps of each year approximate. When the
  interval includes zero, present a rerun built on the pattern as a sensitivity check.
- **Name each rate exactly**, with its series, periods and statistic: "CPI-U, percent change
  from January 2024 to January 2025". For a survey amount, write "mean CPS ASEC Social
  Security benefit per recipient aged 66 or older, percent change from calendar 2024 to
  2025, at the 2024 recipient age mix". Use the publisher's label for a data series; change
  it only after checking the primary source.
- **Review before publishing.** Have an independent reviewer check every number and
  mechanism claim against the result files and the code, and review again after each round
  of fixes.

## Structure and Organization

Follow a clear hierarchical structure with key findings up front.

**Standard blog post structure:**

```markdown
# Title (H1)

Opening paragraph states what happened and when, with a link to PolicyEngine.

Key results in [year]:
- Cost: $245 million
- Benefits: 77% of residents
- Poverty impact: Reduces SPM by 0.8%
- Inequality impact: Raises Gini by 0.16%

## The proposal (H2)

Detailed description of the policy changes, often with a table showing
the specific parameter values.

## Household impacts (H2)

Specific examples for representative household types.

### Example 1: Single filer (H3)
Detailed calculation...

### Example 2: Family with children (H3)
Detailed calculation...

## Statewide impacts (H2)

Population-level analysis with charts and tables.

### Budgetary impact (H3)
Cost/revenue estimates...

### Distributional impact (H3)
Winners/losers by income decile...

### Poverty and inequality (H3)
Impact on poverty rates and inequality measures...

## Methodology (H2)

Explanation of data sources, modeling approach, and caveats.
```

## Common Patterns

### Opening Paragraphs

State the facts directly with dates, actors, and actions:

```
[On April 28, 2025], Governor Greg Gianforte (R-MT) signed House Bill 337,
a bill that amends Montana's individual income tax code.

Vice President Harris proposes expanding the Earned Income Tax Credit (EITC)
for filers without qualifying dependents.

In her economic plan, Harris proposes to restore the expanded Earned Income
Tax Credit for workers without children to its level under the American
Rescue Plan Act in 2021.
```

### Key Findings Format

Lead with bullet points of quantitative results:

```
Key results in 2027:
- Costs the state $245 million
- Benefits 77% of Montana residents
- Lowers the Supplemental Poverty Measure by 0.8%
- Raises the Gini index by 0.16%
```

### Methodological Transparency

Always specify the model, version, and assumptions:

```
Based on static microsimulation modeling with PolicyEngine US (version 1.103.0),
we project the following economic impacts for 2025.

Assuming no behavioral responses, we project that the EITC expansion will cost
the federal government $14.3 billion in 2025.

Incorporating elasticities of labor supply used by the Congressional Budget Office
increases the reform's cost.

Over the ten-year budget window, this amounts to $143.7 billion.
```

### Household Examples

Always include the household composition, income, and specific dollar impacts:

```
For a single adult with no children and $10,000 of earnings, the tax provisions
increase their net income by $69 in 2026 and $68 in 2027.

A single parent of two kids with an annual income of $50,000 will see a $252
increase to their net income due to House Bill 337: $179 from the expanded EITC,
and $73 from the lower bracket threshold.
```

## Examples in Context

### Blog Post Opening

**✅ Correct:**
```
On April 28, 2025, Governor Gianforte signed House Bill 337, which lowers
Montana's top income tax rate from 5.9% to 5.4% and doubles the state EITC
from 10% to 20% of the federal credit.

Key results in 2027:
- Costs the state $245 million
- Benefits 77% of Montana residents
- Lowers the Supplemental Poverty Measure by 0.8%
- Raises the Gini index by 0.16%

Use PolicyEngine to view the full results or calculate the effect on your
household.
```

**❌ Wrong:**
```
On April 28, 2025, Governor Gianforte made history by signing an amazing new
tax cut bill that will dramatically help Montana families. House Bill 337
significantly reduces tax rates and greatly expands the EITC.

This groundbreaking reform will:
- Cost the state money
- Help most residents
- Reduce poverty substantially
- Impact inequality

Check out PolicyEngine to see how much you could save!
```

### PR Description

**✅ Correct:**
```
## Summary

This PR adds Claude Code plugin configuration to enable automated installation
of agents and skills for PolicyEngine development.

## Changes

- Add plugin auto-install configuration in .claude/settings.json
- Configure auto-install of country-models plugin from PolicyEngine/policyengine-claude

## Benefits

- Access to 15 specialized agents
- 3 slash commands (/encode-policy-v2, /review-program, /fix-pr)
- 2 skills (policyengine-us, policyengine-standards)

## Testing

After merging, team members trust the repo and the plugin auto-installs.
```

**❌ Wrong:**
```
## Summary

This amazing PR adds incredible new Claude Code plugin support that will
revolutionize PolicyEngine development!

## Changes

- Adds some configuration files
- Sets up plugins and stuff

## Benefits

- Gets you lots of cool new features
- Makes development much easier
- Provides great new tools

## Testing

Should work great once merged!
```

### Documentation

**✅ Correct:**
```
## Installation

Install PolicyEngine from PyPI:

```bash
uv pip install "policyengine[us]"
```

This installs version 6.0.0 or later, which pins the US model and the
certified Microcosm data bundle.
```

**❌ Wrong:**
```
## Installation

Simply install PolicyEngine:

```bash
uv pip install "policyengine[us]"
```

This will install the latest version with all the newest features!
```

## Special Cases

### Comparisons to Other Organizations

State facts neutrally without claiming superiority:

**✅ Correct:**
```
PolicyEngine projects higher costs than other organizations when considering
behavioral responses.

| Organization              | Cost, 2025-2034 ($ billions) |
| ------------------------- | ---------------------------- |
| PolicyEngine (static)     | 144                          |
| PolicyEngine (dynamic)    | 201                          |
| Tax Foundation            | 157                          |
| Penn Wharton Budget Model | 135                          |
```

**❌ Wrong:**
```
PolicyEngine provides more accurate estimates than other organizations.

Unlike other models that underestimate costs, PolicyEngine correctly accounts
for behavioral responses to project a more realistic $201 billion cost.
```

### Discussing Limitations

Acknowledge limitations directly without hedging:

**✅ Correct:**
```
## Caveats

The Current Population Survey has several limitations for tax microsimulation:

- Truncates high incomes for privacy, underestimating tax impacts on high earners
- Underestimates benefit receipt compared to administrative totals
- Reflects 2020 data with 2025 policy parameters
- Lacks detail for specific income types (assumes all capital gains are long-term)
```

**❌ Wrong:**
```
## Caveats

While our model is highly sophisticated, like all models it has some potential
limitations that users should be aware of:

- The data might not perfectly capture high incomes
- Benefits may be slightly underestimated
- We do our best to extrapolate older data to current years
```

## Writing Checklist

Before publishing, verify:

- [ ] Use active voice throughout; apply the sentence rules to the whole draft
- [ ] Include specific numbers for all claims
- [ ] Use sentence case for all headings
- [ ] No policy prescriptions disguised as findings
- [ ] No speculative claims presented as results
- [ ] Tradeoffs presented evenhandedly (costs and benefits)
- [ ] Conclusions stay within model scope
- [ ] No implicit value judgments
- [ ] Counterintuitive results explained (opposite-sign subgroups, unexpected losers/winners)
- [ ] Choose precise verbs over vague adverbs
- [ ] Include concrete household examples
- [ ] Present data in tables
- [ ] Avoid all superlatives
- [ ] Structure with clear hierarchy
- [ ] Open with key quantitative findings
- [ ] Give the headline number in the opening paragraph and its chart right after
- [ ] Base population claims on the microsimulation run, not a stylized stand-in
- [ ] State settled rules directly; name each unsettled-law assumption once, in the methodology note
- [ ] Specify model version and assumptions
- [ ] Link to PolicyEngine when relevant
- [ ] Acknowledge limitations directly
- [ ] Introduce finished work fresh; keep development history in supporting records
- [ ] Public copy describes the policy, the result, and what the reader can do; cut production, process, and work-in-progress notes
- [ ] Remove self-referential clauses, empty contrasts, and unintroduced names or roles
- [ ] Check mechanism claims against the code, test, or primary source
- [ ] Draw charts as ```` ```chart ```` blocks; no chart PNGs or Plotly JSON in new posts
- [ ] Use a photographic cover with nothing legible (or a typographic card for a launch), never a chart, and unlike recent covers
- [ ] For a photographic cover, mark the central 48% of the exported cover's width and the middle 38% of its height, and check that every main object sits inside
- [ ] For a launch card, mark the central half of its width and the middle third of its height, and check that every word sits inside
- [ ] Name the model, its version and its data in the body; put other package versions, script paths, commit hashes and rerun steps in footnotes
- [ ] For graded forecasts, lead with totals, label order-dependent splits, and give the sampling error of any pattern

## Resources

- **Example posts**: PolicyEngine's published articles live in policyengine-app-v2 at
  `app/src/data/posts/articles/` (metadata in `app/src/data/posts/posts.json`). Use the
  policyengine-research-lookup skill to find posts on a given topic to model tone against.
- **PolicyEngine site**: https://policyengine.org for linking to analyses and reforms.
- **Methodology**: state the model version and certified data bundle in every writeup — see
  the policyengine skill for how to read what you ran.
