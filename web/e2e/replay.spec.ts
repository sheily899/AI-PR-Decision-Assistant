import { expect, test } from "@playwright/test";

test("公开回放展示预计算的中文决策简报且不请求 API", async ({ page }) => {
  const apiRequests: string[] = [];
  page.on("request", (request) => { if (new URL(request.url()).pathname.startsWith("/api/")) apiRequests.push(request.url()); });
  await page.goto("/#replay/case-003");
  await expect(page.locator(".detail-header .eyebrow")).toHaveText("示例结果");
  await expect(page.getByRole("heading", { name: "审阅结果" })).toBeVisible();
  await expect(page.locator(".timeline-panel")).toHaveCount(0);
  await expect(page.locator(".requirement-card")).toHaveCount(3);
  await expect(page.locator(".requirement-card").first()).toHaveCSS("background-color", "rgb(255, 250, 240)");
  await expect(page.locator(".requirement-card h3").first()).toHaveCSS("color", "rgb(41, 37, 31)");
  await expect(page.locator(".focus-card .counter-evidence").first()).toHaveCSS("background-color", "rgba(0, 0, 0, 0)");
  await expect(page.getByText("分析轨迹")).toHaveCount(0);
  await expect(page.getByText("是否存在能绕过规则类型隔离校验的路径")).toBeVisible();
  await page.getByRole("button", { name: /promotion_rule_create\.py:31/ }).first().click();
  await expect(page.getByRole("dialog", { name: "代码片段" })).toContainText("PromotionRuleInput");
  expect(apiRequests).toEqual([]);
});

test("新建审阅的标题说明使用完整内容宽度", async ({ page }) => {
  await page.goto("/");
  await expect(page.locator(".panel-heading").first()).toHaveCSS("display", "block");
});

test("浅色界面的可交互文字保持暖色高对比", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByRole("link", { name: "模型与连接" })).toHaveCSS(
    "color",
    "rgb(98, 85, 71)",
  );
  await expect(page.getByRole("button", { name: "开始分析" })).toHaveCSS(
    "color",
    "rgb(122, 110, 95)",
  );
});

test("公开示例目录使用独立的浅色目录布局", async ({ page }) => {
  await page.goto("/#replay");
  await expect(page.getByRole("heading", { name: "审阅示例目录" })).toBeVisible();
  await expect(page.locator(".replay-entry")).toHaveCount(1);
  await expect(page.locator(".replay-entry")).toHaveCSS("background-color", "rgb(255, 250, 240)");
  await expect(page.getByRole("link", { name: "查看示例" })).toHaveCSS("background-color", "rgb(234, 217, 188)");
});
