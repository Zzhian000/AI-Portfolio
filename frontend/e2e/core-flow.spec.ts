import { expect, test, type Page } from "@playwright/test";

const TEST_RESUME =
  "测试材料：本人完成过一个求职助手课程项目，负责需求访谈、PRD、提示词调试和本地测试。项目使用 React 与 FastAPI，记录了 3 轮内部测试结果。没有真实用户留存数据。";

const TEST_JD =
  "测试岗位：AI产品经理。职责包括用户研究、需求分析、PRD、提示词评测、跨团队协作和数据分析。要求能够说明个人贡献、决策依据与验证结果。";

async function enterLocalWorkspace(page: Page) {
  await page.goto("/");
  await expect(page.getByRole("heading", { name: /登录或注册经问/ })).toBeVisible();
  await page.getByRole("button", { name: /本机快速进入/ }).click();
  await expect(page).toHaveURL(/\/app$/, { timeout: 20_000 });
}

async function enterFreshTestWorkspace(page: Page) {
  const phone = `199${Date.now().toString().slice(-8)}`;
  await page.goto("/");
  await page.getByRole("checkbox", { name: /我已阅读并同意/ }).check();
  await page.getByLabel("手机号码").fill(phone);
  await page.getByRole("button", { name: "获取验证码" }).click();
  await expect(page.getByText(/本地开发验证码/)).toBeVisible();
  await page.getByLabel("验证码").fill("246810");
  await page.getByRole("button", { name: /登录 \/ 注册/ }).click();
  await expect(page).toHaveURL(/\/app$/, { timeout: 20_000 });
  return phone;
}

async function answerInterview(page: Page, count: number, final = false) {
  for (let index = 0; index < count; index += 1) {
    const answer = page.getByLabel("回答面试问题");
    await expect(answer).toBeVisible({ timeout: 15_000 });
    await answer.fill(
      `测试回答 ${index + 1}：我负责需求澄清、方案比较和测试执行；团队共同完成原型的部分已明确区分。现有记录可以核对，但没有数据时不会补写结果。`,
    );
    await page.getByRole("button", { name: /发送回答/ }).click();
    if (final && index === count - 1) {
      await expect(page.getByText("面试完成").first()).toBeVisible({ timeout: 25_000 });
    } else {
      await expect(answer).toHaveValue("", { timeout: 20_000 });
    }
  }
}

test("V2 core flow: login, JD polish, interview phases, deep dive and theme", async ({
  page,
}, testInfo) => {
  test.skip(testInfo.project.name !== "desktop", "The full flow is verified once on desktop.");
  const consoleErrors: string[] = [];
  page.on("console", (message) => {
    if (message.type() === "error") consoleErrors.push(message.text());
  });

  await enterFreshTestWorkspace(page);
  await expect(page.getByText("请开始模拟面试吧！")).toBeVisible();
  await expect(page.getByText("热门岗位")).toBeVisible();

  const primaryNavigation = page.getByRole("navigation", { name: "产品功能" });
  await expect(primaryNavigation.getByRole("link")).toHaveCount(5);
  await expect(primaryNavigation.getByRole("link", { name: "首页" })).toBeVisible();
  await expect(primaryNavigation.getByRole("link", { name: "JD判断" })).toBeVisible();
  await expect(primaryNavigation.getByRole("link", { name: "模拟面试" })).toBeVisible();
  await expect(primaryNavigation.getByRole("link", { name: "项目深挖" })).toBeVisible();
  await expect(primaryNavigation.getByRole("link", { name: "更多岗位查询" })).toBeVisible();
  await expect(page.getByRole("link", { name: "岗位列表" })).toHaveCount(0);
  await expect(page.getByRole("link", { name: "报告" })).toHaveCount(0);

  const jobSearch = page.getByLabel("搜索岗位").last();
  await jobSearch.fill("数据分析师");
  await expect(page.getByRole("button", { name: /数据分析师/ }).first()).toBeVisible();

  await primaryNavigation.getByRole("link", { name: "JD判断" }).click();
  await expect(page).toHaveURL(/\/app\/jd$/);
  await page.getByLabel("目标公司", { exact: true }).fill("本地测试公司");
  await page.getByLabel("目标岗位", { exact: true }).fill("AI产品经理");
  await page.getByLabel("用户简历文字内容").fill(TEST_RESUME);
  await page.getByLabel("目标公司招聘信息文字内容").fill(TEST_JD);
  await expect(page.getByLabel("本轮模型")).toHaveValue("builtin");
  await page.getByLabel("本轮模型").selectOption("local_rule");
  await page.getByRole("button", { name: "分析简历" }).click();
  await expect(page.getByText("未凸显的招聘要求")).toBeVisible({ timeout: 30_000 });
  await expect(page.getByText("本次使用本地规则引擎", { exact: true })).toBeVisible();

  await page.getByLabel("给流程助手输入消息").fill("这条要求的缺口是什么？");
  await page.getByRole("button", { name: "发送消息" }).click();
  await expect(page.getByText(/当前优先检查|没有识别到明显/).last()).toBeVisible({
    timeout: 20_000,
  });

  const downloadPromise = page.waitForEvent("download");
  await page.getByRole("button", { name: "导出", exact: true }).click();
  const download = await downloadPromise;
  expect(download.suggestedFilename()).toMatch(/\.pdf$/);

  await page.getByRole("button", { name: "保存并加入投递栏" }).click();
  await expect(page.getByRole("heading", { name: "是否现在开始模拟面试？" })).toBeVisible();
  await page.keyboard.press("Escape");
  await expect(page.getByRole("heading", { name: "是否现在开始模拟面试？" })).toBeHidden();
  await page.getByRole("button", { name: "保存并加入投递栏" }).click();
  await expect(page.getByRole("heading", { name: "是否现在开始模拟面试？" })).toBeVisible();
  await page.getByRole("button", { name: "开始模拟面试" }).click();
  await expect(page).toHaveURL(/\/app\/interview\/[^/]+$/, { timeout: 20_000 });
  await expect(page.getByText("基础面试").first()).toBeVisible();
  await expect(page.getByRole("button", { name: "用户简历" })).toBeVisible();
  await expect(page.getByRole("button", { name: "目标 JD" })).toBeVisible();

  await answerInterview(page, 3);
  await expect(page.getByText("项目深挖").first()).toBeVisible({ timeout: 20_000 });
  await expect(page.getByText(/接下来会进入项目深挖/)).toBeVisible();

  await answerInterview(page, 4);
  await expect(page.getByText("收尾提问").first()).toBeVisible({ timeout: 20_000 });
  await answerInterview(page, 1, true);
  await expect(page.getByText("面试总结", { exact: true })).toBeVisible({
    timeout: 25_000,
  });
  await expect(page.getByText(/不代表.*录用结论/)).toBeVisible();

  await primaryNavigation.getByRole("link", { name: "项目深挖" }).click();
  await expect(page).toHaveURL(/\/app\/deep-dive$/);
  await expect(page.getByText("完整深挖对话")).toBeVisible({ timeout: 20_000 });
  await expect(page.getByText("AI 总结")).toBeVisible();
  await expect(page.getByText("本地测试公司").first()).toBeVisible();

  await page.locator(".v2-sidebar__account > button").click();
  await page.getByRole("link", { name: "设置" }).click();
  await expect(page).toHaveURL(/\/app\/settings$/);
  await expect(page.getByText(/内置智谱 GLM-4\.7-Flash/).first()).toBeVisible();
  await expect(page.getByRole("button", { name: "导出 JSON" })).toBeVisible();
  await expect(page.getByRole("button", { name: "导出 Markdown" })).toBeVisible();
  const darkTheme = page.getByRole("radio", { name: /深色/ });
  const systemTheme = page.getByRole("radio", { name: /跟随系统/ });
  await darkTheme.click();
  await expect(darkTheme).toHaveAttribute("aria-checked", "true");
  await expect(systemTheme).toHaveAttribute("aria-checked", "false");
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
  await page.getByRole("radio", { name: /浅色/ }).click();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "light");

  await page.reload();
  await expect(
    page.getByRole("heading", { name: /把界面和模型.*调整成你习惯的样子/ }),
  ).toBeVisible();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "light");
  expect(consoleErrors).toEqual([]);
  const cleanup = await page.request.delete("/api/v1/workspace", {
    data: { confirmation: "DELETE", passwordless_recent: true },
  });
  expect(cleanup.ok()).toBeTruthy();
});

test("V2 mobile: one-screen login and no horizontal overflow", async ({ page }, testInfo) => {
  test.skip(testInfo.project.name !== "mobile", "Mobile check is covered once.");
  await page.goto("/");
  await expect(page.getByRole("heading", { name: /登录或注册经问/ })).toBeVisible();
  expect(
    await page.evaluate(
      () => document.documentElement.scrollHeight - window.innerHeight,
    ),
  ).toBeLessThanOrEqual(1);

  await page.getByRole("button", { name: /本机快速进入/ }).click();
  await expect(page).toHaveURL(/\/app$/, { timeout: 20_000 });
  await expect(page.getByText("请开始模拟面试吧！")).toBeVisible();
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth - window.innerWidth,
    ),
  ).toBeLessThanOrEqual(1);

  const mobileNavigation = page.getByRole("navigation", { name: "移动端导航" });
  await expect(mobileNavigation.getByRole("link")).toHaveCount(5);

  await mobileNavigation.getByRole("link", { name: "JD判断" }).click();
  await expect(page).toHaveURL(/\/app\/jd$/);
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth - window.innerWidth,
    ),
  ).toBeLessThanOrEqual(1);

  await mobileNavigation.getByRole("link", { name: "模拟面试" }).click();
  await expect(page).toHaveURL(/\/app\/interview$/);
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth - window.innerWidth,
    ),
  ).toBeLessThanOrEqual(1);

  await mobileNavigation.getByRole("link", { name: "项目深挖" }).click();
  await expect(page).toHaveURL(/\/app\/deep-dive$/);
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth - window.innerWidth,
    ),
  ).toBeLessThanOrEqual(1);

  await mobileNavigation.getByRole("link", { name: "岗位" }).click();
  await expect(page).toHaveURL(/\/app\/jobs$/);
  await expect(page.getByText(/不代表实时收录市场上全部招聘岗位/)).toBeVisible();
  await page.getByLabel("搜索岗位").fill("数据分析师");
  await expect(page.getByRole("button", { name: /数据分析师/ }).first()).toBeVisible();
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth - window.innerWidth,
    ),
  ).toBeLessThanOrEqual(1);
});
