# CP-009 mobile offer card accessibility criteria — 2026-12-08

**Status:** Synthetic acceptance criteria for responsive UI; this is not a certification of WCAG conformance.

Before changing the mobile supplier-offer card styles, verify this contract at a 320 CSS-pixel viewport with a loaded synthetic offer:

1. The offer collection remains a semantic `ul` and each offer remains an `li`; read-only cards do not add artificial keyboard stops.
2. Offer metadata text uses at least 12 CSS px and the product/revision title at least 14 CSS px. These are SIM's readability baselines, not WCAG-mandated font sizes.
3. Normal text and the title have a measured contrast ratio of at least 4.5:1 against the card background.
4. The card and document fit the viewport without horizontal scrolling; the card is not clipped at either edge.
5. Only synthetic fixtures are used. Product identity, price amount/currency, and quantity values remain unchanged by these visual checks.

If the browser test confirms a style failure, adjust only the card typography needed to meet this baseline. Do not change API, authorization, business values, or data behavior.
