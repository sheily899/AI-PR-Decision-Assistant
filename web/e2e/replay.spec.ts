import { expect, test } from "@playwright/test";

test("公开回放展示预计算的中文决策简报且不请求 API", async ({ page }) => {
  const apiRequests: string[] = [];
  page.on("request", (request) => { if (new URL(request.url()).pathname.startsWith("/api/")) apiRequests.push(request.url()); });
  await page.goto("/#replay/case-001");
  await expect(page.getByText("公开回放 · L2")).toBeVisible();
  await expect(page.getByRole("heading", { name: "审阅决策简报" })).toBeVisible();
  await expect(page.getByText("Do all consumers of color_data")).toBeVisible();
  await page.getByRole("button", { name: /SensorData\.py:15/ }).first().click();
  await expect(page.getByRole("dialog", { name: "代码证据" })).toContainText("b''.join");
  expect(apiRequests).toEqual([]);
});
