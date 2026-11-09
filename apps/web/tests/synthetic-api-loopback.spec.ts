import { expect, test, type Page } from "@playwright/test";

const TENANT_A = "00000000-0000-4000-8000-000000000001";
const TENANT_B = "00000000-0000-4000-8000-000000000002";

type RunSummary = { run_id: string; mode: string; status: string; error_code?: string | null };
type ApiPayload = {
  detail?: string;
  tenants?: Array<{ id: string; name: string }>;
  tenant_id?: string;
  name?: string;
  records?: Array<{ tenant_id: string }>;
  run?: RunSummary;
  sync_checkpoint?: { full_snapshot_id: string | null; delta_cursor_available: boolean };
  monitoring?: { record_versions?: number; runs?: RunSummary[] };
};
type ApiResult = { status: number; body: ApiPayload | null; cacheControl?: string | null };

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
    return { status: response.status, body, cacheControl: response.headers.get("cache-control") };
  }, { requestPath: path, selectedTenant: tenantId });
}

async function apiPost(
  page: Page,
  path: string,
  tenantId: string,
  mode: "full" | "delta",
): Promise<ApiResult> {
  return page.evaluate(async ({ requestPath, selectedTenant, syncMode }) => {
    const response = await fetch(requestPath, {
      method: "POST",
      headers: new Headers({
        Accept: "application/json",
        "Content-Type": "application/json",
        "X-SIMA-Tenant-ID": selectedTenant,
      }),
      credentials: "same-origin",
      cache: "no-store",
      body: JSON.stringify({ mode: syncMode }),
    });
    const body = await response.json().catch(() => null) as ApiPayload | null;
    return { status: response.status, body, cacheControl: response.headers.get("cache-control") };
  }, { requestPath: path, selectedTenant: tenantId, syncMode: mode });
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

test("owner-registered ZITADEL callback alias reaches FastAPI and stays fail-closed when OIDC is unset", async ({ page }) => {
  await page.goto("/workspace");

  try {
    const callback = await apiGet(
      page,
      "/api/auth/callback/zitadel?code=synthetic-code&state=synthetic-state",
    );
    expect(callback.status).toBe(503);
    expect(callback.body?.detail).toBe("authentication_not_configured");
  } finally {
    await page.context().clearCookies();
  }
});

test("same-origin rewrite forwards scoped sync POST and rejects foreign tenant before engine effects", async ({ page }) => {
  await page.goto("/workspace");

  try {
    await setSyntheticSession(page, "synthetic-session-a");
    const dashboardBefore = await apiGet(
      page,
      "/v1/synthetic/integration/dashboard",
      TENANT_A,
    );
    expect(dashboardBefore.status).toBe(200);
    expect(dashboardBefore.body?.monitoring?.record_versions).toBeGreaterThan(0);

    const synced = await apiPost(
      page,
      "/v1/synthetic/integration/sync",
      TENANT_A,
      "full",
    );
    expect(synced.status).toBe(200);
    expect(synced.cacheControl?.split(",").map((value) => value.trim())).toContain("no-store");
    expect(synced.body?.tenant_id).toBe(TENANT_A);
    expect(synced.body?.run?.mode).toBe("full");
    expect(synced.body?.run?.status).toBe("success");

    const dashboardAfterSync = await apiGet(
      page,
      "/v1/synthetic/integration/dashboard",
      TENANT_A,
    );
    expect(dashboardAfterSync.status).toBe(200);
    expect(dashboardAfterSync.body?.records).toEqual(dashboardBefore.body?.records);
    expect(dashboardAfterSync.body?.sync_checkpoint?.full_snapshot_id)
      .toBe(dashboardBefore.body?.sync_checkpoint?.full_snapshot_id);
    expect(dashboardAfterSync.body?.monitoring?.runs?.length)
      .toBe((dashboardBefore.body?.monitoring?.runs?.length ?? 0) + 1);
    expect(dashboardAfterSync.body?.monitoring?.runs?.at(-1)?.run_id)
      .toBe(synced.body?.run?.run_id);

    const deniedSync = await apiPost(
      page,
      "/v1/synthetic/integration/sync",
      TENANT_B,
      "full",
    );
    expect(deniedSync.status).toBe(404);
    expect(deniedSync.body?.detail).toBe("tenant_not_available");

    const dashboardAfterDenial = await apiGet(
      page,
      "/v1/synthetic/integration/dashboard",
      TENANT_A,
    );
    expect(dashboardAfterDenial.body).toEqual(dashboardAfterSync.body);

    await setSyntheticSession(page, "synthetic-session-b");
    const dashboardB = await apiGet(
      page,
      "/v1/synthetic/integration/dashboard",
      TENANT_B,
    );
    expect(dashboardB.status).toBe(200);
    expect(dashboardB.body?.records).toEqual([]);
    expect(dashboardB.body?.monitoring?.record_versions).toBe(0);
    expect(dashboardB.body?.monitoring?.runs).toEqual([]);
  } finally {
    await page.context().clearCookies();
  }
});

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
