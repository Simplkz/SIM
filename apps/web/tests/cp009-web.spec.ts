import { expect, test } from "@playwright/test";

const TENANT_A = "00000000-0000-4000-8000-000000000001";
const TENANT_B = "00000000-0000-4000-8000-000000000002";
const ENTITY_A = "00000000-0000-4000-8000-000000000021";
const SUPPLIER_A = "00000000-0000-4000-8000-000000000011";
const PRODUCT_A = "00000000-0000-4000-8000-000000000041";

const productA = {
  id: PRODUCT_A,
  internal_code: "SYN-A-01",
  name: "Synthetic Alpha product",
  description: null,
  category: null,
  base_unit: { code: "EA", label: "штука", symbol: "шт." },
  gtin: null,
  archived: false,
  revision: 1,
};
const supplierA = {
  id: SUPPLIER_A,
  display_name: "Synthetic Alpha supplier",
  legal_name: "Synthetic Alpha supplier LLP",
  registered_country_code: "KZ",
  archived: false,
  revision: 1,
  created_at: "2026-11-06T10:00:00+00:00",
  updated_at: "2026-11-06T10:00:00+00:00",
};
const offerA = {
  offer_id: "00000000-0000-4000-8000-000000000031",
  product_id: PRODUCT_A,
  revision: 1,
  price: {
    amount: "1200.0000",
    currency_code: "KZT",
    basis: "package",
    base_unit_code: "EA",
    package_id: null,
    package_base_quantity: "12.000",
  },
  received_at: "2026-11-06T10:00:00+00:00",
  valid_from: "2026-11-01",
  valid_until: null,
  lead_time: { days: 5, day_type: "business" },
  incoterms: { code: "FCA", edition: 2020, named_place: "Synthetic origin" },
  payment_terms_source_text: "Synthetic prepayment",
  quantity_terms: [{ kind: "minimum_order", quantity: "2.000", basis: "package", unit_code: "EA" }],
};

async function fulfillJson(route: any, status: number, value: unknown) {
  await route.fulfill({
    status,
    contentType: "application/json",
    body: JSON.stringify(value),
  });
}

async function mockNoSession(page: any) {
  await page.route((url: URL) => new URL(url).pathname === "/v1/auth/session", (route: any) =>
    fulfillJson(route, 401, { detail: "authentication_required" }));
}

async function mockReadApi(page: any) {
  await page.route("**/v1/auth/session", (route: any) =>
    fulfillJson(route, 200, { tenants: [{ id: TENANT_A, name: "Synthetic Tenant Alpha" }, { id: TENANT_B, name: "Synthetic Tenant Beta" }] }));

  await page.route((url: URL) => new URL(url).pathname === "/v1/tenant-context", (route: any) => {
    const tenantId = route.request().headers()["x-sima-tenant-id"];
    if (tenantId === TENANT_A) return fulfillJson(route, 200, { tenant_id: TENANT_A, name: "Synthetic Tenant Alpha" });
    if (tenantId === TENANT_B) return fulfillJson(route, 200, { tenant_id: TENANT_B, name: "Synthetic Tenant Beta" });
    return fulfillJson(route, 404, { detail: "tenant_not_available" });
  });

  await page.route((url: URL) => new URL(url).pathname === "/v1/legal-entities", (route: any) => {
    const tenantId = route.request().headers()["x-sima-tenant-id"];
    if (tenantId === TENANT_A) return fulfillJson(route, 200, { tenant_id: TENANT_A, legal_entities: [{ id: ENTITY_A, name: "Synthetic Alpha legal entity" }] });
    return fulfillJson(route, 200, { tenant_id: TENANT_B, legal_entities: [] });
  });

  await page.route((url: URL) => new URL(url).pathname === "/v1/catalog/products", (route: any) => {
    const tenantId = route.request().headers()["x-sima-tenant-id"];
    const query = new URL(route.request().url()).searchParams.get("q")?.toLowerCase() ?? "";
    const products = tenantId === TENANT_A && (!query || "synthetic alpha product syn-a-01".includes(query)) ? [productA] : [];
    return fulfillJson(route, 200, { tenant_id: tenantId, products });
  });

  await page.route((url: URL) => new URL(url).pathname.startsWith("/v1/suppliers/") && new URL(url).pathname.endsWith("/offer-versions"), (route: any) => {
    const tenantId = route.request().headers()["x-sima-tenant-id"];
    const url = new URL(route.request().url());
    const allowed = tenantId === TENANT_A && url.pathname.includes(SUPPLIER_A) && url.pathname.includes(ENTITY_A);
    return fulfillJson(route, 200, {
      tenant_id: tenantId,
      supplier_id: allowed ? SUPPLIER_A : "00000000-0000-4000-8000-000000000099",
      legal_entity_id: allowed ? ENTITY_A : "00000000-0000-4000-8000-000000000099",
      offer_versions: allowed ? [offerA] : [],
      has_more: false,
      next_cursor: null,
    });
  });

  await page.route((url: URL) => new URL(url).pathname === "/v1/suppliers", (route: any) => {
    const tenantId = route.request().headers()["x-sima-tenant-id"];
    const query = new URL(route.request().url()).searchParams.get("q")?.toLowerCase() ?? "";
    const suppliers = tenantId === TENANT_A && (!query || "synthetic alpha supplier synthetic alpha supplier llp".includes(query)) ? [supplierA] : [];
    return fulfillJson(route, 200, { tenant_id: tenantId, suppliers });
  });
}

test("no session never fabricates organizations or catalog records", async ({ page }) => {
  await mockNoSession(page);
  await page.goto("/workspace");
  await expect(page.getByText(/Вход через OIDC пока не подключён/)).toBeVisible();
  await expect(page.getByLabel("Организация")).toBeDisabled();
  await expect(page.getByText("Synthetic Tenant Alpha")).toHaveCount(0);
  await expect(page.getByText("Synthetic Alpha product")).toHaveCount(0);
  await expect(page.getByRole("link", { name: "Демонстрационный вход отсутствует" })).toBeVisible();
});

test("missing session API route is reported without pretending a session exists", async ({ page }) => {
  await page.route(
    (url: URL) => new URL(url).pathname === "/v1/auth/session",
    (route: any) => route.fulfill({
      status: 404,
      contentType: "text/html",
      body: "<!doctype html><title>404</title><h1>This page could not be found.</h1>",
    }),
  );
  await page.goto("/workspace");

  await expect(page.locator("#main-content").getByText("Подключение API", { exact: true })).toBeVisible();
  await expect(page.getByText("Авторизованная сессия не найдена", { exact: true })).toHaveCount(0);
  await expect(page.getByText(/Маршрут SIM API недоступен в этом окружении/)).toBeVisible();
  await expect(page.getByRole("button", { name: "Проверить подключение", exact: true })).toBeVisible();
  await expect(page.getByLabel("Организация")).toBeDisabled();
  await expect(page.getByText("Synthetic Tenant Alpha")).toHaveCount(0);
  await expect(page.getByText("Synthetic Alpha product")).toHaveCount(0);
});

test("tenant and legal-entity selections load scoped catalog, supplier offers, and clear stale data", async ({ page }) => {
  const observedTenantHeaders: string[] = [];
  const observedOfferContexts: string[] = [];
  await mockReadApi(page);
  await page.route((url: URL) => new URL(url).pathname.startsWith("/v1/suppliers/") && new URL(url).pathname.endsWith("/offer-versions"), async (route: any) => {
    observedOfferContexts.push((route.request().headers()["x-sima-tenant-id"] || "") + "|" + new URL(route.request().url()).pathname);
    await route.fallback();
  });
  await page.route((url: URL) => new URL(url).pathname === "/v1/catalog/products", async (route: any) => {
    observedTenantHeaders.push(route.request().headers()["x-sima-tenant-id"] || "");
    const tenantId = route.request().headers()["x-sima-tenant-id"];
    const query = new URL(route.request().url()).searchParams.get("q")?.toLowerCase() ?? "";
    const products = tenantId === TENANT_A && (!query || "synthetic alpha product syn-a-01".includes(query)) ? [productA] : [];
    await fulfillJson(route, 200, { tenant_id: tenantId, products });
  });
  await page.goto("/workspace");
  const organization = page.getByLabel("Организация");
  await expect(organization).toBeEnabled();
  await expect(organization).toHaveValue("");
  await organization.selectOption(TENANT_A);

  await expect(page.locator(".topbar-heading strong")).toHaveText("Synthetic Tenant Alpha");
  await page.getByRole("button", { name: "Каталог", exact: true }).click();
  await expect(page.locator(".desktop-records").getByText("Synthetic Alpha product", { exact: true })).toBeVisible();
  const search = page.getByRole("textbox", { name: "Поиск в каталоге" });
  await search.fill("no-such-synthetic-item");
  await expect(page.getByRole("heading", { name: "По запросу ничего не найдено" })).toBeVisible();
  await page.getByRole("button", { name: "Очистить запрос" }).click();
  await expect(search).toHaveValue("");
  await expect(page.locator(".desktop-records").getByText("Synthetic Alpha product", { exact: true })).toBeVisible();
  await page.getByRole("button", { name: "Поставщики", exact: true }).click();
  await page.getByRole("button", { name: /Synthetic Alpha supplier/ }).click();
  await page.getByLabel("Юридическое лицо для предложений").selectOption(ENTITY_A);
  await expect(page.getByText("1200.0000 KZT", { exact: true })).toBeVisible();
  await expect(page.getByText(/Конвертация не выполняется/)).toBeVisible();
  await expect(page.getByRole("button", { name: /Добавить|Изменить|Сохранить/ })).toHaveCount(0);
  expect(observedTenantHeaders.length).toBeGreaterThan(0);
  expect(observedTenantHeaders.every((tenantId) => tenantId === TENANT_A)).toBe(true);
  expect(observedOfferContexts.some((value) => value.startsWith(TENANT_A + "|") && value.includes(ENTITY_A))).toBe(true);
  await page.getByRole("button", { name: "Каталог", exact: true }).click();

  await organization.selectOption(TENANT_B);
  await expect(page.locator(".topbar-heading strong")).toHaveText("Synthetic Tenant Beta");
  await expect(page.getByRole("heading", { name: "В каталоге нет записей" })).toBeVisible();
  await expect(search).toHaveValue("");
  await expect(page.getByText("Synthetic Alpha product", { exact: true })).toHaveCount(0);
  await page.getByRole("button", { name: "Поставщики", exact: true }).click();
  await expect(page.getByRole("heading", { name: "Поставщиков пока нет" })).toBeVisible();
  await expect(page.getByRole("heading", { name: "Нет доступных юридических лиц" })).toBeVisible();
});

test("mobile navigation is keyboard operable and the page has no horizontal overflow", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await mockReadApi(page);
  await page.goto("/workspace");
  const menu = page.locator(".mobile-menu-toggle");
  await menu.focus();
  await page.keyboard.press("Enter");
  await expect(menu).toHaveAttribute("aria-expanded", "true");
  await page.keyboard.press("Escape");
  await expect(menu).toHaveAttribute("aria-expanded", "false");

  await page.getByLabel("Организация").selectOption(TENANT_A);
  await page.getByRole("button", { name: "Открыть навигацию" }).click();
  await page.getByRole("button", { name: "Каталог", exact: true }).click();
  await expect(page.getByRole("heading", { name: "Каталог товаров" })).toBeVisible();
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth);
  expect(overflow).toBe(false);
});

test("RU/KZ dictionary changes workspace labels with no active session", async ({ page }) => {
  await mockNoSession(page);
  await page.goto("/workspace");
  await page.getByRole("button", { name: "Язык интерфейса" }).click();
  await expect(page.getByRole("heading", { name: "SIM жұмыс ортасы" })).toBeVisible();
  await expect(page.getByLabel("Ұйым")).toBeVisible();
});


test("session retry recovers from an unavailable API, clears stale tenant data, and prevents duplicate checks", async ({ page }) => {
  let sessionCalls = 0;
  let releaseRetry: () => void = () => {};
  const retryGate = new Promise<void>((resolve) => { releaseRetry = resolve; });
  const apiPaths: string[] = [];
  page.on("request", (request) => {
    const pathname = new URL(request.url()).pathname;
    if (pathname.startsWith("/v1/")) apiPaths.push(pathname);
  });

  await page.route((url: URL) => new URL(url).pathname === "/v1/auth/session", async (route: any) => {
    sessionCalls += 1;
    if (sessionCalls === 1) {
      await fulfillJson(route, 200, { tenants: [{ id: TENANT_A, name: "Synthetic Tenant Alpha" }, { id: TENANT_B, name: "Synthetic Tenant Beta" }] });
    } else if (sessionCalls === 2) {
      await route.abort("failed");
    } else if (sessionCalls === 3) {
      await retryGate;
      await fulfillJson(route, 200, { tenants: [{ id: TENANT_A, name: "Synthetic Tenant Alpha" }, { id: TENANT_B, name: "Synthetic Tenant Beta" }] });
    } else {
      await fulfillJson(route, 500, { detail: "unexpected_duplicate_session_check" });
    }
  });
  await page.route((url: URL) => new URL(url).pathname === "/v1/tenant-context", (route: any) =>
    fulfillJson(route, 200, { tenant_id: TENANT_A, name: "Synthetic Tenant Alpha" }));
  await page.route((url: URL) => new URL(url).pathname === "/v1/legal-entities", (route: any) =>
    fulfillJson(route, 200, { tenant_id: TENANT_A, legal_entities: [{ id: ENTITY_A, name: "Synthetic Alpha legal entity" }] }));
  await page.route((url: URL) => new URL(url).pathname === "/v1/catalog/products", (route: any) =>
    fulfillJson(route, 200, { tenant_id: TENANT_A, products: [productA] }));
  await page.route((url: URL) => new URL(url).pathname === "/v1/suppliers", (route: any) =>
    fulfillJson(route, 200, { tenant_id: TENANT_A, suppliers: [supplierA] }));

  await page.goto("/workspace");
  const organization = page.getByLabel("Организация");
  await expect(organization).toBeEnabled();
  await organization.selectOption(TENANT_A);
  await page.getByRole("button", { name: "Каталог", exact: true }).click();
  await expect(page.locator(".desktop-records").getByText("Synthetic Alpha product", { exact: true })).toBeVisible();
  await page.getByRole("button", { name: "Поставщики", exact: true }).click();
  await expect(page.getByRole("button", { name: /Synthetic Alpha supplier/ })).toBeVisible();

  await page.reload();
  await expect(page.getByText(/Не удалось связаться с SIM API/)).toBeVisible();
  await expect(organization).toBeDisabled();
  await expect(page.getByText("Synthetic Tenant Alpha", { exact: true })).toHaveCount(0);
  await page.getByRole("button", { name: "Каталог", exact: true }).click();
  await expect(page.getByText("Synthetic Alpha product", { exact: true })).toHaveCount(0);
  await page.getByRole("button", { name: "Поставщики", exact: true }).click();
  await expect(page.getByText("Synthetic Alpha supplier", { exact: true })).toHaveCount(0);

  const retry = page.getByRole("button", { name: "Проверить подключение", exact: true });
  await expect(retry).toBeVisible();
  const beforeRetry = apiPaths.length;
  await retry.focus();
  await expect(retry).toBeFocused();
  await page.keyboard.press("Enter");
  const checking = page.getByRole("button", { name: "Проверяем подключение…", exact: true });
  await expect(checking).toBeVisible();
  await expect(checking).toBeDisabled();
  await page.keyboard.press("Enter");
  await page.keyboard.press("Space");
  await expect.poll(() => sessionCalls).toBe(3);
  expect(apiPaths.slice(beforeRetry)).toEqual(["/v1/auth/session"]);
  await expect(organization).toBeDisabled();
  await expect(page.getByText("Synthetic Alpha product", { exact: true })).toHaveCount(0);

  releaseRetry();
  await expect(organization).toBeEnabled();
  await expect(organization).toHaveValue("");
  await expect(page.getByRole("option", { name: "Synthetic Tenant Alpha" })).toHaveCount(1);
  await expect(page.getByText("Synthetic Alpha product", { exact: true })).toHaveCount(0);
  expect(sessionCalls).toBe(3);
  expect(apiPaths.slice(beforeRetry)).toEqual(["/v1/auth/session"]);
});
