# CP-001 synthetic arithmetic control cases

**Control set:** SIMA-CP-001-SYNTHETIC-CONTROLS v1.0.0  
**Date:** 2026-11-06  
**Status:** canonical arithmetic regression inputs; professional finance/tax review remains pending.

## Purpose and boundary

This set fixes one reproducible set of synthetic inputs for arithmetic regression. It uses exact decimal arithmetic and does not implement or approve SIMA's production landed-cost, accounting, tax, customs, or foreign-exchange policy. Every non-KZT rate below is fictional. The percentage line in IM-01 is only a mathematical test component, not a tariff or tax rule.

The machine-readable fixture is apps/api/tests/fixtures/cp001_control_cases.v1.json; apps/api/tests/test_cp001_control_cases.py checks the expected values. No production calculation code or formulas are changed.

## Canonical set

| Case / version | Inputs | Arithmetic result | Scope |
|---|---|---|---|
| KZ-01 / 1 | 100 units × 2,500 KZT; freight 20,000 KZT; other allocable cost 5,000 KZT | Purchase 250,000 KZT; total 275,000 KZT; 2,750 KZT/unit | Domestic arithmetic; no VAT/accounting conclusion |
| EA-01 / 1 | 200 units × 40 RUB × fictional 5 KZT/RUB; delivery 18,000 KZT; other cost 2,000 KZT | Purchase 40,000 KZT; total 60,000 KZT; 300 KZT/unit | Synthetic pre-tax arithmetic only |
| IM-01 / 1 | 100 units × 20 USD × fictional 500 KZT/USD; freight 100,000 KZT; insurance 20,000 KZT; synthetic base 1,120,000 KZT × fictional 10%; other cost 18,000 KZT | Purchase 1,000,000 KZT; test component 112,000 KZT; total 1,250,000 KZT; 12,500 KZT/unit | The percentage is not a real duty/tax rate or customs rule |

## Reconciliation of earlier examples

The finance worksheet's arithmetic inputs are selected as the canonical regression values. Two different values previously appeared in the preliminary audit under the same EA-01 and IM-01 identifiers. They are superseded as control fixtures by this version and must not be mixed with it:

- Earlier EA-01 audit variant: 100 × 1,000 RUB × fictional 5 + 50,000 KZT = 550,000 KZT / 5,500 KZT per unit. Canonical EA-01 is 60,000 KZT / 300 KZT per unit.
- Earlier IM-01 audit variant: purchase 1,000,000 KZT + freight 100,000 KZT + fictional 5% of 1,000,000 KZT = 1,150,000 KZT. Canonical IM-01 adds the stated insurance and other costs and uses the worksheet's 10% test-only arithmetic component for a 1,250,000 KZT total.

The arithmetic is encoded with Python Decimal assertions in the API unit-test suite. This reconciliation does not claim the selected inputs model actual Kazakhstan operations or tax treatment. A qualified finance/tax reviewer must still confirm the intended control cases, rounding policy for future fractional results, applicable dates and any tax/accounting interpretation before CP-001 can be marked professionally reviewed.

## Remaining CP-001 evidence

- Reviewer identity, qualification, sources, date, scope, limitations, findings and signed conclusion.
- Approved baseline and success thresholds for the three owner-confirmed product metrics.
- Field-level source/version/override rules and the operational date convention for rates.
- A separately versioned and validated rate snapshot before any real FX values are used.

Until those items are evidenced, CP-001 expert validation is NOT VERIFIED and full G0 remains NOT PASSED.

## GitHub CI verification

On commit 3d9b384eb54ee8e6194531d82121a1705a2e15ae, API workflow [42232704907](https://github.com/Simplkz/SIMA/actions/runs/42232704907) passed lock/export checks, loopback-only Compose, PostgreSQL migration upgrade/downgrade/re-upgrade, and 79/79 unit/API/SQL tests. Web workflow [42232704962](https://github.com/Simplkz/SIMA/actions/runs/42232704962) passed TypeScript, Playwright 4/4, and Next.js production build. Both runs used GitHub-hosted synthetic environments; no local Windows/database or hosted Preview check was performed.
