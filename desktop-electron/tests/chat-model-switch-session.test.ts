import { readFileSync } from "fs";
import { join } from "path";
import { describe, expect, it } from "vitest";

const ROOT = join(__dirname, "..");

describe("chat model switching", () => {
  it("clears the active backend session when the chat model picker changes model", () => {
    const src = readFileSync(
      join(ROOT, "src/renderer/src/screens/Chat/Chat.tsx"),
      "utf-8",
    );

    expect(src).toContain("const handleSelectModel = useCallback(");
    expect(src).toContain("await modelConfig.selectModel(provider, model, baseUrl);");
    expect(src).toContain("setQiQiClawSessionId(null);");
    expect(src).toContain("onSelectModel={handleSelectModel}");
    expect(src).not.toContain("onSelectModel={modelConfig.selectModel}");
  });

  it("keeps Base URL when selecting custom credential-pool provider ids", () => {
    const src = readFileSync(
      join(ROOT, "src/renderer/src/screens/Chat/hooks/useModelConfig.ts"),
      "utf-8",
    );

    expect(src).toContain('clean === "custom" || clean.startsWith("custom:")');
    expect(src).toContain("isCustomProvider(provider) ? baseUrl :");
  });
});
