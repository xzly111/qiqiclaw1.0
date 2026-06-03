import { execFile } from "child_process";
import {
  QIQICLAW_PYTHON,
  QIQICLAW_REPO,
  buildQiqiclawEnv,
  qiqiclawCliArgs,
} from "./installer";
import { HIDDEN_SUBPROCESS_OPTIONS } from "./process-options";
import { stripAnsi } from "./utils";

export interface MemoryProviderField {
  key: string;
  description: string;
  secret: boolean;
  env_var: string;
  url: string;
  choices: string[];
  default: unknown;
  when: Record<string, unknown> | null;
}

export interface MemoryProviderStatus {
  name: string;
  setup_hint: string;
  available: boolean;
  fields: MemoryProviderField[];
  has_post_setup: boolean;
}

export interface MemoryStatus {
  version: number;
  home: string;
  memory: {
    memory_enabled: boolean;
    user_profile_enabled: boolean;
    memory_char_limit: number;
    user_char_limit: number;
  };
  active_provider: string;
  active_provider_known: boolean;
  providers: MemoryProviderStatus[];
  builtin_files: {
    memory: number;
    user: number;
  };
}

function runMemoryJson<T>(args: string[], profile?: string): Promise<T> {
  const cliArgs = qiqiclawCliArgs();
  if (profile && profile !== "default") {
    cliArgs.push("-p", profile);
  }
  cliArgs.push("memory", ...args);

  return new Promise((resolve, reject) => {
    execFile(
      QIQICLAW_PYTHON,
      cliArgs,
      {
        cwd: QIQICLAW_REPO,
        env: buildQiqiclawEnv({ TERM: "dumb" }),
        timeout: 20000,
        ...HIDDEN_SUBPROCESS_OPTIONS,
      },
      (error, stdout, stderr) => {
        if (error) {
          reject(
            new Error(stripAnsi(stderr || stdout || error.message).slice(0, 1000)),
          );
          return;
        }
        try {
          resolve(JSON.parse(stdout) as T);
        } catch (parseErr) {
          reject(
            new Error(
              `Failed to parse memory JSON: ${(parseErr as Error).message}`,
            ),
          );
        }
      },
    );
  });
}

export function getMemoryStatus(profile?: string): Promise<MemoryStatus> {
  return runMemoryJson<MemoryStatus>(["status", "--json"], profile);
}

export function setMemoryProvider(
  provider: string,
  profile?: string,
): Promise<{ success: boolean; active_provider: string }> {
  return runMemoryJson<{ success: boolean; active_provider: string }>(
    ["provider", provider || "builtin", "--json"],
    profile,
  );
}
