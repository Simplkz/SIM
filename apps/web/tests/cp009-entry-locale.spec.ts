import { expect, test } from "@playwright/test";

async function focusByKeyboard(page: any, target: any) {
  for (let attempt = 0; attempt < 12; attempt += 1) {
    await page.keyboard.press("Tab");
    if (await target.evaluate((element: Element) => element === document.activeElement)) return;
  }
  throw new Error("The entry language switch was not reachable by keyboard");
}

test("entry locale switch is keyboard accessible and localizes the login error", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/?auth_error=login_failed");

  const language = page.locator(".entry-language-button");
  await expect(language).toHaveAttribute("aria-label", "Язык интерфейса");
  await focusByKeyboard(page, language);
  await expect(language).toBeFocused();
  await expect(language).toHaveCSS("outline-style", "solid");
  await page.keyboard.press("Enter");

  await expect(page.locator("html")).toHaveAttribute("lang", "kk");
  await expect(page.getByRole("heading", { name: /Жеткізілімдердегі тәртіп/ })).toBeVisible();
  await expect(page.getByRole("link", { name: "ZITADEL арқылы кіру" })).toHaveAttribute("href", "/v1/auth/login");
  await expect(language).toHaveAttribute("aria-label", "Интерфейс тілі");
  await expect(page.locator(".entry-actions p.api-error[role='alert']")).toContainText("Кіруді аяқтау мүмкін болмады");
  await expect(page.getByRole("status")).toHaveText("Интерфейс тілі қазақшаға ауыстырылды.");
  await expect(language).toBeFocused();

  const dimensions = await page.evaluate(() => ({
    viewport: window.innerWidth,
    document: document.documentElement.scrollWidth,
  }));
  expect(dimensions.document).toBeLessThanOrEqual(dimensions.viewport);

  await page.keyboard.press("Enter");
  await expect(page.locator("html")).toHaveAttribute("lang", "ru");
  await expect(page.getByRole("status")).toHaveText("Язык интерфейса переключён на русский.");
  await expect(language).toBeFocused();
});

test("entry language preference is reused by the workspace and after navigation", async ({ page }) => {
  await page.route("**/v1/auth/session", (route) => route.fulfill({
    status: 401,
    contentType: "application/json",
    body: JSON.stringify({ detail: "authentication_required" }),
  }));

  await page.goto("/");
  await page.getByRole("button", { name: "Язык интерфейса", exact: true }).click();
  await expect(page.locator("html")).toHaveAttribute("lang", "kk");
  await expect(page.getByRole("heading", { name: /Жеткізілімдердегі тәртіп/ })).toBeVisible();

  await page.goto("/workspace");
  await expect(page.locator("html")).toHaveAttribute("lang", "kk");
  await expect(page.getByRole("heading", { name: "SIM жұмыс ортасы" })).toBeVisible();
  await expect(page.getByRole("button", { name: "Интерфейс тілі", exact: true })).toHaveText("Русский");

  await page.goto("/");
  await expect(page.locator("html")).toHaveAttribute("lang", "kk");
  await expect(page.getByRole("link", { name: "ZITADEL арқылы кіру" })).toBeVisible();
});

test("entry and workspace tabs synchronize locale, clear it, and remain usable after a tab closes", async ({ page }) => {
  const workspaceTab = await page.context().newPage();
  await workspaceTab.route("**/v1/auth/session", (route) => route.fulfill({
    status: 401,
    contentType: "application/json",
    body: JSON.stringify({ detail: "authentication_required" }),
  }));

  await page.goto("/");
  await workspaceTab.goto("/workspace");

  await page.getByRole("button", { name: "Язык интерфейса", exact: true }).click();
  await expect(page.locator("html")).toHaveAttribute("lang", "kk");
  await expect(workspaceTab.locator("html")).toHaveAttribute("lang", "kk");
  await expect(workspaceTab.getByRole("heading", { name: "SIM жұмыс ортасы" })).toBeVisible();
  await expect(workspaceTab.locator(".sr-only[role='status']")).toHaveText("Интерфейс тілі басқа қойындыда өзгертілді.");

  await workspaceTab.getByRole("button", { name: "Интерфейс тілі", exact: true }).click();
  await expect(workspaceTab.locator("html")).toHaveAttribute("lang", "ru");
  await expect(page.locator("html")).toHaveAttribute("lang", "ru");
  await expect(page.locator(".sr-only[role='status']")).toHaveText("Язык интерфейса изменён в другой вкладке.");

  await workspaceTab.getByRole("button", { name: "Язык интерфейса", exact: true }).click();
  await expect(workspaceTab.locator("html")).toHaveAttribute("lang", "kk");
  await expect(page.locator("html")).toHaveAttribute("lang", "kk");
  await workspaceTab.evaluate(() => window.localStorage.removeItem("sim.locale"));
  await expect(page.locator("html")).toHaveAttribute("lang", "ru");
  await expect(page.locator(".sr-only[role='status']")).toHaveText("Язык интерфейса изменён в другой вкладке.");

  await workspaceTab.close();
  await page.getByRole("button", { name: "Язык интерфейса", exact: true }).click();
  await expect(page.locator("html")).toHaveAttribute("lang", "kk");
  await expect(page.getByRole("button", { name: "Интерфейс тілі", exact: true })).toHaveText("Русский");
  await expect.poll(() => page.evaluate(() => window.localStorage.getItem("sim.locale"))).toBe("kk");
});

test("invalid saved locale falls back to Russian", async ({ page }) => {
  await page.addInitScript(() => window.localStorage.setItem("sim.locale", "en"));
  await page.goto("/");

  await expect(page.locator("html")).toHaveAttribute("lang", "ru");
  await expect(page.getByRole("heading", { name: /Порядок в поставках/ })).toBeVisible();
  await expect(page.getByRole("button", { name: "Язык интерфейса", exact: true })).toHaveText("Қазақша");
});

test("entry screen keeps its layout at a narrow 320px phone width", async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 740 });
  await page.goto("/");
  await page.getByRole("button", { name: "Язык интерфейса", exact: true }).click();

  const dimensions = await page.evaluate(() => ({
    viewport: window.innerWidth,
    document: document.documentElement.scrollWidth,
    layout: [".entry-page", ".entry-visual", ".visual-content"].map((selector) => {
      const element = document.querySelector(selector)!;
      const rect = element.getBoundingClientRect();
      const styles = getComputedStyle(element);
      return {
        selector,
        left: Math.round(rect.left),
        right: Math.round(rect.right),
        width: Math.round(rect.width),
        overflow: styles.overflow,
        scrollWidth: element.scrollWidth,
        clientWidth: element.clientWidth,
      };
    }),
    roots: [document.documentElement, document.body].map((element) => ({
      tag: element.tagName,
      scrollWidth: element.scrollWidth,
      clientWidth: element.clientWidth,
    })),
    internallyOverflowing: Array.from(document.querySelectorAll("body *"))
      .filter((element) => element.scrollWidth > element.clientWidth + 1)
      .map((element) => ({
        tag: element.tagName.toLowerCase(),
        className: typeof element.className === "string" ? element.className : "",
        text: element.textContent?.trim().slice(0, 60) ?? "",
        scrollWidth: element.scrollWidth,
        clientWidth: element.clientWidth,
      }))
      .slice(0, 8),
    overflowing: Array.from(document.querySelectorAll("body *"))
      .map((element) => ({
        element: element.tagName.toLowerCase(),
        className: typeof element.className === "string" ? element.className : "",
        text: element.textContent?.trim().slice(0, 60) ?? "",
        right: Math.round(element.getBoundingClientRect().right),
      }))
      .filter((element) => element.right > window.innerWidth + 1)
      .slice(0, 8),
  }));
  expect(dimensions.document, JSON.stringify(dimensions)).toBeLessThanOrEqual(dimensions.viewport);
  await expect(page.getByRole("button", { name: "Интерфейс тілі" })).toBeVisible();
});

test("entry footnote meets the normal-text contrast threshold", async ({ page }) => {
  await page.goto("/");

  const contrastRatio = await page.locator(".entry-footnote").evaluate((element) => {
    function luminance(color: string) {
      const channels = color.match(/[\d.]+/g)?.slice(0, 3).map(Number);
      if (!channels || channels.length !== 3) throw new Error(`Unexpected computed color: ${color}`);
      const [r, g, b] = channels.map((channel) => {
        const srgb = channel / 255;
        return srgb <= 0.04045 ? srgb / 12.92 : ((srgb + 0.055) / 1.055) ** 2.4;
      });
      return 0.2126 * r + 0.7152 * g + 0.0722 * b;
    }

    const foreground = luminance(getComputedStyle(element).color);
    const background = luminance(getComputedStyle(document.querySelector(".entry-page")!).backgroundColor);
    const [lighter, darker] = [foreground, background].sort((a, b) => b - a);
    return (lighter + 0.05) / (darker + 0.05);
  });

  expect(contrastRatio).toBeGreaterThanOrEqual(4.5);
});

test("entry animations respect the reduced-motion preference", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/");

  await expect(page.locator(".visual-content")).toHaveCSS("animation-duration", "1e-05s");
  await expect(page.locator(".visual-orbit").first()).toHaveCSS("animation-iteration-count", "1");
  await expect(page.locator(".entry-language-button")).toHaveCSS("transition-duration", "1e-05s");
  await expect(page.locator(".entry-panel")).toBeVisible();
});

for (const viewport of [
  { name: "tablet", width: 768, height: 1024 },
  { name: "desktop", width: 1280, height: 800 },
]) {
  test(`localized entry screen has no horizontal overflow on ${viewport.name}`, async ({ page }) => {
    await page.setViewportSize({ width: viewport.width, height: viewport.height });
    await page.goto("/");
    await page.getByRole("button", { name: "Язык интерфейса", exact: true }).click();
    await expect(page.locator("html")).toHaveAttribute("lang", "kk");

    const dimensions = await page.evaluate(() => ({
      viewport: window.innerWidth,
      document: document.documentElement.scrollWidth,
    }));
    expect(dimensions.document).toBeLessThanOrEqual(dimensions.viewport);
  });
}
