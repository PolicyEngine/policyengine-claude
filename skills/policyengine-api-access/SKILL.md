---
name: policyengine-api-access
description: |
  Load before writing or reviewing code that reaches the PolicyEngine Public API
  (api.policyengine.org) from a dashboard, tool, backend, Modal app, Vercel function or CI
  job. The Public API serves only PolicyEngine's servers: pages call www.policyengine.org's
  dashboard API through @policyengine/api-client, and servers send their own Auth0
  client-credentials token. Covers the rules, the dashboard operations, polling, allowed
  origins, cached server tokens, getting a client, local development and previews, asking for a
  new operation, and 401/403/429/503.
  Triggers: api.policyengine.org, Public API, dashboard API, @policyengine/api-client, household
  calculate from the browser, economy comparison polling, NEXT_PUBLIC_API_URL, VITE_API_URL,
  Auth0 client credentials, server token, internal_api:access, Authentication is
  required, CORS error from the API.
  NOT for: Python analysis (policyengine skill) or the Public API's own endpoints and code
  (policyengine-api).
metadata:
  category: apps
---

# Reaching the Public API from dashboards and servers

The Public API (`PolicyEngine/policyengine-api`, https://api.policyengine.org) is callable
only by PolicyEngine's own servers: it answers every request without a server credential with
401, except `GET`/`HEAD /health`, `GET /v2/openapi.json` and CORS preflights. Anything in
browser code is public, so a page cannot hold that credential. Pages go through a server that
does.

## The rules

1. **Browser code never calls the Public API**: not `api.policyengine.org`, and not its Cloud
   Run addresses (`policyengine-api-….a.run.app`, `policyengine-api-staging-….a.run.app`,
   or a tagged revision's `…---policyengine-api-….a.run.app`). Browser code is everything that
   runs in the page: components, hooks, client modules, static exports and anything a bundler
   puts in the page.
2. **No Public API credential or address goes in a `NEXT_PUBLIC_*` or `VITE_*` variable.**
   Next.js and Vite copy those values into the page's JavaScript. That covers the Auth0
   client ID and secret, tokens, and the Public API's URL.
3. **One Auth0 client per calling server**, never shared between callers or copied into
   another repository. The client ID is how the Public API's records identify the caller.

## Which route to use

| Where the code runs | How it reaches the Public API |
|---|---|
| A dashboard page (browser) | www.policyengine.org's dashboard API, through `@policyengine/api-client` |
| A dashboard's precompute script (presets, fixed grids) | The same place as the page's live calculations, so both use one model release: on Pattern B, the dashboard API, with plain HTTPS requests and no credential, within the budget below ("From a dashboard's precompute script"); on Pattern C, the backend's pinned `policyengine` release in its own process. A precomputed-only dashboard uses the dashboard API, or the pinned package when policyengine-tools' model-version check allows it |
| A dashboard's own backend (Modal, Cloud Run, a Vercel function) | Runs `policyengine` in its own process and doesn't call the Public API (policyengine-tools, Pattern C). Only a backend that already has a client sends its token in `Authorization: Bearer` |
| Any other CI job or script | Its own Auth0 client, one token per job run |
| Python analysis or a notebook | The `policyengine` package (policyengine skill), not REST |

The dashboard API serves `us` and `uk` only. A dashboard for another country, such as Canada,
precomputes its results with that country's package (`policyengine-canada`) or, when it can't,
runs that package in its own backend (policyengine-tools, Pattern C).

If a backend exists only to relay one of the dashboard operations, drop it and call the
dashboard API from the page instead. Whether a dashboard needs a backend at all is settled by
the four options, checked in order, in policyengine-tools' "Data and backend patterns".

## From pages: the dashboard API

www.policyengine.org (`website/` in `PolicyEngine/policyengine-app-v2`) serves the operations
in the table below. Its server adds PolicyEngine's credential, so a dashboard needs none.
Household calculations, economy comparisons and the catalog reads run on API v2; only the
catalog reads keep API v2's own paths, after `/api/metadata/v2/`.

```bash
npm install @policyengine/api-client
```

`compareEconomy` takes the reform itself from `@policyengine/api-client` 0.3.0 on; versions 0.1
and 0.2 take the IDs of stored policies instead. npm's `^` range below 1.0 never moves to a newer
minor version, so a dashboard on `^0.1` or `^0.2` changes its range to `^0.3.0` before it calls
`compareEconomy` as below.

```ts
import {
  createPolicyEngineApiClient,
  EconomyComparisonTimeoutError,
  PolicyEngineApiError,
} from "@policyengine/api-client";

const policyengine = createPolicyEngineApiClient();

const household = await policyengine.calculateHousehold({
  country: "us",
  household: {
    people: { you: { age: { 2026: 40 }, employment_income: { 2026: 50000 } } },
    households: { your_household: { members: ["you"], household_net_income: { 2026: null } } },
  },
  policy: { "gov.irs.credits.ctc.amount.base[0].amount": { "2026-01-01.2100-12-31": 3000 } },
});

const impact = await policyengine.compareEconomy(
  {
    country: "us",
    region: "us",
    year: 2026,
    reform: { "gov.irs.credits.ctc.amount.base[0].amount": { "2026-01-01.2100-12-31": 3000 } },
  },
  { onProgress: (answer) => console.log(answer.status) },
);

const { variables } = await policyengine.getVariables("us");
const { version } = await policyengine.getMetadata<{ version: string }>("uk");
```

| Operation | Request | Answer |
|---|---|---|
| `POST /api/household/calculate` | JSON `{country, household, policy?}`; `policy` is parameter changes, current law when omitted | `{status, message, result}`, as API v1's `/{country}/calculate` answered; `calculateHousehold` resolves with `result` |
| `POST /api/economy/compare` | JSON `{country, region, year, reform, baseline?}`; no `baseline` means current law | 201 `{report, run}`: the IDs of API v2's report and of the run that calculates it |
| `GET /api/economy/compare` | Query `country`, `report`, `run`, each exactly once, with the IDs the start gave | `{status: "computing" \| "ok" \| "error", message, result}`, `result` being API v2's economy result once `status` is `ok`; never cached. `compareEconomy` sends the start, reads until the comparison finishes and resolves with `result` |
| `GET /api/metadata/{country}` | — | `{status, message, result}`, cached by browsers for an hour (`max-age=3600`). A page reads only `result.version`, the country package version API v1 runs |
| `GET /api/metadata/v2/{path}` | `path` is one of API v2's five catalog reads below, with the query `country_id` (`us` or `uk`) | API v2's answer unchanged: `{status, message, result}`, or the search file itself, cached by browsers and Vercel's CDN for an hour |

| Catalog read (`path`) | Other query parameters | Client function | It resolves with |
|---|---|---|---|
| `model-catalog/variables` | — | `getVariables(country)` | a `CatalogVariables`, whose `variables` lists every variable of the model, with its entity, label and unit |
| `parameters/children` | `parent_path`, `offset`, `limit` | `getParameterChildren(country, parentPath)` | a list of `CatalogParameterChild`: what is directly in one folder of parameters, such as `gov.irs.credits`, its folders and its parameters, without values; `""` is the top level. It sends as many requests as the folder needs, 500 children each |
| `model-catalog/parameters` | `name`, 1 to 100 times | `getParameters(country, names)` | a `CatalogParameters`, whose `parameters` lists the named parameters with their values under current law, and `missing_names` the names the model has no parameter for |
| `model-catalog/dynamic-parameters` | — | `getDynamicParameters(country)` | a `CatalogDynamicParameters`, whose `parameters` lists every dynamic parameter, such as a labour supply elasticity, with its values; the other reads leave these out |
| `parameters/search-file` | — | `getParameterSearchFile(country)` | a `ParameterSearchFile`, the name and label of every parameter under `gov`, for a search: about 24 MB for the US, 1 MB compressed |

- `country` is `us` or `uk`. An unknown body field (household calculation, economy-comparison
  start) or query parameter (economy-comparison read, `/api/metadata/v2/` reads) is refused
  with 400, a body whose `Content-Type` isn't JSON (`application/json` or
  `application/…+json`) with 415, and one that isn't valid JSON with 400.
- `reform` and `baseline` map each parameter path to its values keyed by a start and an end
  date joined by a dot (`{"gov.states.mo.tax.income.rates[1].rate": {"2027-01-01.2100-12-31":
  0.04}}`), as `policy` does for a household calculation. `reform` names at least one
  parameter. JSON has no infinite number and JavaScript writes `Infinity` as `null`, so an
  infinite value is sent as the text "Infinity" or "-Infinity". A parameter API v2 doesn't
  have, or a dynamic parameter (one that `getDynamicParameters` lists), is refused with 400
  naming it. A comparison names at most 500 parameters, in `reform` and `baseline` together.
  `year` is four digits; `region` is `us`, `uk` or one of API v2's sub-national region codes,
  such as `state/mo`, at most 200 characters.
- `household` keys each value by its year (`age: { 2026: 40 }`), by months of that year
  (`"2026-01"`), or by the eternity period (`ETERNITY`), as in the example above; read
  variable and parameter names with `getVariables` and `getParameterChildren`. A household
  given only plain values names no year and is calculated for the current calendar year, so a
  dashboard for a set year keys its values by that year. `policy` gives each parameter's values by period.
- `POST /api/household/calculate` calculates on API v2's `/v2/household-calculations`: the
  website's server submits the household and reads the calculation until it finishes, for up
  to 10 minutes. It calculates one year, so a household is refused with 400 when its values
  name several years, a period other than a year, months of it or the eternity period,
  periods of different kinds for one variable, an empty period object, an axis `period` that
  isn't a year, or a year outside 1900 to 2200, or when a period's value isn't a string, a
  number, a boolean or null; one that names no year is
  calculated for the current calendar year. It adds no
  variables the household leaves out: ask for each output by naming it on its entity
  with `null` for the year (`income_tax: { 2026: null }`); a plain `null` comes back uncalculated. To vary an input for a chart, send
  one household with `axes` (`[[{ name: "employment_income", period: "2026", min: 0, max:
  200000, count: 41 }]]`) and its value `null`; each output comes back as a list over the
  points. Never send one calculation per point: the limit is 30 a minute.
- Each method takes `{ signal }` to cancel. The result type of `calculateHousehold`,
  `compareEconomy` and `getMetadata` is a type argument (`calculateHousehold<MyHousehold>(…)`),
  not checked at run time; the five catalog functions have types of their own, which the
  package exports.

**Polling.** `compareEconomy` sends the start once; a start that isn't answered with 201,
429 included, is thrown at once, as `calculateHousehold` does. It then reads the comparison
every 5 seconds until `status` is `ok`, and gives up after 30 minutes with
`EconomyComparisonTimeoutError`. After a 429 it waits for `Retry-After`, or 60 seconds
(`RATE_LIMIT_WAIT_MILLISECONDS`, the firewall's window) when there is none, but never less
than one interval or one second, and keeps polling. A page on another origin cannot read the
firewall's 429 (see rate limits below), so there polling stops with `status` `null`. After a
502, 503 or 504 it waits for `Retry-After`, or one interval, and the fourth such failure since
the last answer ends polling. A comparison that failed answers HTTP 200 with
`status: "error"` and the reason in `message`, and is thrown at once as a
`PolicyEngineApiError` with `status` 200; reading it again gives the same answer. Keep
`intervalMilliseconds` at a few seconds.

**Where pages may call it from.** The client's default `baseUrl` is
`https://www.policyengine.org`. The dashboard API answers browser requests from:
- pages on www.policyengine.org itself, which is how dashboards served through the website's
  rewrites (`website/src/data/appZoneRoutes.ts`) reach it: same origin, no CORS;
- `http://localhost` and `http://127.0.0.1` on any port;
- the PolicyEngine team's Vercel hosts, `*-policy-engine.vercel.app`: its previews and each
  project's `<project>-policy-engine.vercel.app` host;
- each dashboard's own `*.vercel.app` host named in `appZoneRoutes.ts`.

Every other origin gets 403, "Pages on this origin may not call the dashboard API.", and the
request never reaches the Public API. Allowed request headers are `Content-Type`,
`Authorization` and `PolicyEngine-Unauthenticated-User`; the client sends no cookies
(`credentials: "omit"`).

**Serve a new dashboard through a www.policyengine.org rewrite.** Add its rewrite to
`appZoneRoutes.ts` (policyengine-tools, "Multizone integration") and deploy that change
before, or with, the first release whose pages call the dashboard API. Pages served through
the rewrite are then same-origin on www.policyengine.org, and the dashboard's own
`*.vercel.app` host is allowed automatically. A dashboard served only from somewhere else (a
Modal URL, a custom domain, or a `*.vercel.app` host that `appZoneRoutes.ts` doesn't name and
that doesn't end in `-policy-engine.vercel.app`) gets 403, which the browser shows as a CORS
error, until its exact host is added to the dashboard API's allow list in
`website/src/lib/dashboardApi/cors.ts` in PolicyEngine/policyengine-app-v2 and that change is
deployed. The allow list takes only exact host names, never a pattern such as `*.vercel.app`
or `*.modal.run`, because anyone can deploy there.

The order matters only for the shorter host. A project's `<project>-policy-engine.vercel.app`
host is allowed from its first deploy, so a page opened there works before the rewrite exists;
`/deploy-dashboard` relies on that when it deploys first and adds the rewrite afterwards. Its
`<project>.vercel.app` host, or any other alias, is refused until the rewrite naming it is
deployed, so a release that sends readers to that host needs the rewrite first.

**Rate limits.** www.policyengine.org's Vercel firewall limits each IP address in
fixed 60-second windows, counted per Vercel region: 30 household calculations, 120
economy-comparison starts and reads, and 300 metadata reads, the catalog reads included.
Everyone behind one address, such as an office network, shares them. Over a limit the
firewall answers before the dashboard API runs: 429, text/plain "Too Many Requests", no `Retry-After` (so `retryAfterSeconds` is `null`)
and no CORS headers. A page on www.policyengine.org reads that 429; a page on another origin,
such as `http://localhost` in development, gets a network failure (`status` `null`). Requests
are accepted again when the window ends. Calculate on a user's action or after a debounce, not
on every keystroke.

**Stay at half of each limit.** Design a page so one person's normal use takes at most 15
household calculations, 60 economy-comparison starts and reads, and 150 metadata reads in any
minute. Everyone behind one address shares the limits, so the rest is theirs.
When a calculation is refused for the limit anyway (429 on www.policyengine.org, `status`
`null` elsewhere), keep the last answer on screen and say that everyone on the same network,
such as a workshop or an office, shares a limit on calculations a minute, and that the page can
calculate again within a minute. Don't send the calculation again until then.

- Make one household calculation per user action where you can: put every charted input in
  `axes` in that one call (separate inner lists give a grid over two inputs), and ask for each
  year's outputs in the same household.
- Keep answers in the page, and don't calculate again for inputs that haven't changed.
- Precompute fixed households, such as presets, and comparisons of fixed policies. A page
  that also calculates live through the dashboard API computes its presets through the
  dashboard API too, so both use the same model release ("From a dashboard's precompute
  script", below).
- `compareEconomy` reads every 5 seconds, which is 12 reads a minute for each comparison in
  progress, and its start counts with them. So run at most four comparisons at once, and one
  where you can: four send 52 requests in their first minute, and five would send 65.
- Load only the parameters a page shows: one folder of parameters at a time with
  `getParameterChildren`, the values of the parameters shown with `getParameters`, and the
  search file only when a visitor searches. Take the names and labels a page needs at build
  time where it can.

A feature that can't fit this budget, even with `axes`, is precomputed; only one that can't be
precomputed goes to the dashboard's own backend (policyengine-tools, "Data and backend
patterns").

**From a dashboard's precompute script.** On Pattern B, and on a precomputed-only dashboard
unless policyengine-tools' model-version check lets its script run the pinned package, a Python
script that builds a dashboard's presets or fixed grids at build time calls the same dashboard
API, so its results match what the page calculates live. On Pattern C it runs the backend's
pinned `policyengine` release instead (the route table above). It sends no credential and no `Origin` header, which the dashboard API accepts
from servers. This path is only for a dashboard's own build-time presets and grids. Any other
script, especially a larger or recurring one, gets its own client ("Getting a client", below).
Keep it within the budget: one calculation per preset or grid slice, with the slice's charted
input in `axes`, at most 15 a minute, and a wait for the next window after a 429. Run a long
sweep from CI rather than from an office network, whose limit everyone there shares while it
runs:

```python
import time

import requests

HOUSEHOLD_CALCULATION = "https://www.policyengine.org/api/household/calculate"


def calculate_household(country: str, household: dict, policy: dict | None = None) -> dict:
    """One household calculation through the dashboard API, the model the page uses."""
    body = {"country": country, "household": household}
    if policy:
        body["policy"] = policy
    while True:
        # The route waits up to 10 minutes for API v2's calculation and runs for at most 800 s.
        response = requests.post(HOUSEHOLD_CALCULATION, json=body, timeout=900)
        if response.status_code == 429:
            time.sleep(60)  # this minute's limit is used up; never retry at once
            continue
        response.raise_for_status()
        time.sleep(4)  # at most 15 calculations a minute
        return response.json()["result"]
```

Fixed comparisons of a reform with current law work the same way. Send
`POST https://www.policyengine.org/api/economy/compare` with JSON
`{country, region, year, reform}` (the rules under the table above), giving its request a time
limit longer than the start can take, about 110 seconds, then read
`GET https://www.policyengine.org/api/economy/compare?country=&report=&run=` with the `report`
and `run` its answer gives. After a 429 to the start, wait 60 seconds and send it again. Poll
the way `compareEconomy` does for pages: read every 5 seconds until `status` is `ok`, and give
up after 30 minutes; after a 429, wait for `Retry-After`, or 60 seconds when there is none;
after a 502, 503 or 504, wait for `Retry-After`, or 5 seconds, and stop after the fourth in a
row; and stop at once on `status: "error"`, because reading a failed comparison again
gives the same answer. A loop that only waits for `ok` keeps reading a failed comparison until
the job's time limit, which is six hours by default on GitHub Actions.

## From servers: your own Auth0 client

A server (a PolicyEngine service, a CI job, or a dashboard backend that already has a client)
calls the Public API directly with an Auth0 client-credentials token. A new dashboard's backend
doesn't: it runs `policyengine` in its own process (policyengine-tools, Pattern C) and needs no
client. The token comes from the Public API's own tenant:

| | Production | Staging |
|---|---|---|
| Auth0 tenant (`POLICYENGINE_API_AUTH0_DOMAIN`) | `policyengine-api.uk.auth0.com` | `policyengine-api-staging.uk.auth0.com` |
| Audience (`POLICYENGINE_API_AUTH0_AUDIENCE`) | `https://api.policyengine.org/` | `https://staging-api.policyengine.org/` |
| Public API (`POLICYENGINE_API_URL`) | `https://api.policyengine.org` | the staging Cloud Run service, given with the client |

The token request is `POST https://<tenant>/oauth/token` with JSON
`{"grant_type": "client_credentials", "client_id": …, "client_secret": …, "audience": …}`.
Send the answer's `access_token` as `Authorization: Bearer <token>` on every request.
A client token from the sign-in tenants (`auth.policyengine.org`,
`policyengine-dev.uk.auth0.com`) is refused with 401.

Other headers, when a server acts for a browser:
- a signed-in user's Auth0 token goes in `PolicyEngine-User-Authorization: Bearer <token>`,
  never in `Authorization`;
- `PolicyEngine-Unauthenticated-User: <uuid>` is passed on unchanged;
- send at most one of each; two `Authorization` headers are refused.

**Cache the token across instances.** Tokens last 24 hours, and Auth0 counts the
machine-to-machine tokens it issues per tenant per month. Never request a token per request.
Without a shared store each instance requests one when it starts, which is fine for a few
long-lived instances (a Cloud Run service with a low maximum) but not where instances start
often, such as Modal containers:
- **Python (Modal, Cloud Run, scripts):** copy `templates/public_api_token.py`. It keeps the
  token in memory and, when given one, in a store the instances share (a `modal.Dict` on Modal;
  any object with `get` and item assignment), replaces it five minutes before it expires,
  raises a 401 without requesting another token, and never follows a redirect. Its docstring
  has the Modal wiring.
- **Vercel functions:** keep it in Vercel Runtime Cache, as app-v2's
  `packages/public-api-forwarding/src/accessToken.ts` does:

  ```ts
  import { getCache } from "@vercel/functions";

  type CachedToken = { accessToken: string; refreshAtMilliseconds: number };
  const tokenCache = getCache({ namespace: "policyengine-public-api" });

  const cached = (await tokenCache.get(cacheKey)) as CachedToken | null | undefined;
  if (!cached || Date.now() >= cached.refreshAtMilliseconds) {
    // Request a token; accessToken and expiresIn (seconds) come from Auth0's answer. Keep it
    // until five minutes before it expires, or halfway through a shorter life.
    const keepSeconds = expiresIn - Math.min(300, expiresIn / 2);
    const refreshAtMilliseconds = Date.now() + keepSeconds * 1000;
    await tokenCache.set(cacheKey, { accessToken, refreshAtMilliseconds }, { ttl: Math.max(1, Math.floor(keepSeconds)) });
  }
  ```

  The key is the tenant, audience and client ID, never the secret. Requests that arrive while a
  token is being fetched should wait for that one request.
- **CI:** request one token at the start of the job and reuse it for every request in the job.

Also:
- **Store the five variables in a secret store**, under the names app-v2 and the template use:
  `POLICYENGINE_API_URL`, `POLICYENGINE_API_AUTH0_DOMAIN`, `POLICYENGINE_API_AUTH0_AUDIENCE`,
  `POLICYENGINE_API_AUTH0_CLIENT_ID` and `POLICYENGINE_API_AUTH0_CLIENT_SECRET`. That is a Modal
  secret, Vercel environment variables (the secret marked sensitive), or GitHub Actions secrets
  and variables. Never the repository, never a `NEXT_PUBLIC_*` or `VITE_*` name.
- **Never follow redirects.** A followed 307 or 308 re-sends the token request's body, client
  secret included, to wherever it points, and Python's `urllib` also copies `Authorization` to a
  redirect's target. The template turns redirects off for both requests; in `fetch`, pass
  `redirect: "error"`.
- **Cache what does not change.** `/{country}/metadata` is about 10 MB compressed; read it once
  per deployment or hour, not per request.

### Getting a client

1. Ask for a client for your caller in a new issue in `PolicyEngine/policyengine-api`, in
   PolicyEngine's Slack, or both. Say which repository and service it is, which environments
   it needs (production, and staging if previews or local work call the Public API too), and
   whether it uses `/v2/team-reports`.
2. The Public API's maintainers create a machine-to-machine application in each tenant, with only the
   `client_credentials` grant and a grant for that tenant's audience.
3. They give the client's grant for that tenant's audience the permission
   `internal_api:access`. A server that creates, reads, changes or deletes team reports through
   `/v2/team-reports` also gets `team_reports:write`. Only then do they put the secret straight
   into your caller's secret store, so the server's first token already holds the permissions.
   A secret never goes in an issue, a chat message, a PR or a file. api.policyengine.org itself
   needs no setting change and no redeployment: the permissions are given in Auth0 alone.
4. Check it: `GET /health` with the token answers 200. The Public API checks a sent token on
   every route, including `/health`, so 401 "Authentication is required" there means the
   client's grant lacks `internal_api:access`, the client, tenant or audience is wrong, the
   token has expired, or the token was issued before the grant held the permission (step 5).
5. A token keeps the permissions its grant held when Auth0 issued it. A server that already
   holds a token from before its grant was given `internal_api:access` (or `team_reports:write`)
   drops it from everywhere it keeps it (memory, and any shared store or cache), so that its
   next request asks Auth0 for a new one, or waits up to 24 hours for it to expire. With the
   template, delete its entry from the shared store and restart the instances, as its
   docstring says.

## Local development and previews

- **Dashboard pages:** a dashboard on `http://localhost:<port>` or on its team preview
  (`*-policy-engine.vercel.app`) calls the production dashboard API at www.policyengine.org
  through CORS, with nothing to configure and no credential on the developer's machine. To try a
  change to the dashboard API before it is deployed, pass that website preview's URL as
  `baseUrl`; website previews call the Public API's staging service.
- **Servers:** production deployments use the production tenant, client and Public API;
  preview and development deployments use the staging tenant, a staging client and the
  staging service. On Vercel, set the five variables per environment (Production; Preview and
  Development), then run `vercel env pull .env.local` for local work, which writes the
  Development values. Vercel cannot mark Development values sensitive, so only staging values go
  there. On Modal, keep production and staging values in separate secrets.
- Never point a preview or a local run at the production Public API with the production client.

## Asking for a new dashboard operation

The dashboard API has exactly the operations above. Ask for a new one only when a page
needs a Public API route outside them, used unchanged, that other dashboards would plausibly
use too, such as the budget-window comparison. "Used unchanged" means the page sends inputs
the route already accepts and uses its answer as it comes back, with nothing computed on top.
Anything else they can't give is precomputed, fixed in the country package or the Public
API, or, last, the dashboard's own backend (policyengine-tools, "Data and backend patterns").
The Public API's model being older than the one you need is a reason for none of these
while the `policyengine` package's model bundle is updated weekly; policyengine-tools' "Data
and backend patterns" says how to check.

Adding one is a change to
`PolicyEngine/policyengine-app-v2`: a route under `website/src/app/api/` and its check in
`website/src/lib/dashboardApi/operations.ts`, a method in `packages/api-client`, and a new
release of `@policyengine/api-client`. Ask for it in a new issue in
`PolicyEngine/policyengine-app-v2`, in PolicyEngine's Slack, or both, naming the Public API
call it maps to, the request and answer shapes the dashboard needs, how often a page calls it, and whether its answers can be
cached. Until it ships, do not call the Public API from the page as a stopgap; precompute the
data.

## Errors

`@policyengine/api-client` throws `PolicyEngineApiError` with `status` (`null` when no answer
could be read), `message`, `body` and `retryAfterSeconds`. The dashboard API's own errors are
`{"status": "error", "message": …, "result": null}`; the Public API's 401 and 503 bodies have
`status` and `message` only. Read `message`.

| Status | From | Meaning | What to do |
|---|---|---|---|
| 400 | Dashboard API | A missing or unknown field, a malformed value, or a reform naming a parameter API v2 doesn't have | Fix the request; `message` names the field or the parameters |
| 400–599 | API v2, passed on | A request the dashboard API sent on to API v2, such as an economy comparison or a catalog read, that API v2 refused or failed. The dashboard API passes on API v2's status, JSON body and `Retry-After` unchanged: for example 404 for a `run` that isn't the `report`'s, or 422 for a query value API v2 can't read | A 429: wait for `Retry-After`, or 60 seconds when there is none, before sending again. A 401 or 403: API v2 refused the website's own credential, as in the Public API's 401 row; show an error and don't retry. Another status below 500: fix the request from the error's `body`. 500 or more: retry later with back-off, after `Retry-After` when there is one |
| 401 | Public API | `{"status":"error","message":"Authentication is required"}` with `WWW-Authenticate: Bearer`. Usually the server's own token: an invalid or expired token, a client whose grant lacks `internal_api:access`, a token issued before its client's grant held `internal_api:access`, a client token from another tenant, two `Authorization` headers, or no server credential. A user route answers the same when the server forwards no user credential | Server: do not request another token, which would be refused too while the grant is unchanged and counts against the tenant's monthly allowance. On a user route, check first that the request forwarded the user's credential; otherwise check that the client's grant for that environment's audience holds `internal_api:access` and that the token's tenant and audience are that environment's. If the grant was corrected after the server's token was issued, drop that token ("Getting a client", step 5); otherwise report it. Page: the website's own credential failed; show an error, do not retry in a loop |
| 401 | Public API user routes | `WWW-Authenticate: Bearer error="invalid_token"` and "The bearer access token is invalid": the forwarded `PolicyEngine-User-Authorization` token is invalid or expired | Keep the server token; the user signs in again |
| 403 | Dashboard API | "Pages on this origin may not call the dashboard API." The page's origin is not allowed | Serve the page through its rewrite in `appZoneRoutes.ts`, or add its exact host to the allow list in `cors.ts`. A cross-origin page cannot read this answer: the browser reports a CORS error and the client throws with `status` `null` |
| 403 | Public API user routes | A forwarded `PolicyEngine-User-Authorization` token is a machine-to-machine token, not a user's | Forward only a signed-in user's own token there |
| 403 | `/v2/team-reports` | "This resource requires a server credential with the team_reports:write permission": the caller is not a server whose token holds `team_reports:write` | Ask for the permission on the client's grant ("Getting a client", step 3), then drop the stored token (step 5) |
| 404 | Dashboard API | An unknown country in `/api/metadata/{country}`, or an unknown catalog read in `/api/metadata/v2/{path}` | Use `us` or `uk`, and one of the five catalog reads |
| 415 | Dashboard API | The body's `Content-Type` is not JSON | Send `Content-Type: application/json`; the client does |
| 429 | Dashboard API firewall | "Too Many Requests" as text/plain, with no `Retry-After` and no CORS headers: one IP address passed a per-minute limit | Wait for the 60-second window to end before sending again; never retry at once. On another origin (localhost) the page sees a network failure with `status` `null` instead, so treat repeated `null` statuses during heavy use the same way |
| 429 | The Public API's load balancer | Too many requests from one IP address, not JSON | Server: wait `Retry-After` when present, otherwise back off (5 s, then doubling). Requests with a bearer token skip its per-address limits on `/{country}/metadata`, `/{country}/calculate` and `/{country}/calculate-full` |
| 502 | Dashboard API | The website could not get its credential, the back end could not be reached, answered with a redirect, gave a success answer that couldn't be read, or refused to read a household calculation it had accepted | Retry later with back-off |
| 503 | Public API | `{"status":"error","message":"Authentication is unavailable"}`: it could not check the token (Auth0's signing keys unreachable, or its own settings) | Keep the token; retry with back-off. It is not a refusal of the client |
| 503 | Dashboard API | Its own settings are missing or incomplete, for example on a website preview | Not retryable; report it to the website's maintainers |
| 504 | Dashboard API | The back end did not finish in time (10 minutes for a household calculation on API v2, 40 s for each request a comparison start or read sends to API v2, and 100 s for all of them together, 60 s for metadata) | Retry later with back-off. A household calculation has already waited 10 minutes, so a page shows the failure instead of retrying it |

## Related skills

- policyengine-api — the Public API's endpoints, and API v2's household calculations
- policyengine-tools — building and embedding a standalone tool; its data patterns
- policyengine-app — policyengine.org itself, including `appZoneRoutes.ts`
- policyengine-cloud-costs — Modal and Cloud Run settings and secrets for a backend
