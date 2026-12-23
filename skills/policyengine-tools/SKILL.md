---
name: policyengine-tools
description: |
  Load when building a standalone PolicyEngine interactive tool, calculator, or dashboard
  that deploys to Vercel and embeds into policyengine.org as a Next.js multizone.
  Covers the required stack (Next App Router + Tailwind v4 + @policyengine/ui-kit + bun),
  multizone zone config (basePath/assetPrefix, host rewrites, apps.json), Modal backends
  (gateway + worker + polling), chart patterns, and the dual-mode SEO strategy.
  Triggers: new tool, standalone calculator, dashboard, embed in policyengine.org, multizone,
  basePath, assetPrefix, appZoneRoutes, Modal backend, scale to zero, vercel --scope
  policy-engine, ui-kit theme.css, recharts colors.
  NOT for: developing policyengine.org itself (use policyengine-app), token values
  (policyengine-design), or how a page or backend reaches api.policyengine.org
  (policyengine-api-access).
metadata:
  category: apps
---

# PolicyEngine standalone tools

How to build calculators, dashboards, and visualizations that deploy independently to Vercel
and slot into **policyengine.org** as Next.js multizones. New tools are their own repos; the
host (`policyengine-app-v2/website/`) proxies a URL path to each tool's Vercel deployment.

## Required stack

- **Next.js (App Router)** — not Pages Router, not Vite as the app bundler (Vite only backs
  Vitest). `next.config.ts` + `app/` with `layout.tsx` + `page.tsx`, TypeScript.
- **Tailwind v4, CSS-first** — no `tailwind.config.{ts,js}`. `globals.css` is exactly:
  ```css
  @import "tailwindcss";
  @import "@policyengine/ui-kit/theme.css";   /* both required; Tailwind must come first */
  ```
- **PostCSS is required for Next** — create `postcss.config.mjs` with
  `{ plugins: { "@tailwindcss/postcss": {} } }` and install `@tailwindcss/postcss` + `postcss`
  as devDeps. (A Vite tool uses the `@tailwindcss/vite` plugin instead and needs no PostCSS
  config.) The theme.css header itself states `@tailwindcss/postcss` is mandatory — the older
  "no postcss.config" guidance was wrong.
- **`@policyengine/ui-kit`** (`bun add @policyengine/ui-kit`) — use its components before
  building your own. See policyengine-design for the full 0.4.0 export list.
- **bun** for everything (`bun install`, `bun run build`, `bunx`; `bun.lock` committed).
- **Vercel** deploy under the `policy-engine` scope. Static-only tools may use
  `output: 'export'`; tools with a Modal backend stay server-rendered.

Scaffold: `bunx create-next-app@latest my-tool --ts --app --tailwind --eslint --import-alias "@/*"`,
then `bun add @policyengine/ui-kit` and set up `globals.css` as above.

## ui-kit components (verified 0.4.0)

Prefer these over hand-rolled equivalents; import from `@policyengine/ui-kit`:

| Need | Component |
|---|---|
| Page shell / layout | `DashboardShell`, `SidebarLayout`, `SingleColumnLayout`, `InputPanel`, `ResultsPanel`, `Stack`, `Group`, `Container` |
| Header + footer | `Header`, `Footer` (Header props: `navItems`, `logoSrc`, `linkComponent`, `countries` — **not** `variant`/`navLinks`) |
| Inputs | `CurrencyInput`, `NumberInput`, `SelectInput`, `CheckboxInput`, `SliderInput`, `InputGroup` |
| Primitives | `Button`, `Card`, `Badge`, `Tabs`, `Dialog`, `Select`, `Tooltip`, `Alert`, `Switch`, `SegmentedControl`, … |
| Display | `MetricCard`, `SummaryText`, `DataTable`, `PolicyEngineWatermark` |
| Charts | `ChartContainer`, `PEBarChart`, `PELineChart`, `PEAreaChart`, `PEWaterfallChart` |
| Maps | `USDistrictChoroplethMap`, `UKConstituencyChoroplethMap`, `HexagonalMap`, `HouseholdGraph` |
| Utils | `formatCurrency`, `formatPercent`, `formatNumber`, `cn`, `logos` |

Only build custom when nothing above fits. `getCssVar()` does not exist — SVG accepts `var()`.

## Multizone integration

The host proxies a path to your tool via `rewrites` in
`policyengine-app-v2/website/next.config.ts`. `basePath` governs **route URLs**;
`assetPrefix` governs **static asset URLs** (`_next/static/*`). Pick the zone pattern from
how many public paths the zone owns:

- **Path-mounted** (one public path matching the kebab repo name): `basePath: '/us/my-tool'`.
  Server-rendered builds need no `assetPrefix` — `basePath` scopes `_next/static` automatically.
- **Root-served** (multiple public paths, e.g. `/us/api` + `/uk/api`): no `basePath`; set
  `assetPrefix: '/_zones/<repo-name>'` so assets don't collide with the host.

Host rewrite (in `beforeFiles`, so it beats the dynamic `[slug]` route), hardcoded to the
zone's **production Vercel URL**:

```ts
{ source: '/us/my-tool',        destination: 'https://my-tool.vercel.app/us/my-tool' },
{ source: '/us/my-tool/:path*', destination: 'https://my-tool.vercel.app/us/my-tool/:path*' },
```

**Static-export zones** (`output: 'export'`) need three coordinated pieces — omit any and
that environment 404s its JS/CSS:

1. Zone `next.config.mjs` exports a **function** and phase-gates the prefix so `next dev`
   still resolves assets: `assetPrefix: phase === PHASE_DEVELOPMENT_SERVER ? undefined : '/_zones/my-tool'`,
   plus `output: 'export'`, `basePath`, `trailingSlash: true`.
2. Zone `vercel.json` with `"framework": null` (the Next preset silently drops `vercel.json`
   rewrites), explicit `buildCommand`/`outputDirectory: "out"`, `"trailingSlash": true`, and
   self-rewrites mapping basePath routes + `/_zones/<repo>/_next/*` onto the export root. Use
   regex `:path(.*)` (not `:path*`) so trailing-slash URLs match.
3. Host asset rewrite: `{ source: '/_zones/my-tool/:path*', destination: 'https://my-tool.vercel.app/_zones/my-tool/:path*' }`.

Mandatory rules:

- **Cross-zone navigation uses `<a>`, not `next/link`** — client-side routing breaks across zones.
- **Favicon via the file convention** — drop `app/icon.png` (and `app/apple-icon.png`, PNG
  only, 180×180). Next auto-prefixes the basePath. Do **not** use `metadata.icons` URLs; they
  are not basePath-prefixed and 404 under multizone.
- Render shared chrome from ui-kit (`Header`/`Footer`) so the zone looks native.
- App-specific provenance (policyengine.py version, static-estimate caveats) belongs in the
  tool's methodology footnote, never the shared header/footer.

### Deployment gotchas

- **Vercel auto-assigns a non-deterministic URL suffix** (e.g. `marriage-zeta-beryl.vercel.app`).
  Read the actual URL after first deploy and hardcode *that* in the host rewrite / apps.json —
  never guess it.
- **Deployment Protection returns 401.** Custom aliases can inherit protection; use the
  auto-assigned production `*.vercel.app` URL as the rewrite/iframe source, and disable
  Deployment Protection for the project if the host proxy gets 401s.
- Deploy with `vercel --prod --scope policy-engine`. If `package.json` is in a subdir, set the
  Vercel project Root Directory in the dashboard — don't fight it with a root `vercel.json`
  `cd subdir &&` command (the framework detector fails: "No Next.js version detected").

### Legacy iframe embedding

Only for legacy tools and the `obbba-iframe` / `custom` apps.json types — new tools use
multizone. Register in `policyengine-app-v2/website/src/data/apps.json` (`type`, `slug`,
`title`, `source` = auto-assigned Vercel URL, `countryId`, and for `displayWithResearch`:
`image`, `date`, `authors`). Embedded tools read country from the injected hash
(`const isEmbedded = window.self !== window.top`; `#country=uk`) and point share URLs at
`policyengine.org/{country}/{slug}`, not the Vercel URL.

## Data and backend patterns

Never paste ad-hoc computed numbers into source. Always: Python script → data file
(JSON/CSV) → frontend imports it. The data file holds model outputs for the scenarios
shown (and arithmetic on those runs, such as reform minus baseline), plus clearly labelled
external comparators; the pipeline and the frontend never scale, interpolate or extrapolate
results to cover scenarios that were not run (see "Every reported number is a
model run" in the `policyengine` skill).

**Choosing a pattern.** Check these in order for each feature the page computes at run time,
and take the first that fits. The dashboard uses the highest-numbered one any feature needs,
so precomputed presets next to a free-input household calculator make it B.

1. **A, precomputed files (`precomputed`, `precomputed-csv`)**, when the inputs are a small,
   fixed set known before deploying: three named bills, five preset households, a few slider
   steps.
2. **B, the dashboard API (`policyengine-api`)**, when its operations give each result as
   they are: a household under current law or a parameter reform, with every charted input
   varied by `axes` in the same call; a parameter reform compared with current law across
   the economy, for one year and region, with API v2's economy result; the country's
   variables, parameters and parameter values.
3. **A new dashboard operation** (policyengine-api-access), when the page needs a Public API
   route outside them, used unchanged, that other dashboards would want too, such as the
   budget-window comparison. "Used unchanged" means the page sends inputs the route already
   accepts and uses its answer as it comes back, with nothing computed on top. Precompute
   until it ships.
4. **C, the dashboard's own backend (`custom-modal`)**, for what is left: outputs specific to
   this dashboard that the dashboard API's economy result doesn't include and precomputing can't
   cover, such as custom income brackets for a reform the user designs, or a dataset the
   Public API doesn't serve. It runs `policyengine` in its own process and doesn't call the
   Public API, so it needs no Auth0 client.

**Fix gaps where they are, not in a dashboard backend:**
- A structural reform (new variables or formulas) goes into `policyengine-us` or
  `policyengine-uk` as a contributed reform switched on by a `gov.contrib.…` parameter, as
  many dashboards' reforms already are. The dashboard then uses B once the Public API's model
  includes it.
- Something general the Public API can't do yet, such as an output many dashboards would use
  or a kind of parameter change it refuses, is a change to the Public API.
- A server a page needs for something other than PolicyEngine results, such as an LLM call or
  sending email, doesn't move its PolicyEngine calculations off the dashboard API.

**When the Public API's model is older than the release the dashboard needs** (the dashboard
API's household calculations and economy comparisons run on API v2, on the .py version API v1
is deployed with: the `policyengine` package release API v1 pins. `GET /api/metadata/{country}`
gives that release's country package version as `result.version`), check whether the
`policyengine` package's model bundle is updated weekly yet. The bundle is the
`policyengine-us` and `policyengine-uk` versions each `policyengine` release pins in its
`models` extra; the Public API runs the bundle its `policyengine` pin names. List the
`policyengine` releases on PyPI in upload order and read each one's `requires_dist`
(`https://pypi.org/pypi/policyengine/<version>/json`). The bundle is updated weekly when both
hold:
- in each of the four 7-day periods ending today, a release raised the pin for the
  dashboard's country above every earlier release's pin (releases that lower it don't count,
  such as a fix released from an older branch); and
- the Public API keeps up: the release the dashboard API's metadata reports
  (`result.version`) is no older than the highest pin among releases uploaded at least seven
  days ago.

What follows:
- If the bundle is updated weekly, the model version is not a reason for C: build on B and say
  which model release the dashboard waits for.
- If it isn't, the dashboard may use C, running the release it needs, and a precomputed
  dashboard's script may run that release with the `policyengine` package instead of calling
  the dashboard API. The plan says the check found no weekly updates and names the release the
  dashboard needs. Once the check passes, a dashboard on C moves to B, and a precomputed
  dashboard stays precomputed while its script goes back to the dashboard API.

**Not a reason for C:** a feature coming close to a rate limit. Keep it within the budget in
policyengine-api-access, and precompute what can't fit.

The patterns:

- **A — Precomputed JSON/CSV**: finite scenarios (legislative trackers, static analyses). A
  `scripts/*.py` microsimulation writes to `public/data/`; the frontend imports it. Zero
  latency, works offline.
- **B — the dashboard API** (`@policyengine/api-client`): household-level calc across
  user-entered income/family/state, plus comparing a reform across the economy, and the
  country's variables, parameters and parameter values. The page calls www.policyengine.org's
  dashboard API (`POST /api/household/calculate`, `POST` then `GET /api/economy/compare`,
  `GET /api/metadata/{country}`, and `GET /api/metadata/v2/{path}` for the catalog reads of
  variables and parameters), whose server adds
  PolicyEngine's credential and sends economy comparisons, catalog reads and household
  calculations to API v2. Always up to date; network latency. Never call the Public API
  (api.policyengine.org) from the page. See policyengine-api-access for the operations,
  polling, allowed origins and errors, and the household shapes.
- **C — Custom Modal backend**: number 4 above only, not structural reforms, which go into the
  country package instead; the dashboard API's economy comparison already covers a parameter
  reform's economy-wide effect. It runs `policyengine` in its own process and doesn't call the
  Public API, so it needs no Auth0 client. Pattern below.

### Pattern C: Modal gateway + worker + polling

Society-wide microsims exceed Modal's ~150 s gateway timeout, so use non-blocking job submit +
poll. Two resource profiles: a **cheap always-on gateway** (HTTP routing only, no policyengine
dep) and **expensive workers that scale to zero**.

Four files keep module-level imports safe (policyengine/pydantic only exist inside the Modal
image, not at import time):

| File | Module-level imports | Role |
|---|---|---|
| `backend/_image_setup.py` | none (imports inside the fn body) | `snapshot_models()` run at image build for fast cold starts |
| `backend/simulation.py` | top-level `policyengine` (population) + `policyengine_us`/`_uk` `Simulation` (household) — captured in the snapshot | pure business logic, no Modal |
| `backend/app.py` | only `modal` | worker functions |
| `backend/modal_app.py` | `modal`, `fastapi`, `pydantic` | lightweight gateway |

Worker functions scale to zero by default (`min_containers=0`, no `keep_warm`), set
`max_containers`, and size `cpu`/`memory` from a measured run; the image snapshot
(`.run_function(snapshot_models)`) makes cold starts ~2 s. A US household calculation peaked at
1.4 GB (policyengine-us 2.18.0), so household workers start at `cpu=1.0, memory=2048`. A warm
window, a minimum or a large worker is fine when declared with a `# cost-ok:` comment: see the
policyengine-cloud-costs skill for the defaults, the README cost plan and the checker.

```python
# backend/app.py — workers
import modal
from _image_setup import snapshot_models
app = modal.App("my-tool-workers", tags={"project": "my-tool"})  # tag every app of the tool, so its bill adds up in one query
image = (modal.Image.debian_slim(python_version="3.11")
         .pip_install("policyengine[us]==X.Y.Z", "pydantic")   # top-level release (>=5.0.1): pins matched country model + certified data bundle
         .run_function(snapshot_models)
         .add_local_file("backend/simulation.py", remote_path="/root/simulation.py"))

# Population run: replace the TODO declaration with the measured peak before merging
# (the cost checker warns until then). Modal bills the higher of request and use.
@app.function(
    image=image,
    cpu=2.0,  # a simulation runs on one thread; a statewide worker has run on 2 cores
    memory=32768,  # cost-ok: RS1 TODO measured peak memory plus a fifth
    timeout=3600,
    max_containers=4,
    min_containers=0,
)
def compute_statewide(params: dict) -> dict:
    from simulation import run_statewide
    return run_statewide(params)
```

Society-wide endpoints in `simulation.py` compute through the managed path — `import
policyengine as pe; sim = pe.us.managed_microsimulation(reform=...)` (same weighted
MicroSeries surface: `.calc()` US / `.calculate()` UK; provenance on
`sim.policyengine_bundle`) — never a directly-imported country-package `Microsimulation`,
whose default dataset can lag the certified bundle.
Household-level endpoints may use `from policyengine_us import Simulation`. Pre-cache the
certified dataset by constructing the managed microsim inside `snapshot_models()` (UK builds
need `HUGGING_FACE_TOKEN` — private dataset repo). Details: the `policyengine` skill.

```python
# backend/modal_app.py — gateway (spawn + poll)
import modal
from fastapi import FastAPI
app = modal.App("my-tool", tags={"project": "my-tool"})
web_app = FastAPI()

@web_app.post("/submit/{endpoint}")
def submit(endpoint: str, params: dict):
    fn = modal.Function.from_name("my-tool-workers", "compute_statewide")
    return {"job_id": fn.spawn(params).object_id}

@web_app.get("/status/{job_id}")
def status(job_id: str):
    from modal.functions import FunctionCall
    call = FunctionCall.from_id(job_id)
    try:
        return {"status": "ok", "result": call.get(timeout=0)}
    except TimeoutError:
        return {"status": "computing"}

@app.function(image=modal.Image.debian_slim().pip_install("fastapi", "pydantic"), memory=256)
@modal.asgi_app()          # full FastAPI app; use @modal.fastapi_endpoint for a single route
def fastapi_app():
    return web_app
```

The frontend submits then polls with a React Query hook (`refetchInterval` while
`status === "computing"`). Deploy footgun: **`unset MODAL_TOKEN_ID MODAL_TOKEN_SECRET`
before `modal deploy`** — a stale token env var silently deploys to the wrong workspace.
Deploy workers first (builds the snapshot), then the gateway; URL is
`https://policyengine--my-tool-fastapi-app.modal.run`. Set it as `NEXT_PUBLIC_API_URL` in
Vercel. Modal apps can silently disappear — if the frontend gets network errors, `curl` the
URL and redeploy on 404.

## Charts

Prefer ui-kit's chart components (`PEBarChart`, `PELineChart`, `ChartContainer`) — they own
round-tick and formatting logic. When hand-rolling Recharts:

- **Colors: pass `var(--chart-1)` … `var(--chart-5)` directly** to SVG `fill`/`stroke`; grid
  and chrome use `var(--border)` / `var(--foreground)`. Never hardcode hex.
- **Round ticks: set `niceTicks="snap125"` on every numeric `<XAxis>`/`<YAxis>`** (recharts
  ≥3.8 — a PolicyEngine-contributed prop; verify your resolved recharts version first, e.g.
  app-v2's lockfile still resolves 3.7.0 where the prop is silently ignored). `snap125` snaps
  tick steps to {1, 2, 2.5, 5}×10ⁿ for human-round labels; pair it with
  `domain={["auto", "auto"]}` because the default `[0, 'auto']` domain clamps the minimum and
  breaks tick calculation for data that doesn't start at 0. Below 3.8, control ticks with
  `tickFormatter`, `tickCount`, or an explicit `ticks={[…]}` array.
- **Tooltip**: set `separator=": "` (the default has a leading space).
- **Currency: sign before symbol** — `-$31`, never `$-31`. Use `Intl.NumberFormat` (or
  ui-kit's `formatCurrency`), never string concatenation:
  ```ts
  const fmt = (v: number) => v.toLocaleString("en-US", { style: "currency", currency: "USD", maximumFractionDigits: 0 });
  ```
- Wrap in `ResponsiveContainer` with an explicit height; `dot={false}` for dense lines.

See policyengine-design for the color tokens and the Plotly house style (maps/Python).

## SEO (dual-mode)

Most SEO is generic; the PolicyEngine-specific part is **dual-mode canonical**. A tool exists
at both its `*.vercel.app` URL and the `policyengine.org/{country}/{slug}` path. Set a single
`<link rel="canonical">` pointing at the **policyengine.org path** (the surface users, ads,
and Google should index) to avoid duplicate-content dilution. Under Next multizone the host
route is the public URL, so per-route `generateMetadata` (title, description, canonical, OG)
must be server-rendered — do not gate SEO tags on `isEmbedded`.

## Verification

`curl` 200 does not mean the app renders — `bun run build` is the compile check. Check
`lsof -i :<port>` before claiming the dev server runs. Before saying the page renders,
use a browser tool to inspect screenshots at desktop and phone widths and check the
console. Otherwise say rendering is unverified. Use sentence case on all UI text.
Add PR CI (`bun install`, lint, test, `bun run build`) before launch.

## Related skills

- policyengine-app — the host site (policyengine.org) and its multizone registry
- policyengine-design — ui-kit 0.4.0 components, tokens, chart colors, Plotly style
- policyengine-api-access — Pattern B's dashboard API, and server credentials for backends that call the Public API
- policyengine-api — the Public API's endpoints and household shapes
- policyengine (Python) — microsimulation for Pattern A/C data scripts
