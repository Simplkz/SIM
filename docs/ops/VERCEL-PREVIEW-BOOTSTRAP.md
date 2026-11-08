# Vercel Preview bootstrap

Status checked 2026-11-08 for draft PR #47.

## Dedicated project settings

- Vercel project: `project-a974o` in team `simplkz`.
- Repository: `Simplkz/SIM`.
- Framework: Next.js.
- Root directory: `apps/web`; files outside the root directory are included for workspace dependencies.
- Vercel Authentication / Standard Protection is required.
- No environment variables are configured.
- Production branch tracking is set to the non-existent sentinel `sim-preview-only-never-production`.
- Automatic assignment of custom Production domains is disabled.
- Ignored Build Step remains fail-closed for Production: `if [ "$VERCEL_ENV" == "preview" ]; then exit 1; else exit 0; fi`. Vercel's convention is exit 0 = skip, exit 1 = build.

## Deployment result

A manual attempt for commit `bcdfeb78648dc1047d08b6e69f5f0ce2c096bb44` was classified by Vercel as Production, then canceled before the build because the Ignored Build Step returned exit code 0. This is a safeguard working as configured; it is **not** a successful Preview deployment. Vercel showed no Production Deployment and said the Production domain was not serving traffic. No Production build or serving deployment was observed.

After the Production branch sentinel and domain-assignment guard were saved, a new GitHub push to the feature branch is required to trigger the normal Git Preview path. Verify the deployment environment and exact commit before treating it as a usable Preview. If Vercel still classifies the feature branch as Production, stop; do not retry manually or weaken the guards.

## Scope

This operational note records the Vercel setup only. It does not approve the unresolved idempotency response proposals in PR #47, add runtime behavior, or change CP-007. No real 1C, customer data, credentials, Preview, staging, or production application data were used. Full G0 remains **NOT PASSED**.
