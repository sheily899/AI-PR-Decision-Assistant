import { expect, test } from "@playwright/test";

test("public replay shows a precomputed decision brief without API requests", async ({ page }) => {
  const apiRequests: string[] = [];
  page.on("request", (request) => {
    if (new URL(request.url()).pathname.startsWith("/api/")) apiRequests.push(request.url());
  });

  await page.goto("/#replay/case-001");

  await expect(page.getByText("PUBLIC REPLAY · L2")).toBeVisible();
  await expect(page.getByRole("heading", { name: "Review decision brief" })).toBeVisible();
  await expect(page.getByText("Do all consumers of color_data")).toBeVisible();
  await page.getByRole("button", { name: /SensorData\.py:15/ }).first().click();
  await expect(page.getByRole("dialog", { name: "Code evidence" })).toContainText("b''.join");
  expect(apiRequests).toEqual([]);
});
