import { expect, test, type Page } from "@playwright/test";

const TENANT_A = "00000000-0000-4000-8000-000000000001";
const TENANT_B = "00000000-0000-4000-8000-000000000002";

type ApiPayload = {
  detail?: string;
  tenants?: Array<{ id: string; name: string }>;
  tenant_id?: string;
  name?: string;
  records?: Array<{ tenant_id: string }>;
  monitoring?: { record_versions?: number };
};
type ApiResult = { status: number; body: ApiPayload | null };

test.skip(
  process.env.SIMA_LOOPBACK_API_E2E !== "true",
  "The FastAPI loopback process is started only by the dedicated GitHub Actions check.",
);

async function apiGet(page: Page, path: string, tenantId?: string): Promise<ApiResult> {
  return page.evaluate(async ({ requestPath, selectedTenant }) => {
    const headers = new Headers({ Accept: "application/json" });
    if (selectedTenant) headers.set("X-SIMA-Tenant-ID", selectedTenant);
    const response = await fetch(requestPath, {
      method: "GET",
      headers,
      credentials: "same-origin",
      cache: "no-store",
    });
    const body = await response.json().catch(() => null) as ApiPayload | null;
    return { status: response.status, body };
  }, { requestPath: path, selectedTenant: tenantId });
}

async function setSyntheticSession(page: Page, value: string): Promise<void> {
  await page.context().addCookies([{
    name: "sima_session",
    value,
    domain: "127.0.0.1",
    path: "/v1",
    httpOnly: true,
    secure: false,
    sameSite: "Strict",
  }]);
}

test("same-origin rewrite reaches FastAPI and enforces synthetic tenant session scope", async ({ page }) => {
  await page.goto("/workspace");

  try {
    const anonymousSession = await apiGet(page, "/v1/auth/session");
    const anonymousDashboard = await apiGet(
      page,
      "/v1/synthetic/integration/dashboard",
      TENANT_A,
    );
    expect(anonymousSession.status).toBe(401);
    expect(anonymousSession.body?.detail).toBe("authentication_required");
    expect(anonymousDashboard.status).toBe(401);
    expect(anonymousDashboard.body?.detail).toBe("authentication_required");

    await setSyntheticSession(page, "synthetic-session-a");
    const sessionA = await apiGet(page, "/v1/auth/session");
    expect(sessionA.status).toBe(200);
    expect(sessionA.body?.tenants).toEqual([
      { id: TENANT_A, name: "Synthetic Tenant Alpha" },
    ]);

    const contextA = await apiGet(page, "/v1/tenant-context", TENANT_A);
    expect(contextA.status).toBe(200);
    expect(contextA.body?.tenant_id).toBe(TENANT_A);

    const dashboardA = await apiGet(
      page,
      "/v1/synthetic/integration/dashboard",
      TENANT_A,
    );
    expect(dashboardA.status).toBe(200);
    expect(dashboardA.body?.tenant_id).toBe(TENANT_A);
    expect(dashboardA.body?.monitoring?.record_versions).toBeGreaterThan(0);
    expect(dashboardA.body?.records?.length).toBeGreaterThan(0);
    expect(dashboardA.body?.records?.every((row) => row.tenant_id === TENANT_A)).toBe(true);

    const foreignTenant = await apiGet(
      page,
      "/v1/synthetic/integration/dashboard",
      TENANT_B,
    );
    expect(foreignTenant.status).toBe(404);
    expect(foreignTenant.body?.detail).toBe("tenant_not_available");

    await setSyntheticSession(page, "synthetic-session-b");
    const dashboardB = await apiGet(
      page,
      "/v1/synthetic/integration/dashboard",
      TENANT_B,
    );
    expect(dashboardB.status).toBe(200);
    expect(dashboardB.body?.tenant_id).toBe(TENANT_B);
    expect(dashboardB.body?.monitoring?.record_versions).toBe(0);
    expect(dashboardB.body?.records).toEqual([]);

    await setSyntheticSession(page, "synthetic-session-a");
    const dashboardAAfterRejection = await apiGet(
      page,
      "/v1/synthetic/integration/dashboard",
      TENANT_A,
    );
    expect(dashboardAAfterRejection).toEqual(dashboardA);
  } finally {
    await page.context().clearCookies();
  }
});
