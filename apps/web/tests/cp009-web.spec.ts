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


function channelValues(color: string): number[] {
  const values = color.match(/[\d.]+/g);
  if (!values || values.length < 3) throw new Error(`Unexpected computed color: ${color}`);
  return values.slice(0, 3).map(Number);
}

function linearChannel(value: number): number {
  const normalized = value / 255;
  return normalized <= 0.04045 ? normalized / 12.92 : ((normalized + 0.055) / 1.055) ** 2.4;
}

function luminance(color: string): number {
  const [red, green, blue] = channelValues(color).map(linearChannel);
  return 0.2126 * red + 0.7152 * green + 0.0722 * blue;
}

function contrastRatio(first: string, second: string): number {
  const [lighter, darker] = [luminance(first), luminance(second)].sort((a, b) => b - a);
  return (lighter + 0.05) / (darker + 0.05);
}

async function focusByKeyboard(page: any, target: any) {
  for (let attempt = 0; attempt < 40; attempt += 1) {
    await page.keyboard.press("Tab");
    if (await target.evaluate((element: Element) => element === document.activeElement)) return;
  }
  throw new Error("Target control was not reachable by keyboard tab navigation");
}

async function fulfillJson(route: any, status: number, value: unknown) {
  await route.fulfill({
    status,
    contentType: "application/json",
    body: JSON.stringify(value),
  });
}

async function expectVisibleKeyboardFocus(target: any) {
  await expect(target).toBeFocused();
  const focus = await target.evaluate((element: Element) => {
    const style = getComputedStyle(element);
    return {
      focusVisible: element.matches(":focus-visible"),
      outlineStyle: style.outlineStyle,
      outlineWidth: style.outlineWidth,
    };
  });
  expect(focus.focusVisible).toBe(true);
  expect(focus.outlineStyle).not.toBe("none");
  expect(Number.parseFloat(focus.outlineWidth)).toBeGreaterThan(0);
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
  await expect(page.getByText(/Серверная сессия не найдена/)).toBeVisible();
  await expect(page.getByLabel("Организация")).toBeDisabled();
  await expect(page.getByText("Synthetic Tenant Alpha")).toHaveCount(0);
  await expect(page.getByText("Synthetic Alpha product")).toHaveCount(0);
  await expect(page.getByRole("link", { name: "Войти через ZITADEL" })).toHaveAttribute("href", "/v1/auth/login");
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

test("RU/KK switch localizes loaded catalog and supplier views without changing records", async ({ page }) => {
  const dataRequests = { catalog: 0, suppliers: 0 };
  page.on("request", (request) => {
    const pathname = new URL(request.url()).pathname;
    if (pathname === "/v1/catalog/products") dataRequests.catalog += 1;
    if (pathname === "/v1/suppliers") dataRequests.suppliers += 1;
  });
  await mockReadApi(page);
  await page.goto("/workspace");

  const organization = page.getByLabel("Организация");
  await organization.selectOption(TENANT_A);
  await expect(page.locator(".topbar-heading strong")).toHaveText("Synthetic Tenant Alpha");

  await page.getByRole("button", { name: "Каталог", exact: true }).click();
  const product = page.locator(".desktop-records").getByText("Synthetic Alpha product", { exact: true });
  await expect(page.getByRole("heading", { name: "Каталог товаров" })).toBeVisible();
  await expect(product).toBeVisible();
  const catalogRequestsBeforeSwitch = dataRequests.catalog;

  await page.getByRole("button", { name: "Язык интерфейса", exact: true }).click();
  await expect(page.locator("html")).toHaveAttribute("lang", "kk");
  await expect(page.getByRole("heading", { name: "Тауарлар каталогы" })).toBeVisible();
  await expect(product).toBeVisible();
  expect(dataRequests.catalog).toBe(catalogRequestsBeforeSwitch);

  await page.getByRole("button", { name: "Жеткізушілер", exact: true }).click();
  const supplier = page.getByRole("button", { name: /Synthetic Alpha supplier/ });
  await expect(page.getByRole("heading", { name: "Жеткізушілер", exact: true })).toBeVisible();
  await expect(supplier).toBeVisible();
  const supplierRequestsBeforeSwitch = dataRequests.suppliers;

  await page.getByRole("button", { name: "Интерфейс тілі", exact: true }).click();
  await expect(page.locator("html")).toHaveAttribute("lang", "ru");
  await expect(page.getByRole("heading", { name: "Поставщики", exact: true })).toBeVisible();
  await expect(supplier).toBeVisible();
  expect(dataRequests.suppliers).toBe(supplierRequestsBeforeSwitch);

  await page.getByRole("button", { name: "Каталог", exact: true }).click();
  await expect(page.getByRole("heading", { name: "Каталог товаров", exact: true })).toBeVisible();
  await expect(product).toBeVisible();
});

test("RU/KK switch translates loaded supplier offer basis and terms without refetching", async ({ page }) => {
  const offerRequests: string[] = [];
  page.on("request", (request) => {
    if (new URL(request.url()).pathname.endsWith("/offer-versions")) offerRequests.push(request.url());
  });
  await mockReadApi(page);
  await page.route(
    (url: URL) => new URL(url).pathname.startsWith("/v1/suppliers/") && new URL(url).pathname.endsWith("/offer-versions"),
    (route: any) => {
      const requestUrl = new URL(route.request().url());
      const tenantId = route.request().headers()["x-sima-tenant-id"];
      if (tenantId !== TENANT_A || !requestUrl.pathname.includes(SUPPLIER_A) || !requestUrl.pathname.includes(ENTITY_A)) {
        return route.fallback();
      }
      return fulfillJson(route, 200, {
        tenant_id: TENANT_A,
        supplier_id: SUPPLIER_A,
        legal_entity_id: ENTITY_A,
        offer_versions: [
          offerA,
          {
            offer_id: "00000000-0000-4000-8000-000000000032",
            product_id: PRODUCT_A,
            revision: 1,
            price: {
              amount: "100.0000",
              currency_code: "KZT",
              basis: "base_unit",
              base_unit_code: "EA",
              package_id: null,
              package_base_quantity: null,
            },
            received_at: "2026-11-06T10:00:00+00:00",
            valid_from: "2026-11-01",
            valid_until: null,
            lead_time: { days: 5, day_type: "business" },
            incoterms: { code: "FCA", edition: 2020, named_place: "Synthetic origin" },
            payment_terms_source_text: "Synthetic base-unit terms",
            quantity_terms: [{ kind: "order_multiple", quantity: "6.000", basis: "base_unit", unit_code: "EA" }],
          },
          {
            offer_id: "00000000-0000-4000-8000-000000000033",
            product_id: PRODUCT_A,
            revision: 1,
            price: {
              amount: "50.0000",
              currency_code: "KZT",
              basis: "future_basis_code",
              base_unit_code: "EA",
              package_id: null,
              package_base_quantity: null,
            },
            received_at: "2026-11-06T10:00:00+00:00",
            valid_from: "2026-11-01",
            valid_until: null,
            lead_time: { days: 5, day_type: "business" },
            incoterms: { code: "FCA", edition: 2020, named_place: "Synthetic origin" },
            payment_terms_source_text: "Synthetic unknown rule",
            quantity_terms: [{ kind: "future_quantity_rule", quantity: "3.000", basis: "base_unit", unit_code: "EA" }],
          },
        ],
        has_more: false,
        next_cursor: null,
      });
    },
  );
  await page.goto("/workspace");
  await page.getByLabel("Организация").selectOption(TENANT_A);
  await page.getByRole("button", { name: "Поставщики", exact: true }).click();
  await page.getByRole("button", { name: /Synthetic Alpha supplier/ }).click();
  await page.getByLabel("Юридическое лицо для предложений").selectOption(ENTITY_A);

  const offers = page.locator(".desktop-records");
  await expect(offers).toContainText("1200.0000 KZT");
  await expect(offers).toContainText("100.0000 KZT");
  await expect(offers).toContainText("Упаковка / EA × 12.000");
  await expect(offers).toContainText("Базовая единица / EA");
  await expect(offers).toContainText("Минимальный заказ: 2.000 EA");
  await expect(offers).toContainText("Кратность заказа: 6.000 EA");
  await expect(offers).toContainText("future_basis_code / EA");
  await expect(offers).toContainText("future_quantity_rule: 3.000 EA");
  const loadedPrices = await offers.locator("tbody tr td:nth-child(2)").allTextContents();
  const loadedProductRows = await offers.locator("tbody tr td:first-child").allTextContents();
  const offerRequestCount = offerRequests.length;

  await page.getByRole("button", { name: "Язык интерфейса", exact: true }).click();
  await expect(page.locator("html")).toHaveAttribute("lang", "kk");
  await expect(offers).toContainText("Қаптама / EA × 12.000");
  await expect(offers).toContainText("Негізгі өлшем бірлігі / EA");
  await expect(offers).toContainText("Ең аз тапсырыс: 2.000 EA");
  await expect(offers).toContainText("Тапсырыс еселігі: 6.000 EA");
  await expect(offers).toContainText("future_basis_code / EA");
  await expect(offers).toContainText("future_quantity_rule: 3.000 EA");
  await expect(offers).not.toContainText("package");
  await expect(offers).not.toContainText("minimum_order");
  await expect(offers).not.toContainText("order_multiple");
  expect(await offers.locator("tbody tr td:nth-child(2)").allTextContents()).toEqual(loadedPrices);
  expect(await offers.locator("tbody tr td:first-child").allTextContents()).toEqual(loadedProductRows);
  expect(offerRequests).toHaveLength(offerRequestCount);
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


const retryErrorScenarios = [
  {
    name: "404 missing route",
    expectedMessage: /Маршрут SIM API недоступен/,
    fail: async (route: any) => route.fulfill({
      status: 404,
      contentType: "text/html",
      body: "<!doctype html><title>404</title><h1>Not found</h1>",
    }),
  },
  {
    name: "503 not configured",
    expectedMessage: /Серверная авторизация или API пока не настроены/,
    fail: async (route: any) => fulfillJson(route, 503, { detail: "authentication_not_configured" }),
  },
  {
    name: "network unavailable",
    expectedMessage: /Не удалось связаться с SIM API/,
    fail: async (route: any) => route.abort("failed"),
  },
] as const;

const retryViewports = [
  { name: "desktop", width: 1280, height: 800, minButtonHeight: 36 },
  { name: "mobile", width: 390, height: 844, minButtonHeight: 32 },
] as const;

for (const scenario of retryErrorScenarios) {
  for (const viewport of retryViewports) {
    test(`session retry button is accessible for ${scenario.name} in ${viewport.name} light layout`, async ({ page }) => {
      await page.setViewportSize({ width: viewport.width, height: viewport.height });
      await page.emulateMedia({ colorScheme: "light" });
      let sessionCalls = 0;
      const apiRequests: Array<{ method: string; path: string }> = [];
      page.on("request", (request) => {
        const pathname = new URL(request.url()).pathname;
        if (pathname.startsWith("/v1/")) apiRequests.push({ method: request.method(), path: pathname });
      });
      await page.route((url: URL) => new URL(url).pathname === "/v1/auth/session", async (route: any) => {
        sessionCalls += 1;
        if (sessionCalls === 1) await scenario.fail(route);
        else if (sessionCalls === 2) {
          await fulfillJson(route, 200, { tenants: [{ id: TENANT_A, name: "Synthetic Tenant Alpha" }] });
        } else {
          await fulfillJson(route, 500, { detail: "unexpected_duplicate_session_check" });
        }
      });

      await page.goto("/workspace");
      const banner = page.locator(".prototype-banner");
      const status = banner.getByRole("status");
      const retry = banner.getByRole("button", { name: "Проверить подключение", exact: true });
      const organization = page.getByLabel("Организация");
      await expect(status).toContainText(scenario.expectedMessage);
      await expect(retry).toBeVisible();
      await expect(retry).toBeEnabled();
      await expect(status.getByRole("button")).toHaveCount(0);
      await expect(organization).toBeDisabled();

      const visual = await retry.evaluate((element: Element) => {
        const buttonStyle = getComputedStyle(element);
        const bannerStyle = getComputedStyle(element.closest(".prototype-banner") as Element);
        const rect = element.getBoundingClientRect();
        return {
          text: buttonStyle.color,
          background: buttonStyle.backgroundColor,
          outlineColor: buttonStyle.outlineColor,
          outlineWidth: buttonStyle.outlineWidth,
          outlineStyle: buttonStyle.outlineStyle,
          focusVisible: element.matches(":focus-visible"),
          rect: { x: rect.x, y: rect.y, width: rect.width, height: rect.height, right: rect.right, bottom: rect.bottom },
          banner: { top: bannerStyle.top, background: bannerStyle.backgroundColor },
        };
      });
      expect(contrastRatio(visual.text, visual.background)).toBeGreaterThanOrEqual(4.5);
      expect(visual.rect.height).toBeGreaterThanOrEqual(viewport.minButtonHeight);
      expect(visual.rect.x).toBeGreaterThanOrEqual(0);
      expect(visual.rect.right).toBeLessThanOrEqual(viewport.width);
      const dimensions = await page.evaluate(() => ({
        viewport: window.innerWidth,
        document: document.documentElement.scrollWidth,
      }));
      expect(dimensions.document).toBeLessThanOrEqual(dimensions.viewport);

      await focusByKeyboard(page, retry);
      const focusVisual = await retry.evaluate((element: Element) => {
        const style = getComputedStyle(element);
        return { visible: element.matches(":focus-visible"), width: style.outlineWidth, style: style.outlineStyle, color: style.outlineColor };
      });
      expect(focusVisual.visible).toBe(true);
      expect(focusVisual.style).not.toBe("none");
      expect(Number.parseFloat(focusVisual.width)).toBeGreaterThan(0);
      expect(contrastRatio(focusVisual.color, visual.banner.background)).toBeGreaterThanOrEqual(3);

      await page.keyboard.press("Enter");
      await expect(organization).toBeEnabled();
      await expect(organization).toHaveValue("");
      await expect(page.getByRole("option", { name: "Synthetic Tenant Alpha" })).toHaveCount(1);
      await expect(page.getByText("Synthetic Alpha product", { exact: true })).toHaveCount(0);
      expect(sessionCalls).toBe(2);
      expect(apiRequests).toEqual([
        { method: "GET", path: "/v1/auth/session" },
        { method: "GET", path: "/v1/auth/session" },
      ]);
    });
  }
}


test("skip link follows RU/KZ locale and reaches main content by keyboard", async ({ page }) => {
  await mockNoSession(page);
  await page.goto("/workspace");

  const russianSkipLink = page.getByRole("link", { name: "Перейти к основному содержимому", exact: true });
  await expect(russianSkipLink).toHaveAttribute("href", "#main-content");
  await focusByKeyboard(page, russianSkipLink);
  await expect(russianSkipLink).toBeFocused();
  await expect(russianSkipLink).toBeVisible();
  await page.keyboard.press("Enter");
  await expect(page).toHaveURL(/#main-content$/);

  await page.getByRole("button", { name: "Язык интерфейса" }).click();
  await expect(page.getByRole("heading", { name: "SIM жұмыс ортасы" })).toBeVisible();
  const kazakhSkipLink = page.getByRole("link", { name: "Негізгі мазмұнға өту", exact: true });
  await expect(kazakhSkipLink).toHaveAttribute("href", "#main-content");
  await page.evaluate(() => {
    window.history.replaceState(null, "", window.location.pathname + window.location.search);
    (document.activeElement as HTMLElement | null)?.blur();
  });
  await focusByKeyboard(page, kazakhSkipLink);
  await expect(kazakhSkipLink).toBeFocused();
  await expect(kazakhSkipLink).toBeVisible();
  await page.keyboard.press("Enter");
  await expect(page).toHaveURL(/#main-content$/);
});


const responsiveA11yViewports = [
  { name: "phone", width: 390, height: 844 },
  { name: "tablet", width: 768, height: 1024 },
  { name: "desktop", width: 1280, height: 800 },
] as const;

for (const viewport of responsiveA11yViewports) {
  test(`RU/KZ language switcher is keyboard accessible on ${viewport.name}`, async ({ page }) => {
    await page.setViewportSize({ width: viewport.width, height: viewport.height });
    await mockNoSession(page);
    await page.goto("/workspace");

    const language = page.locator(".language-button");
    await expect(page.getByRole("button", { name: "Язык интерфейса", exact: true })).toBeVisible();
    await focusByKeyboard(page, language);
    await expectVisibleKeyboardFocus(language);
    await page.keyboard.press("Enter");
    await expect(language).toHaveAttribute("aria-label", "Интерфейс тілі");
    await expect(language).toHaveText("Русский");
    await expect(page.locator("html")).toHaveAttribute("lang", "kk");

    await expectVisibleKeyboardFocus(language);
    await page.keyboard.press("Space");
    await expect(language).toHaveAttribute("aria-label", "Язык интерфейса");
    await expect(language).toHaveText("Қазақша");
    await expect(page.locator("html")).toHaveAttribute("lang", "ru");

    const dimensions = await page.evaluate(() => ({
      viewport: window.innerWidth,
      document: document.documentElement.scrollWidth,
    }));
    expect(dimensions.document).toBeLessThanOrEqual(dimensions.viewport);
  });

  test(`workspace navigation is keyboard operable on ${viewport.name}`, async ({ page }) => {
    await page.setViewportSize({ width: viewport.width, height: viewport.height });
    await mockNoSession(page);
    await page.goto("/workspace");

    const catalog = page.getByRole("button", { name: "Каталог", exact: true });
    if (viewport.width <= 820) {
      const menu = page.locator(".mobile-menu-toggle");
      await expect(menu).toBeVisible();
      await focusByKeyboard(page, menu);
      await expectVisibleKeyboardFocus(menu);
      await page.keyboard.press("Enter");
      await expect(menu).toHaveAttribute("aria-expanded", "true");
      await expect(page.getByRole("navigation", { name: "Разделы" })).toBeVisible();
    } else {
      await expect(page.locator(".mobile-menu-toggle")).toBeHidden();
    }

    await focusByKeyboard(page, catalog);
    await expectVisibleKeyboardFocus(catalog);
    await page.keyboard.press("Enter");
    await expect(catalog).toHaveAttribute("aria-current", "page");
    if (viewport.width <= 820) {
      await expect(page.locator(".mobile-menu-toggle")).toHaveAttribute("aria-expanded", "false");
    }
  });
}

for (const viewport of responsiveA11yViewports.filter((item) => item.width <= 820)) {
  test(`Escape restores focus from the ${viewport.name} navigation to its toggle`, async ({ page }) => {
    await page.setViewportSize({ width: viewport.width, height: viewport.height });
    await mockNoSession(page);
    await page.goto("/workspace");

    const menu = page.locator(".mobile-menu-toggle");
    await focusByKeyboard(page, menu);
    await page.keyboard.press("Enter");
    await expect(menu).toHaveAttribute("aria-expanded", "true");

    const catalog = page.getByRole("button", { name: "Каталог", exact: true });
    await focusByKeyboard(page, catalog);
    await expectVisibleKeyboardFocus(catalog);
    await page.keyboard.press("Escape");

    await expect(menu).toHaveAttribute("aria-expanded", "false");
    await expectVisibleKeyboardFocus(menu);
  });
}



const keyboardSectionTargets = [
  { name: "overview", label: "Обзор", heading: "Рабочая среда SIM" },
  { name: "catalog", label: "Каталог", heading: "Каталог товаров" },
  { name: "suppliers", label: "Поставщики", heading: "Поставщики" },
] as const;

for (const viewport of [
  { name: "phone", width: 390, height: 844 },
  { name: "tablet", width: 768, height: 1024 },
]) {
  for (const section of keyboardSectionTargets) {
    test(`keyboard selects and reselects the ${section.name} section on ${viewport.name}`, async ({ page }) => {
      await page.setViewportSize({ width: viewport.width, height: viewport.height });
      await mockNoSession(page);
      await page.goto("/workspace");

      const menu = page.locator(".mobile-menu-toggle");
      const navItem = page.getByRole("button", { name: section.label, exact: true });
      const heading = page.getByRole("heading", { name: section.heading, level: 1 });

      for (let selection = 0; selection < 2; selection += 1) {
        await focusByKeyboard(page, menu);
        await expectVisibleKeyboardFocus(menu);
        await page.keyboard.press("Enter");
        await expect(menu).toHaveAttribute("aria-expanded", "true");

        await focusByKeyboard(page, navItem);
        await expectVisibleKeyboardFocus(navItem);
        await page.keyboard.press("Enter");

        await expect(menu).toHaveAttribute("aria-expanded", "false");
        await expect(heading).toBeVisible();
        await expectVisibleKeyboardFocus(heading);

        // The responsive sidebar is visibility-hidden while closed, so verify
        // its active item only after reopening it in the accessibility tree.
        await focusByKeyboard(page, menu);
        await page.keyboard.press("Enter");
        await expect(menu).toHaveAttribute("aria-expanded", "true");
        await expect(navItem).toHaveAttribute("aria-current", "page");
        await page.keyboard.press("Escape");
        await expect(menu).toHaveAttribute("aria-expanded", "false");
        await expectVisibleKeyboardFocus(menu);
      }
    });
  }
}


test("entry page starts ZITADEL login and reports callback failure without demo access", async ({ page }) => {
  await page.goto("/?auth_error=login_failed");
  const login = page.getByRole("link", { name: "Войти через ZITADEL" });
  await expect(login).toHaveAttribute("href", "/v1/auth/login");
  const loginError = page.locator(".entry-actions p.api-error[role='alert']");
  await expect(loginError).toContainText(/Не удалось завершить вход/);
  await expect(page.getByRole("link", { name: /Перейти к рабочей области/ })).toHaveCount(0);
});


test("mobile supplier offer cards localize quantity terms without changing loaded values", async ({ page }) => {
  const offerRequests: string[] = [];
  page.on("request", (request) => {
    if (new URL(request.url()).pathname.endsWith("/offer-versions")) offerRequests.push(request.url());
  });
  await page.setViewportSize({ width: 390, height: 844 });
  await mockReadApi(page);
  await page.goto("/workspace");
  await page.getByLabel("Организация").selectOption(TENANT_A);
  await page.locator(".mobile-menu-toggle").click();
  await page.getByRole("button", { name: "Поставщики", exact: true }).click();
  await page.getByRole("button", { name: /Synthetic Alpha supplier/ }).click();
  await page.getByLabel("Юридическое лицо для предложений").selectOption(ENTITY_A);

  const card = page.locator(".mobile-record-list .record-card");
  await expect(card).toHaveCount(1);
  await expect(card).toContainText("Условия количества: Минимальный заказ: 2.000 EA");
  const titleBefore = await card.locator("strong").innerText();
  const priceBefore = await card.locator("span").nth(0).innerText();
  const priceValueBefore = priceBefore.slice(priceBefore.indexOf(": ") + 2);
  const requestCount = offerRequests.length;
  expect(offerRequests.length).toBeGreaterThan(0);

  await page.getByRole("button", { name: "Язык интерфейса", exact: true }).click();
  await expect(page.locator("html")).toHaveAttribute("lang", "kk");
  await expect(card).toContainText("Сан шарттары: Ең аз тапсырыс: 2.000 EA");
  expect(await card.locator("strong").innerText()).toBe(titleBefore);
  const priceAfter = await card.locator("span").nth(0).innerText();
  expect(priceAfter.slice(priceAfter.indexOf(": ") + 2)).toBe(priceValueBefore);
  expect(offerRequests).toHaveLength(requestCount);
});


test("mobile offer cards meet 320px readability and semantic-list baseline", async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 780 });
  await page.emulateMedia({ colorScheme: "light" });
  await mockReadApi(page);
  await page.goto("/workspace");
  await page.getByLabel("Организация").selectOption(TENANT_A);
  await page.locator(".mobile-menu-toggle").click();
  await page.getByRole("button", { name: "Поставщики", exact: true }).click();
  await page.getByRole("button", { name: /Synthetic Alpha supplier/ }).click();
  await page.getByLabel("Юридическое лицо для предложений").selectOption(ENTITY_A);

  const list = page.locator(".mobile-record-list");
  const card = list.locator(".record-card");
  await expect(list).toBeVisible();
  await expect(card).toHaveCount(1);
  expect(await list.evaluate((element) => element.tagName)).toBe("UL");
  expect(await card.evaluate((element) => element.tagName)).toBe("LI");
  await expect(card).toContainText("Synthetic Alpha product");
  await expect(card).toContainText("1200.0000 KZT");
  await expect(card).toContainText("Минимальный заказ: 2.000 EA");

  const visual = await card.evaluate((element) => {
    const title = element.querySelector("strong");
    if (!title) throw new Error("Offer card title is missing");
    const cardStyle = getComputedStyle(element);
    const titleStyle = getComputedStyle(title);
    const rect = element.getBoundingClientRect();
    return {
      bodyFontSize: Number.parseFloat(cardStyle.fontSize),
      titleFontSize: Number.parseFloat(titleStyle.fontSize),
      bodyColor: cardStyle.color,
      titleColor: titleStyle.color,
      background: cardStyle.backgroundColor,
      left: rect.left,
      right: rect.right,
      focusableCount: element.querySelectorAll("a, button, input, select, textarea, [tabindex]").length,
    };
  });
  expect(visual.bodyFontSize).toBeGreaterThanOrEqual(12);
  expect(visual.titleFontSize).toBeGreaterThanOrEqual(14);
  expect(contrastRatio(visual.bodyColor, visual.background)).toBeGreaterThanOrEqual(4.5);
  expect(contrastRatio(visual.titleColor, visual.background)).toBeGreaterThanOrEqual(4.5);
  expect(visual.left).toBeGreaterThanOrEqual(0);
  expect(visual.right).toBeLessThanOrEqual(320);
  expect(visual.focusableCount).toBe(0);
  const dimensions = await page.evaluate(() => ({
    viewport: window.innerWidth,
    document: document.documentElement.scrollWidth,
  }));
  expect(dimensions.document).toBeLessThanOrEqual(dimensions.viewport);
});
