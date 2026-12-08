import { beforeEach, describe, expect, it } from "vitest";
import { optimizeBrowserDraftCache } from "./browserCache";

describe("browser cache optimizer", () => {
  beforeEach(() => {
    localStorage.clear();
  });

  it("caps project draft keys without touching unrelated storage", () => {
    localStorage.setItem("unrelated", "keep");
    for (let index = 0; index < 45; index += 1) {
      localStorage.setItem(`career:project:p${index}:summary`, String(index));
    }

    optimizeBrowserDraftCache();

    const drafts = Object.keys(localStorage).filter((key) =>
      key.startsWith("career:project:"),
    );
    expect(drafts).toHaveLength(40);
    expect(localStorage.getItem("unrelated")).toBe("keep");
  });
});
