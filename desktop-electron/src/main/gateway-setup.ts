import { execFile } from "child_process";
import {
  QIQICLAW_PYTHON,
  QIQICLAW_REPO,
  buildQiqiclawEnv,
  qiqiclawCliArgs,
} from "./installer";
import { HIDDEN_SUBPROCESS_OPTIONS } from "./process-options";
import { stripAnsi } from "./utils";

export interface GatewaySetupField {
  name: string;
  prompt: string;
  password: boolean;
  help: string;
  is_allowlist: boolean;
}

export interface GatewaySetupPlatform {
  key: string;
  label: string;
  emoji: string;
  token_var: string;
  status: string;
  setup_instructions: string[];
  vars: GatewaySetupField[];
  has_interactive_setup: boolean;
  install_hint: string;
  source: string;
}

export interface GatewaySetupSchema {
  version: number;
  home: string;
  platforms: GatewaySetupPlatform[];
}

export interface GatewaySetupStatus extends GatewaySetupSchema {
  service_installed: boolean;
  service_running: boolean;
  gateway_pids: number[];
  running: boolean;
  supports_systemd: boolean;
  supports_launchd: boolean;
  runtime_health: string[];
  api_server: {
    enabled: boolean;
    has_key: boolean;
    host: string;
    port: number;
  };
}

function runGatewayJson<T>(args: string[], profile?: string): Promise<T> {
  const cliArgs = qiqiclawCliArgs();
  if (profile && profile !== "default") {
    cliArgs.push("-p", profile);
  }
  cliArgs.push("gateway", ...args);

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
              `Failed to parse gateway JSON: ${(parseErr as Error).message}`,
            ),
          );
        }
      },
    );
  });
}

export function getGatewaySetupSchema(
  profile?: string,
): Promise<GatewaySetupSchema> {
  return runGatewayJson<GatewaySetupSchema>(["setup-schema", "--json"], profile);
}

export function getGatewaySetupStatus(
  profile?: string,
): Promise<GatewaySetupStatus> {
  return runGatewayJson<GatewaySetupStatus>(["setup-status", "--json"], profile);
}
