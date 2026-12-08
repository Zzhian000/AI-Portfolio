import { expect, test } from "@playwright/test";

test("production bundle hides local quick login", async ({ page }, testInfo) => {
  test.skip(testInfo.project.name !== "desktop", "Production bundle is checked once.");
  test.skip(
    process.env.EXPECT_PRODUCTION_BUNDLE !== "1",
    "Only applies to a production preview build.",
  );

  await page.goto("/");
  await expect(page.getByRole("heading", { name: "登录或注册经问" })).toBeVisible();
  await expect(page.getByRole("checkbox", { name: /我已阅读并同意/ })).toBeVisible();
  await expect(page.getByText("本机快速进入（仅开发/测试环境）")).toHaveCount(0);
});
