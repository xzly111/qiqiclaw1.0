import { describe, expect, it, vi, beforeEach } from "vitest";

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
  buildQiqiclawEnv: () => ({ QIQICLAW_HOME: "/tmp/qiqiclaw-home" }),
  qiqiclawCliArgs: (args: string[] = []) => ["qiqiclaw", ...args],
}));

vi.mock("../src/main/qiqiclaw", () => ({
  isRemoteOnlyMode: () => false,
}));

vi.mock("../src/main/config", () => ({
  getConnectionConfig: () => ({ mode: "local" }),
}));

vi.mock("../src/main/ssh-remote", () => ({
  sshRunKanban: vi.fn(),
  sshListClaw3dHqTasks: vi.fn(),
}));

import {
  createBoard,
  currentBoard,
  listBoards,
  removeBoard,
  switchBoard,
} from "../src/main/kanban";

describe("QiQiClaw multi-board kanban adapter", () => {
  beforeEach(() => {
    execFileSpy.mockReset();
  });

  it("lists real boards through `kanban boards list --json`", async () => {
    execFileSpy.mockImplementation((_bin, _args, _opts, cb) => {
      cb(
        null,
        JSON.stringify([
          {
            slug: "default",
            name: "QiQiClaw",
            is_current: true,
            total: 2,
            counts: { todo: 1, done: 1 },
          },
        ]),
        "",
      );
    });

    const res = await listBoards();

    expect(res.success).toBe(true);
    expect(res.data?.[0]).toMatchObject({
      slug: "default",
      name: "QiQiClaw",
      is_current: true,
      total: 2,
      counts: { todo: 1, done: 1 },
    });
    expect(execFileSpy.mock.calls[0][1]).toEqual([
      "qiqiclaw",
      "kanban",
      "boards",
      "list",
      "--json",
    ]);
  });

  it("uses real board management commands", async () => {
    execFileSpy.mockImplementation((_bin, args, _opts, cb) => {
      if (args.includes("show")) cb(null, JSON.stringify({ slug: "proj-a" }), "");
      else cb(null, "", "");
    });

    await expect(currentBoard()).resolves.toEqual({ success: true, data: "proj-a" });
    await expect(switchBoard("proj-b")).resolves.toEqual({ success: true, error: undefined });
    await expect(createBoard("proj-c", "Project C", true)).resolves.toEqual({
      success: true,
      error: undefined,
    });
    await expect(removeBoard("proj-d", true)).resolves.toEqual({
      success: true,
      error: undefined,
    });

    expect(execFileSpy.mock.calls.map((call) => call[1])).toEqual([
      ["qiqiclaw", "kanban", "boards", "show", "--json"],
      ["qiqiclaw", "kanban", "boards", "switch", "proj-b"],
      ["qiqiclaw", "kanban", "boards", "create", "proj-c", "--name", "Project C", "--switch"],
      ["qiqiclaw", "kanban", "boards", "rm", "proj-d", "--delete"],
    ]);
  });
});
