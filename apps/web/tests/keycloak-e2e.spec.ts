import { expect, test } from "@playwright/test";

test("real local Keycloak login, tenant session, read-only catalog, and logout", async ({ page, context }) => {
  test.skip(
    process.env.SIMA_KEYCLOAK_E2E !== "true",
    "Requires the isolated local Keycloak and synthetic PostgreSQL fixture workflow.",
  );

  await page.goto("/");
  await page.getByRole("link", { name: "Войти через Keycloak" }).click();
  await expect(page).toHaveURL(/127\.0\.0\.1:8080\/realms\/sim-dev\/protocol\/openid-connect\/auth/);
  await page.locator("#username").fill("sim.synthetic");
  await page.locator("#password").fill("sim_local_keycloak_only_change_me");
  const callbackResponsePromise = page.waitForResponse((response) => {
    const callbackUrl = new URL(response.url());
    return callbackUrl.origin === "http://127.0.0.1:4173" &&
      callbackUrl.pathname === "/v1/auth/callback";
  }, { timeout: 15_000 }).catch(() => null);
  const simDestinationPromise = page.waitForURL(
    (url) =>
      url.origin === "http://127.0.0.1:4173" &&
      (url.pathname === "/workspace" ||
        (url.pathname === "/" && url.searchParams.has("auth_error"))),
    { waitUntil: "commit", timeout: 15_000 },
  ).then(() => true).catch(() => false);
  await page.locator("#kc-login").click();
  const [callbackResponse, reachedSim] = await Promise.all([
    callbackResponsePromise,
    simDestinationPromise,
  ]);
  if (!callbackResponse || !reachedSim) {
    const currentUrl = new URL(page.url());
    const providerError = (await page.locator("#input-error, #kc-feedback-text").allTextContents())
      .map((value) => value.trim())
      .filter(Boolean)
      .join(" ")
      .slice(0, 240);
    throw new Error(
      `Keycloak browser flow did not return to SIM; callbackSeen=${Boolean(callbackResponse)} ` +
        `finalOrigin=${currentUrl.origin} finalPath=${currentUrl.pathname} ` +
        `genericAuthError=${currentUrl.searchParams.has("auth_error")} ` +
        `providerError=${JSON.stringify(providerError)}`,
    );
  }
  expect(callbackResponse.status()).toBe(303);
  expect(callbackResponse.headers()["location"]).toBe("/workspace");
  const destination = new URL(page.url());
  expect({ origin: destination.origin, pathname: destination.pathname }).toEqual({
    origin: "http://127.0.0.1:4173",
    pathname: "/workspace",
  });
  await expect(page.getByText("Сессия проверена сервером", { exact: true })).toBeVisible();
  await expect(page.getByText(/Пользователь: 11111111/)).toBeVisible();
  await expect(page.getByLabel("Организация")).toBeEnabled();
  await page.getByLabel("Организация").selectOption({ label: "SIM synthetic local tenant" });
  await expect(page.getByText("SIM synthetic local tenant", { exact: true }).first()).toBeVisible();

  const sessionCookie = (await context.cookies()).find((cookie) => cookie.name === "sima_session");
  expect(sessionCookie).toBeTruthy();
  expect(sessionCookie?.httpOnly).toBe(true);
  expect(await page.evaluate(() => Object.keys(window.localStorage))).toEqual([]);

  await page.getByRole("button", { name: "Каталог", exact: true }).click();
  await expect(page.getByText("В каталоге нет записей", { exact: true })).toBeVisible();
  await expect(page.getByText("Synthetic", { exact: false })).toHaveCount(0);

  await page.getByRole("button", { name: "Выйти", exact: true }).click();
  await expect(page).toHaveURL(/127\.0\.0\.1:8080\/realms\/sim-dev\/protocol\/openid-connect\/logout/);
  const logoutConfirmation = page.locator("#kc-logout");
  if (await logoutConfirmation.isVisible().catch(() => false)) {
    await logoutConfirmation.click();
  }
  await page.waitForURL("http://127.0.0.1:4173/");
  await expect(page.getByRole("link", { name: "Войти через Keycloak" })).toBeVisible();
  expect((await context.cookies()).some((cookie) => cookie.name === "sima_session")).toBe(false);
  expect(await page.evaluate(() => Object.keys(window.localStorage))).toEqual([]);
});
