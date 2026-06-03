import { useState, useEffect, useCallback, useRef } from "react";
import { GATEWAY_SECTIONS } from "../../constants";
import { useI18n } from "../../components/useI18n";
import BrandLogo from "../../components/common/BrandLogo";

interface GatewaySetupStatus {
  home: string;
  service_installed: boolean;
  service_running: boolean;
  gateway_pids: number[];
  running: boolean;
  runtime_health: string[];
  api_server: {
    enabled: boolean;
    has_key: boolean;
    host: string;
    port: number;
  };
  platforms: Array<{
    key: string;
    label: string;
    emoji: string;
    token_var: string;
    status: string;
    setup_instructions: string[];
    vars: Array<{
      name: string;
      prompt: string;
      password: boolean;
      help: string;
      is_allowlist: boolean;
    }>;
    has_interactive_setup: boolean;
    install_hint: string;
    source: string;
  }>;
}

function statusClass(status: string): string {
  const s = status.toLowerCase();
  if (s.includes("configured") && !s.includes("not")) return "running";
  if (s.includes("partial") || s.includes("enabled")) return "warning";
  return "stopped";
}

function Gateway({ profile }: { profile?: string }): React.JSX.Element {
  const { t } = useI18n();
  const [gatewayRunning, setGatewayRunning] = useState(false);
  const [env, setEnv] = useState<Record<string, string>>({});
  const [setupStatus, setSetupStatus] = useState<GatewaySetupStatus | null>(
    null,
  );
  const [expanded, setExpanded] = useState<Record<string, boolean>>({});
  const [savedKey, setSavedKey] = useState<string | null>(null);
  const [visibleKeys, setVisibleKeys] = useState<Set<string>>(new Set());
  const gatewayStatusTimeoutRef = useRef<ReturnType<typeof setTimeout> | null>(
    null,
  );

  const loadConfig = useCallback(async (): Promise<void> => {
    const [envData, status] = await Promise.all([
      window.qiqiclawAPI.getEnv(profile),
      window.qiqiclawAPI.gatewaySetupStatus(profile),
    ]);
    setEnv(envData);
    setSetupStatus(status);
    setGatewayRunning(status.running);
  }, [profile]);

  useEffect(() => {
    loadConfig();
  }, [loadConfig]);

  useEffect(() => {
    const interval = setInterval(loadConfig, 10000);
    return () => clearInterval(interval);
  }, [loadConfig]);

  async function toggleGateway(): Promise<void> {
    if (gatewayStatusTimeoutRef.current) {
      clearTimeout(gatewayStatusTimeoutRef.current);
      gatewayStatusTimeoutRef.current = null;
    }
    if (gatewayRunning) {
      await window.qiqiclawAPI.stopGateway();
      setGatewayRunning(false);
    } else {
      const started = await window.qiqiclawAPI.startGateway();
      setGatewayRunning(started);
    }
    gatewayStatusTimeoutRef.current = setTimeout(() => {
      loadConfig();
      gatewayStatusTimeoutRef.current = null;
    }, 4000);
  }

  async function handleBlur(key: string): Promise<void> {
    const value = env[key] || "";
    await window.qiqiclawAPI.setEnv(key, value, profile);
    setSavedKey(key);
    setTimeout(() => setSavedKey(null), 2000);
    setTimeout(loadConfig, 500);
  }

  function handleChange(key: string, value: string): void {
    setEnv((prev) => ({ ...prev, [key]: value }));
  }

  function toggleVisibility(key: string): void {
    setVisibleKeys((prev) => {
      const next = new Set(prev);
      if (next.has(key)) next.delete(key);
      else next.add(key);
      return next;
    });
  }

  function toggleExpanded(key: string): void {
    setExpanded((prev) => ({ ...prev, [key]: !prev[key] }));
  }

  const platforms = setupStatus?.platforms || [];
  const setupFieldKeys = new Set(
    platforms.flatMap((platform) => platform.vars.map((field) => field.name)),
  );
  const additionalSections = GATEWAY_SECTIONS.map((section) => ({
    ...section,
    items: section.items.filter((item) => !setupFieldKeys.has(item.key)),
  })).filter((section) => section.items.length > 0);

  return (
    <div className="settings-container">
      <h1 className="settings-header">{t("gateway.title")}</h1>

      <div className="settings-section">
        <div className="settings-section-title">
          {t("gateway.messagingGateway")}
        </div>
        <div className="settings-field">
          <label className="settings-field-label">{t("gateway.status")}</label>
          <div className="settings-gateway-row">
            <span
              className={`settings-gateway-status ${gatewayRunning ? "running" : "stopped"}`}
            >
              {gatewayRunning ? t("gateway.running") : t("gateway.stopped")}
            </span>
            <button
              className="btn btn-secondary btn-sm"
              onClick={toggleGateway}
            >
              {gatewayRunning ? t("common.stop") : t("common.start")}
            </button>
          </div>
          <div className="settings-gateway-meta">
            <span>Home: {setupStatus?.home || "-"}</span>
            <span>
              Service:{" "}
              {setupStatus?.service_installed
                ? setupStatus.service_running
                  ? "installed, running"
                  : "installed"
                : "not installed"}
            </span>
            <span>
              API: {setupStatus?.api_server.host || "127.0.0.1"}:
              {setupStatus?.api_server.port || 8642}
              {setupStatus?.api_server.has_key ? " · key set" : " · no key"}
            </span>
          </div>
          {setupStatus?.runtime_health?.map((line) => (
            <div key={line} className="settings-field-hint">
              {line}
            </div>
          ))}
        </div>
      </div>

      <div className="settings-section">
        <div className="settings-section-title">{t("gateway.platforms")}</div>
        {platforms.map((platform) => {
          const isOpen = expanded[platform.key] || platform.status !== "not configured";
          return (
            <div key={platform.key} className="settings-platform-card">
              <div className="settings-platform-header">
                <div className="settings-platform-left">
                  <BrandLogo provider={platform.key} size={28} />
                  <div className="settings-platform-info">
                    <span className="settings-platform-label">
                      {platform.label}
                    </span>
                    <span className="settings-platform-desc">
                      {platform.setup_instructions[0] ||
                        platform.install_hint ||
                        "Configure this gateway platform."}
                    </span>
                  </div>
                </div>
                <div className="settings-platform-actions">
                  <span
                    className={`settings-gateway-status ${statusClass(platform.status)}`}
                  >
                    {platform.status}
                  </span>
                  <button
                    className="btn btn-secondary btn-sm"
                    onClick={() => toggleExpanded(platform.key)}
                  >
                    {isOpen ? "Collapse" : "Configure"}
                  </button>
                </div>
              </div>

              {isOpen && (
                <div className="settings-platform-fields">
                  {platform.setup_instructions.length > 0 && (
                    <div className="settings-gateway-instructions">
                      {platform.setup_instructions.map((line) => (
                        <div key={line}>{line}</div>
                      ))}
                    </div>
                  )}

                  {platform.vars.length === 0 && (
                    <div className="settings-field-hint">
                      This platform uses an interactive setup flow. Run{" "}
                      <code>qiqiclaw gateway setup</code> for QR or device
                      authorization steps.
                    </div>
                  )}

                  {platform.vars.map((field) => (
                    <div key={field.name} className="settings-field">
                      <label className="settings-field-label">
                        {field.prompt}
                        {savedKey === field.name && (
                          <span className="settings-saved">
                            {t("common.saved")}
                          </span>
                        )}
                      </label>
                      <div className="settings-input-row">
                        <input
                          className="input"
                          type={
                            field.password && !visibleKeys.has(field.name)
                              ? "password"
                              : "text"
                          }
                          value={env[field.name] || ""}
                          onChange={(e) =>
                            handleChange(field.name, e.target.value)
                          }
                          onBlur={() => handleBlur(field.name)}
                          placeholder={field.name}
                        />
                        {field.password && (
                          <button
                            className="btn-ghost settings-toggle-btn"
                            onClick={() => toggleVisibility(field.name)}
                          >
                            {visibleKeys.has(field.name)
                              ? t("common.hide")
                              : t("common.show")}
                          </button>
                        )}
                      </div>
                      <div className="settings-field-hint">{field.help}</div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          );
        })}
      </div>

      {additionalSections.map((section) => (
        <div key={section.title} className="settings-section">
          <div className="settings-section-title">{t(section.title)}</div>
          {section.items.map((field) => (
            <div key={field.key} className="settings-field">
              <label className="settings-field-label">
                {t(field.label)}
                {savedKey === field.key && (
                  <span className="settings-saved">{t("common.saved")}</span>
                )}
              </label>
              <div className="settings-input-row">
                <input
                  className="input"
                  type={
                    field.type === "password" && !visibleKeys.has(field.key)
                      ? "password"
                      : "text"
                  }
                  value={env[field.key] || ""}
                  onChange={(e) => handleChange(field.key, e.target.value)}
                  onBlur={() => handleBlur(field.key)}
                  placeholder={t(field.label)}
                />
                {field.type === "password" && (
                  <button
                    className="btn-ghost settings-toggle-btn"
                    onClick={() => toggleVisibility(field.key)}
                  >
                    {visibleKeys.has(field.key)
                      ? t("common.hide")
                      : t("common.show")}
                  </button>
                )}
              </div>
              <div className="settings-field-hint">{t(field.hint)}</div>
            </div>
          ))}
        </div>
      ))}
    </div>
  );
}

export default Gateway;
