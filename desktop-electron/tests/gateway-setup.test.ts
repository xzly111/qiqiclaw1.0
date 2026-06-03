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

import {
  getGatewaySetupSchema,
  getGatewaySetupStatus,
} from "../src/main/gateway-setup";

describe("gateway setup adapter", () => {
  beforeEach(() => {
    execFileSpy.mockReset();
  });

  it("loads setup schema through the QiQiClaw CLI", async () => {
    execFileSpy.mockImplementation((_bin, _args, _opts, cb) => {
      cb(
        null,
        JSON.stringify({
          version: 1,
          home: "/tmp/qiqiclaw-home",
          platforms: [{ key: "telegram", vars: [] }],
        }),
        "",
      );
    });

    const schema = await getGatewaySetupSchema();

    expect(schema.platforms[0].key).toBe("telegram");
    expect(execFileSpy.mock.calls[0][0]).toBe("/tmp/qiqiclaw/venv/bin/python");
    expect(execFileSpy.mock.calls[0][1]).toEqual([
      "qiqiclaw",
      "gateway",
      "setup-schema",
      "--json",
    ]);
  });

  it("loads setup status with profile selection", async () => {
    execFileSpy.mockImplementation((_bin, _args, _opts, cb) => {
      cb(
        null,
        JSON.stringify({
          version: 1,
          home: "/tmp/qiqiclaw-home",
          running: true,
          platforms: [],
        }),
        "",
      );
    });

    const status = await getGatewaySetupStatus("work");

    expect(status.running).toBe(true);
    expect(execFileSpy.mock.calls[0][1]).toEqual([
      "qiqiclaw",
      "-p",
      "work",
      "gateway",
      "setup-status",
      "--json",
    ]);
  });
});
