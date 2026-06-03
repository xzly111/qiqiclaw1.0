import { beforeEach, describe, expect, it, vi } from "vitest";

const { execFileSpy } = vi.hoisted(() => ({
  execFileSpy: vi.fn(),
}));

vi.mock("child_process", () => ({
  execFile: execFileSpy,
  default: { execFile: execFileSpy },
}));

vi.mock("../src/main/installer", () => ({
  QIQICLAW_PYTHON: "/tmp/qiqiclaw/venv/bin/python",
  QIQICLAW_REPO: "/tmp/qiqiclaw",
  buildQiqiclawEnv: (extra = {}) => ({
    QIQICLAW_HOME: "/tmp/qiqiclaw-home",
    ...extra,
  }),
  qiqiclawCliArgs: (args: string[] = []) => ["qiqiclaw", ...args],
}));

vi.mock("../src/main/process-options", () => ({
  HIDDEN_SUBPROCESS_OPTIONS: {},
}));

vi.mock("../src/main/utils", () => ({
  stripAnsi: (s: string) => s,
}));

import { getMemoryStatus, setMemoryProvider } from "../src/main/memory-setup";

describe("memory setup adapter", () => {
  beforeEach(() => {
    execFileSpy.mockReset();
  });

  it("loads memory status through the QiQiClaw CLI", async () => {
    execFileSpy.mockImplementation((_bin, _args, _opts, cb) => {
      cb(null, JSON.stringify({ version: 1, providers: [] }), "");
    });

    const status = await getMemoryStatus();

    expect(status.version).toBe(1);
    expect(execFileSpy.mock.calls[0][1]).toEqual([
      "qiqiclaw",
      "memory",
      "status",
      "--json",
    ]);
  });

  it("sets memory provider with profile selection", async () => {
    execFileSpy.mockImplementation((_bin, _args, _opts, cb) => {
      cb(null, JSON.stringify({ success: true, active_provider: "mem0" }), "");
    });

    const result = await setMemoryProvider("mem0", "work");

    expect(result.active_provider).toBe("mem0");
    expect(execFileSpy.mock.calls[0][1]).toEqual([
      "qiqiclaw",
      "-p",
      "work",
      "memory",
      "provider",
      "mem0",
      "--json",
    ]);
  });
});
