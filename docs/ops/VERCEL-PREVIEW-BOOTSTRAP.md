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
- Ignored Build Step is fail-closed for Production: `if [ "$VERCEL_ENV" == "preview" ]; then exit 1; else exit 0; fi`. Vercel convention: exit 0 = skip, exit 1 = build.

## Deployment result

The first manual attempt for commit `bcdfeb78648dc1047d08b6e69f5f0ce2c096bb44` was classified as Production and canceled before build because the Ignored Build Step returned exit code 0. No Production build or serving deployment occurred. The project overview showed no Production Deployment and that the Production domain was not serving traffic.

After saving the Production branch sentinel and disabling automatic Production-domain assignment, a Git push to the feature branch created a real Preview:

- Vercel deployment: `8BTjQgzvdqZShS3jKyD9GX3TQfMQ`
- Environment/status: Preview / Ready
- Source branch: `codex/sim-idempotency-semantics-proposal-20261108`
- Deployed commit: `6d301b6bd2755b8be28e27fbb7e8787b1c420b52`
- Preview URL: https://project-a974o-d5d7zux4x-simplkz.vercel.app/
- GitHub Web workflow for this commit: run [42470112497 — success](https://github.com/Simplkz/SIM/actions/runs/42470112497).

## Visual acceptance

Checked in the Vercel-authenticated browser on 2026-11-08:

- The current deployment `3oPHEDJy9Z8nMjt38BR6HwwxRMED` was Preview / Ready for commit `e6319dcbdf5e40d96951c959817a902a1b8c99fb`.
- The root page rendered the SIM brand and Russian CP-009 shell. The SSO button is disabled and states that OIDC/browser sign-in is not configured; the page explicitly labels workspace access as interface-only.
- `/workspace` rendered the navigation for Overview, Catalog and Suppliers. It showed “Авторизованная сессия не найдена”; the organization selector was disabled, with no demo login.
- Catalog and Suppliers navigation changed the visible page and showed read-only states. No business records were displayed. Catalog showed “Не удалось связаться с SIM API”; therefore API connectivity is **not verified**.
- The current browser could open the deployment while signed in to Vercel. Settings show Vercel Authentication / Standard Protection with “Require Log In” enabled. Anonymous access was not tested.
- This was visual inspection at the available browser viewport only. It does not establish mobile/responsive or full keyboard acceptance.

The Preview requires Vercel Authentication. A docs-only update creates a new commit and therefore a new Preview deployment; verify environment, status, and commit for the current branch head before sharing a replacement URL.

## Scope

This operational note does not approve unresolved idempotency response proposals in PR #47, add runtime behavior, or change CP-007. No real 1C, customer data, credentials, staging, or Production application data were used. Full G0 remains **NOT PASSED**.
