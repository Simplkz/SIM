import { expect, test } from "@playwright/test";

test("opens the synthetic workspace, views the honest catalog empty state, and exits", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByRole("heading", { name: /Порядок в поставках/ })).toBeVisible();
  await expect(page.getByRole("button", { name: "Войти через SSO" })).toBeDisabled();
  await page.getByRole("link", { name: /Открыть синтетическую демонстрацию/ }).click();

  await expect(page.getByText(/ДЕМО · ТОЛЬКО СИНТЕТИКА/)).toBeVisible();
  await expect(page.getByText(/OIDC-вход не подключён/)).toBeVisible();
  await page.getByRole("button", { name: "Каталог", exact: true }).click();
  await expect(page.getByRole("heading", { name: "Каталог", exact: true })).toBeVisible();
  await expect(page.getByRole("heading", { name: "Каталог ещё не подключён" })).toBeVisible();
  await expect(page.getByText(/не показываются вымышленные товары/)).toBeVisible();

  await page.getByRole("link", { name: "Завершить демонстрацию" }).click();
  await expect(page.getByRole("link", { name: /Открыть синтетическую демонстрацию/ })).toBeVisible();
});

test("switching the synthetic organization clears client-side query state", async ({ page }) => {
  await page.goto("/workspace");
  await page.getByRole("button", { name: "Каталог", exact: true }).click();
  const search = page.getByRole("textbox", { name: "Поиск каталога" });
  await search.fill("локальный тестовый запрос");
  await expect(search).toHaveValue("локальный тестовый запрос");

  await page.getByLabel("Организация").selectOption("demo-b");
  await expect(page.getByLabel("Организация")).toHaveValue("demo-b");
  await expect(search).toHaveValue("");
  await expect(page.getByRole("status")).toContainText("организация переключена");
});

test("keyboard controls and mobile navigation work without horizontal overflow", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/");
  const entryOverflow = await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth);
  expect(entryOverflow).toBe(false);
  await page.keyboard.press("Tab");
  await expect(page.getByRole("link", { name: "Перейти к содержимому" })).toBeFocused();
  await page.getByRole("link", { name: /Открыть синтетическую демонстрацию/ }).click();

  const menu = page.getByRole("button", { name: "Открыть навигацию" });
  await expect(menu).toBeVisible();
  await menu.focus();
  await page.keyboard.press("Enter");
  await expect(page.getByRole("button", { name: "Закрыть навигацию" })).toHaveAttribute("aria-expanded", "true");
  await page.keyboard.press("Escape");
  await expect(page.getByRole("button", { name: "Открыть навигацию" })).toHaveAttribute("aria-expanded", "false");

  await page.getByRole("button", { name: "Открыть навигацию" }).click();
  await page.getByRole("button", { name: "Каталог", exact: true }).click();
  await expect(page.getByRole("heading", { name: "Каталог", exact: true })).toBeVisible();
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth);
  expect(overflow).toBe(false);
});

test("RU/KZ dictionary changes the workspace labels", async ({ page }) => {
  await page.goto("/workspace");
  await page.getByRole("button", { name: "Қазақша" }).click();
  await expect(page.getByRole("heading", { name: "SIMA жұмыс ортасы" })).toBeVisible();
  await expect(page.getByLabel("Ұйым")).toBeVisible();
});
