---
name: policyengine-app
description: |
  Load when developing policyengine-app-v2 — the site served at policyengine.org.
  Covers the bun/turbo monorepo, the Next.js 15 App Router host in website/, the legacy
  Vite SPA in app/ being migrated, ui-kit + designTokens theming, multizone rewrites, and
  how the frontend calls the PolicyEngine API.
  Triggers: policyengine-app-v2, policyengine.org, app-v2, website host, App Router page,
  server component split, appZoneRoutes, multizone rewrite, designTokens, BASE_URL,
  household calc from the app, economy over baseline, calculator app, bun run build.
  NOT for: building a standalone embedded tool (use policyengine-tools), design tokens in
  isolation (policyengine-design), or the API server itself (policyengine-api).
metadata:
  category: apps
---

# PolicyEngine app v2

`PolicyEngine/policyengine-app-v2` is the frontend served at **policyengine.org**. It is
mid-migration: a **Next.js 15 App Router host lives in `website/`** and is the live apex,
while a **legacy Vite SPA in `app/`** still owns the calculator surface and is being ported
page by page. Verify the current stack from `package.json` files before trusting any summary
— this repo moves fast.

## Monorepo layout

Bun workspaces + Turbo (`packageManager: bun@1.2.21`, root `turbo.json`). Workspaces:
`packages/*`, `app`, `website`, `calculator-app`.

| Path | What | Bundler |
|---|---|---|
| `website/` | `@policyengine/website` — Next.js 15 App Router **host** (live apex, marketing/research/tools) | Next 15 + Turbopack |
| `app/` | `policyengine-app-v2` — legacy Vite SPA (calculator: policies, households, reports, simulations) | Vite 6 |
| `calculator-app/` | standalone calculator workspace | Vite |
| `packages/` | shared workspace packages | — |

Root scripts run through Turbo: `bun run build` → `turbo run build`; `bun run dev` runs the
Next host (`scripts/dev-server-next.mjs`); `bun run dev:legacy` runs the Vite app.

## Tech stack (verified from package.json)

There is **no third-party component framework** — UI is built from radix-ui primitives plus
local components. Do not add one.

- `website/`: `next` ^15.3.3, `radix-ui` ^1.4.3, `@tabler/icons-react`, `tailwindcss` v4
  (`@tailwindcss/postcss`), `class-variance-authority`, `react` 19, `react-plotly.js` (maps),
  `framer-motion`, `fuse.js`, `react-markdown`.
- `app/`: `vite` 6, `react-router-dom` 7, `@tanstack/react-query`, `@reduxjs/toolkit` +
  `react-redux`, `recharts` ^3.7.0, `@tabler/icons-react`, `tailwindcss` v4
  (`@tailwindcss/vite`), Storybook.
- Both pin **`@policyengine/ui-kit` ^0.4.0**. See the policyengine-design skill for its API.

`useDisclosure` / `useMediaQuery` / `useViewportSize` in `app/src/hooks/` are local
reimplementations — not a dependency.

## App Router page pattern (website/)

Pages live under `website/src/app/[countryId]/<slug>/`. The convention is a **server
`page.tsx`** (exports `metadata`, awaits `params`) that renders a **`*Client.tsx`** client
component:

```tsx
// website/src/app/[countryId]/ai-agents/page.tsx  (server)
import type { Metadata } from "next";
import ClaudePluginClient from "./ClaudePluginClient";
export const metadata: Metadata = { title: "Claude plugin", description: "..." };
export default async function Page({ params }: { params: Promise<{ countryId: string }> }) {
  const { countryId } = await params;               // params is a Promise in Next 15
  return <ClaudePluginClient countryId={countryId} />;
}
```

Styling is a **hybrid**: Tailwind v4 utilities use a `tw:` prefix
(`className="tw:block tw:no-underline"`) and inline styles pull from JS design tokens
(`import { colors, spacing, typography } from "@/designTokens"`). `@/components/ui` exports
local `Text` / `Title` / etc. The JS tokens are a **local shim**: `app/src/designTokens/`
(`colors.ts`, `spacing.ts`, `typography.ts`) is a runtime object kept in sync with ui-kit's
`theme.css` during migration, and `website/src/designTokens` re-exports it. Never hardcode
hex — use the token.

## Multizone routing

New cross-app rewrites go in **`website/next.config.ts`**, not the root `vercel.json` (which
is legacy: favicons, SPA catch-all, pre-multizone proxies). External Next tools are
registered in **`website/src/data/appZoneRoutes.ts`** (`appZoneRewrites`, spread into
`rewrites().beforeFiles` so zones beat the dynamic `[slug]` route). `afterFiles` proxies
Modal/Vercel/GitHub-Pages apps (tracker, slides, taxsim, model docs). A CI guard fails PRs
that add country-prefixed `*.vercel.app` rewrites to `vercel.json`. Full zone mechanics
(basePath, assetPrefix, self-rewrites) are in the policyengine-tools skill.

## Calling the API

The calculator's browser code reaches the **v1 API** (the Public API) through `BASE_URL`
(`app/src/constants.ts`: `VITE_API_URL`, falling back to `https://api.policyengine.org`). The
Public API is becoming callable only by PolicyEngine's servers, so those calls are moving to
app.policyengine.org's own same-origin route, `/api/policyengine/{Public API path}`
(`calculator-app/src/app/api/policyengine/[...path]/route.ts`). The route adds the calculator's
server credential and forwards only the operations in `app/src/libs/publicApiRoute/allowList.ts`;
anything else gets 404. New calculator code goes through that route, and an operation the app
has not called before needs an allow-list entry in the same PR. Never add a browser call to
api.policyengine.org. Dashboards use the website's dashboard API (`website/src/app/api/`)
instead; see policyengine-api-access. Verified shapes, as Public API paths (through the route,
each sits under `/api/policyengine`, for example `/api/policyengine/us/household/{id}`):

- `GET  {BASE_URL}/{country}/household/{id}` and `.../household/{id}/policy/{policyId}` — household calc
- `POST {BASE_URL}/{country}/household` — create household
- `GET  {BASE_URL}/{country}/economy/{reformPolicyId}/over/{baselinePolicyId}?region=&time_period=`
  (`app/src/api/societyWideCalculation.ts`, which adds `breakdown` for UK local-area runs)
  — society-wide; **async/polling** (`status: "computing" | "ok" | "error"`, `message`,
  `result`, and stage fields while computing)
- `GET  {BASE_URL}/{country}/economy/{reformPolicyId}/over/{baselinePolicyId}/budget-window?region=&start_year=&window_size=`
  (`app/src/api/budgetWindow.ts`) — budget impact for each year of a window, which the app
  polls the same way

API v2 is `policyengine-api`'s `/v2/` routes. The app's API v2 clients are in `app/src/api/` too:
the `v2*.ts` files (such as `v2UserClient.ts`, `v2Me.ts` and `v2AdminUsers.ts`) and the stores
`flagship*Store.ts` and `reformStore.ts`, which call `/v2/` routes for the signed-in user, saved
policies, households and reports, shared reports and administration. API v2 calculates
households asynchronously (submit, then poll), axes included. See the policyengine-api skill for
both APIs.

## Verification discipline

- **`curl` is NOT verification.** An SPA (and a streamed Next page) returns a 200 HTML shell
  whether or not React renders. The reliable compile check is **`bun run build`** (catches
  import/type/missing-dep errors).
- **You cannot visually verify a frontend.** After a green build and a running dev server,
  tell the user it is ready to check in the browser — never claim it "looks good."
- Before claiming the dev server is up, check the port: `lsof -i :3000` (Next host) or
  `lsof -i :5173` (Vite app). Do not assume.
- When `bun install` fails, try at most 2 fixes, then ask. Never `rm -rf node_modules`,
  hand-extract tarballs, or edit the lockfile.
- **Sentence case** on all UI text ("Your saved policies", not "Your Saved Policies").
  Exceptions: proper nouns (PolicyEngine), acronyms (IRS), official names (Child Tax Credit).

## Key files

| File | Purpose |
|---|---|
| `website/next.config.ts` | Multizone rewrites, redirects, icon rewrites |
| `website/src/data/appZoneRoutes.ts` | Registry of external Next zones |
| `website/src/app/[countryId]/<slug>/page.tsx` | Server page + client split |
| `app/src/constants.ts` | `BASE_URL` (v1 API) |
| `app/src/libs/publicApiRoute/allowList.ts` | Operations app.policyengine.org's own route forwards to the Public API |
| `website/src/app/api/` | The dashboard API dashboards call (policyengine-api-access) |
| `packages/public-api-forwarding/` | Server-side forwarding both routes use: token cache, headers, errors |
| `app/src/api/` | API v1 fetchers and the API v2 clients (`v2*.ts`, `flagship*Store.ts`, `reformStore.ts`) |
| `app/src/designTokens/` | Local JS token shim (re-exported by website) |
| `vercel.json` (root) | Legacy config — do not add new zone rewrites here |

## Related skills

- policyengine-tools — standalone embedded tools + full multizone zone config
- policyengine-design — ui-kit 0.4.0 components and design tokens
- policyengine-api — v1 and v2 API surfaces
- policyengine-api-access — the dashboard API and server credentials for the Public API
- policyengine-writing — content and copy style
