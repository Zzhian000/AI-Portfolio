import { describe, expect, it } from "vitest";
import { deepDiveSummaryView } from "../deep-dive/V2DeepDivePage";
import { interviewSummaryView } from "./V2InterviewPage";

describe("interview summary normalization", () => {
  it("keeps string lists and the practice-only disclaimer", () => {
    const result = interviewSummaryView({
      overall: "回答覆盖了项目背景。",
      strengths: ["说明了个人贡献", { text: "给出了证据来源" }],
      improvements: "不是数组",
      disclaimer: "仅用于练习。",
    });

    expect(result.overall).toBe("回答覆盖了项目背景。");
    expect(result.strengths).toEqual(["说明了个人贡献", "给出了证据来源"]);
    expect(result.improvements).toEqual([]);
    expect(result.disclaimer).toBe("仅用于练习。");
  });

  it("returns safe defaults for missing summary data", () => {
    const result = deepDiveSummaryView(null);

    expect(result.overall).toContain("只基于");
    expect(result.strengths).toEqual([]);
    expect(result.improvements).toEqual([]);
    expect(result.disclaimer).toContain("不代表录用结论");
  });
});

