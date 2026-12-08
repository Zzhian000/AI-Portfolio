import { expect, test } from "@playwright/test";

test("root opens the single-screen phone login", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByRole("heading", { name: "登录或注册经问" })).toBeVisible();
  await expect(page.getByLabel("手机号码")).toBeVisible();
  await expect(page.getByLabel("验证码")).toBeVisible();
  await expect(page.getByRole("button", { name: /登录 \/ 注册/ })).toBeDisabled();
  await page.getByRole("checkbox", { name: /我已阅读并同意/ }).check();
  await expect(page.getByRole("button", { name: /登录 \/ 注册/ })).toBeEnabled();
  await expect(page.getByText(/阿里云|开发环境使用本地验证码/).first()).toBeVisible();
  expect(
    await page.evaluate(() => document.documentElement.scrollHeight - window.innerHeight),
  ).toBeLessThanOrEqual(1);
});

test("privacy policy and terms are publicly available", async ({ page }) => {
  await page.goto("/privacy");
  await expect(page.getByRole("heading", { name: "隐私政策" })).toBeVisible();
  await expect(page.getByText(/智谱 API/).first()).toBeVisible();
  await expect(page.getByText(/最多保留 14 天/)).toBeVisible();
  await expect(
    page.getByText("306493741+Zzhian000@users.noreply.github.com").first(),
  ).toBeVisible();

  await page.goto("/terms");
  await expect(page.getByRole("heading", { name: "用户协议" })).toBeVisible();
  await expect(page.getByText(/不保证录用/)).toBeVisible();
});

test("mobile login has no horizontal or vertical page scroll", async ({ page }) => {
  await page.goto("/login");
  expect(
    await page.evaluate(() => ({
      horizontal: document.documentElement.scrollWidth - window.innerWidth,
      vertical: document.documentElement.scrollHeight - window.innerHeight,
    })),
  ).toEqual({ horizontal: 0, vertical: 0 });
});

test("phone login creates or restores a workspace and survives reload", async ({ page }, testInfo) => {
  test.skip(testInfo.project.name !== "desktop", "Persistent session is covered once.");
  await page.goto("/login");
  await expect(page.getByRole("heading", { name: "登录或注册经问" })).toBeVisible();
  await page.getByRole("checkbox", { name: /我已阅读并同意/ }).check();
  await page.getByLabel("手机号码").fill("13800138000");
  await page.getByRole("button", { name: "获取验证码" }).click();
  await expect(page.getByText(/本地开发验证码/)).toBeVisible();
  await page.getByLabel("验证码").fill("246810");
  await page.getByRole("button", { name: /登录 \/ 注册/ }).click();
  await expect(page).toHaveURL(/\/app$/);
  await page.reload();
  await expect(page).toHaveURL(/\/app$/);
  await expect(page.getByRole("heading", { name: "从一份真实经历，练到面试现场。" })).toBeVisible();
});
