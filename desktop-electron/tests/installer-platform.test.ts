import { describe, expect, it } from "vitest";
import { delimiter } from "path";
import {
  buildQiqiclawEnv,
  getEnhancedPath,
  hermesCliArgs,
  HERMES_HOME,
  HERMES_PYTHON,
  HERMES_SCRIPT,
  hasHermesCli,
} from "../src/main/installer";

describe("installer platform wiring", () => {
  it("uses the platform path delimiter in the enhanced PATH", () => {
    const enhancedPath = getEnhancedPath();

    expect(enhancedPath).toContain(process.env.PATH || "");
    expect(enhancedPath.split(delimiter).length).toBeGreaterThan(1);
  });

  it("builds platform-specific Hermes CLI invocation args", () => {
    const args = hermesCliArgs(["--version"]);

    if (process.platform === "win32") {
      expect(args).toEqual(["-m", "qiqiclaw_cli.main", "--version"]);
      // Use `pythonw.exe` (Windows-subsystem) instead of `python.exe` so
      // child spawns don't flash a blank console window before
      // `windowsHide`/CREATE_NO_WINDOW takes effect — see issue #342.
      expect(HERMES_PYTHON).toMatch(/venv[\\/]Scripts[\\/]pythonw\.exe$/);
      expect(HERMES_SCRIPT).toMatch(/venv[\\/]Scripts[\\/]hermes\.exe$/);
      return;
    }

    expect(args[1]).toBe("--version");
    if (hasHermesCli()) {
      expect(args[0]).not.toBe("");
    } else {
      expect(args[0]).toBe(HERMES_SCRIPT);
    }
    expect(HERMES_PYTHON).toMatch(/venv[\\/]bin[\\/]python$/);
  });

  it("exports both legacy and QiQiClaw home env vars for CLI subprocesses", () => {
    const env = buildQiqiclawEnv({ TERM: "dumb" });

    expect(env.HERMES_HOME).toBe(HERMES_HOME);
    expect(env.QIQICLAW_HOME).toBe(HERMES_HOME);
    expect(env.TERM).toBe("dumb");
    expect(env.PATH).toBe(getEnhancedPath());
  });
});
