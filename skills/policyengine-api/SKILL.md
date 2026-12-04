---
name: policyengine-api
description: |
  Load when developing the PolicyEngine REST APIs or writing server code against them — API v1,
  the Flask API at api.policyengine.org (the Public API, callable only with a server
  credential), and API v2, its `/v2/` routes with the simulation service. Covers the API v1
  endpoint surface (economy-over-baseline polling), API v2's household calculations (submit,
  then poll), and when to use REST vs the Python package.
  Triggers: PolicyEngine API, api.policyengine.org, REST endpoint, household calculate,
  household-calculations, economy over baseline, API v2, v2 API, OpenAPI client.
  NOT for: Python analysis (use the policyengine skill), or reaching the API from a dashboard
  page or your own server (policyengine-api-access).
metadata:
  category: apps
---

# PolicyEngine APIs

Two APIs share `https://api.policyengine.org`: **API v1** (`PolicyEngine/policyengine-api`'s
Flask routes) and **API v2** (the same service's FastAPI `/v2/` routes, which run calculations on
the simulation service, `PolicyEngine/policyengine-sim-api`). Household calculations have moved
to API v2: API v1's `/{country}/calculate` and `/calculate-full` are being removed.

**Pick the right client first.** If you are computing policy impacts **from Python**, use the
`policyengine` package (`pe.us.calculate_household`, `Simulation`, `economic_impact_analysis`)
— see the **policyengine** skill. It pins a certified model + data bundle and is reproducible.

**Who may call v1.** The Public API is becoming callable only by PolicyEngine's own servers,
each with its own Auth0 client-credentials token (a server credential) in
`Authorization: Bearer`. Once that requirement is on, every other request gets 401. Browser
code never calls it: dashboard pages use www.policyengine.org's dashboard API through
`@policyengine/api-client`. The **policyengine-api-access** skill covers both routes, getting a
client, and the errors.

## v1 API — production (`https://api.policyengine.org`)

Flask (`policyengine_api`, Python 3.10/3.11). Country id (`us`, `uk`, `ca`, …) is the first
path segment. Every route except the public ones below needs a server credential once the
requirement is on. Verified route surface (`policyengine_api/routes/` and `api.py`; the public
`/health` and `/v2/openapi.json` are in `policyengine_api/fastapi_routes/`):

| Route | Method | Purpose |
|---|---|---|
| `/{country}/metadata` | GET | variables, parameters, entities |
| `/{country}/calculate` | POST | being removed; use `/v2/household-calculations` (API v2) |
| `/{country}/calculate-full` | POST | being removed; use `/v2/household-calculations` (API v2) |
| `/v2/household-calculations` | POST | API v2: submit a household calculation; answers 202 with its ID |
| `/v2/household-calculations/{calculation_id}` | GET | API v2: read the calculation until it has `succeeded` or `failed` |
| `/{country}/household` | POST | create a stored household |
| `/{country}/household/{id}` | GET/PUT | fetch/update a stored household |
| `/{country}/household/{id}/policy/{policyId}` | GET | household calc under a stored policy |
| `/{country}/policy` · `/{country}/policy/{id}` | POST · GET | store / fetch a reform policy |
| `/{country}/economy/{policyId}/over/{baselinePolicyId}` | GET | society-wide reform impact |
| `/{country}/economy/{policyId}/over/{baselinePolicyId}/budget-window` | GET | budget impact for each year of a window |
| `/{country}/simulation`, `/{country}/report` | POST/GET/PATCH | stored simulations / report output |
| `/health` | GET, HEAD | health check; public |
| `/v2/openapi.json` | GET | OpenAPI schema; public |

**The economy endpoint is asynchronous — poll it.** The same GET is re-issued until the job
finishes; the response is a status envelope, not the result on the first call:

```json
{ "status": "computing" | "ok" | "error",
  "message": null,
  "result": { /* budget, poverty, deciles…, plus model_version, data_version and
                 policyengine_bundle, once status == "ok" */ } }
```

While the job runs, the envelope can also carry stage fields, such as `stage`, `progress`,
`progress_max` and `segments`, and a failed run answers HTTP 502 with `status: "error"`.
The budget-window route adds `progress`, the `completed_years`, `computing_years` and
`queued_years` lists, and `error` to the same three keys. It reports a failed batch with HTTP 200,
`status: "error"` and the reason in `error`, and answers HTTP 502 only when it can't reach
the simulation service.

Query params on the annual economy call: `region` (`us`, `state/ca` or a bare `ca`,
`congressional_district/CA-01`, `uk`, etc.), `time_period` (a four-digit year that
`/{country}/metadata` lists under `economy_options.time_period`), and optional `version`,
`target` and `spm`; UK runs also take `breakdown`. The budget-window route takes `region`,
`start_year`, `window_size`, `version`, `spm` and `target` (`general` only). The API answers
HTTP 400 to any other parameter, such as `dataset`, or `breakdown` on the budget-window route.
The executor selects data by region: national runs use the default that
`/{country}/metadata` lists under `economy_options.datasets`, and US state and district
runs use ACS-local data. The gateway's `policyengine_bundle` describes the app default,
so it cannot identify a regional run's file. Preserve the worker's top-level `dataset`
when supplied (UK local-area breakdowns include it), and its `data_version`; leave an
unverified dataset name null. The budget-window result reports
no dataset or model versions, so do not fill those from current metadata.
For household calculations, see API v2 below; read `/{country}/metadata` for the exact
variable and entity names rather than guessing.

## API v2 — household calculations

API v2's routes are FastAPI routes under `/v2/` in `PolicyEngine/policyengine-api`
(`policyengine_api/fastapi_routes/v2/`), served at the same address and with the same server
credential as API v1; `/v2/openapi.json` describes them. They store their records in API v2's
own database and run calculations on the simulation service.

**A household calculation is asynchronous: submit it, then poll.** `POST
/v2/household-calculations` takes the household in the request and stores neither the
household nor the policy:

```json
{ "country_id": "us",
  "year": 2026,
  "household": { "people": { "you": { "age": 40, "employment_income": 50000,
                                      "income_tax": null } },
                 "tax_units": { "unit": { "members": ["you"] } },
                 "households": { "household": { "members": ["you"], "state_name": "CA" } } },
  "policy": { "gov.irs.credits.ctc.amount.base[0].amount": { "2026-01-01.2100-12-31": 3000 } } }
```

- `year` is required (1900–2200). Each variable has one plain value, which is `year`'s, or
  values by month of `year` keyed `YYYY-MM` (`{"2026-01": 4000}`); any other period is refused
  with 422. `null` asks for a value to be calculated: only the variables named come back unless
  `add_missing_variables` is `true`.
- `policy` gives each parameter's values by period; without it the household is calculated
  under current law. A parameter the running model doesn't have is refused with 422
  `missing_parameters`, listing them.
- `axes` vary inputs across points (`[[{"name": "employment_income", "min": 0, "max": 200000,
  "count": 41}]]`), only in the `axes` field, with `period`, when given, only `year`; several
  groups form a grid of at most 10,000 points. US calculations also take `spm`.
- The answer is 202 with `result.item.calculation_id`. Read `GET
  /v2/household-calculations/{calculation_id}` every few seconds until `result.item.status` is
  `succeeded` (the household, with each calculated value filled in by period, is in
  `result.item.result.household`) or `failed` (the reason is in `result.item.error`). Finished
  calculations are not kept for long: a redeploy of the simulation service that changes model
  versions deletes those finished more than ten minutes earlier.

Browser code never calls API v2 either: dashboard pages use www.policyengine.org's dashboard
API, whose household calculation submits to and polls API v2 for them (policyengine-api-access).

## Related skills

- policyengine — Python analysis (the preferred path for computing impacts from Python)
- policyengine-api-access — reaching API v1 and API v2 from dashboard pages (the dashboard API) and from servers (a server credential)
- policyengine-app — how the policyengine.org frontend calls the APIs
- policyengine-tools — Modal backends for computations the API doesn't expose
