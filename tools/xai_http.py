"""Shared helpers for direct xAI HTTP integrations."""

from __future__ import annotations


def qiqiclaw_xai_user_agent() -> str:
    """Return a stable QiQi claw-specific User-Agent for xAI HTTP calls."""
    try:
        from qiqiclaw_cli import __version__
    except Exception:
        __version__ = "unknown"
    return f"QiQi claw-Agent/{__version__}"



def resolve_xai_http_credentials() -> dict:
    """Resolve credentials for direct xAI HTTP integrations.

    Preference order is intentionally conservative:
    1. SuperGrok / xAI OAuth runtime credentials when the auth helper exists.
    2. XAI_API_KEY from the environment or ~/.qiqiclaw/.env.

    Returns a small dict with api_key, base_url, and provider. It never raises
    for missing optional auth modules; callers can decide whether an empty
    api_key means the toolset should be unavailable.
    """
    try:
        from qiqiclaw_cli.auth import resolve_xai_oauth_runtime_credentials
        creds = resolve_xai_oauth_runtime_credentials()
        if creds and str(creds.get("api_key") or "").strip():
            return {
                "api_key": str(creds.get("api_key") or "").strip(),
                "base_url": str(creds.get("base_url") or "https://api.x.ai/v1").strip(),
                "provider": str(creds.get("provider") or "xai-oauth"),
            }
    except Exception:
        pass

    import os
    api_key = os.environ.get("XAI_API_KEY", "")
    base_url = os.environ.get("XAI_BASE_URL", "https://api.x.ai/v1")
    if not api_key:
        try:
            from hermes_constants import get_qiqiclaw_home
            env_path = get_qiqiclaw_home() / ".env"
            if env_path.exists():
                for line in env_path.read_text(errors="replace").splitlines():
                    line = line.strip()
                    if not line or line.startswith("#") or "=" not in line:
                        continue
                    key, value = line.split("=", 1)
                    value = value.strip().strip('"').strip("'")
                    if key == "XAI_API_KEY":
                        api_key = value
                    elif key == "XAI_BASE_URL":
                        base_url = value or base_url
        except Exception:
            pass
    return {
        "api_key": str(api_key or "").strip(),
        "base_url": str(base_url or "https://api.x.ai/v1").strip(),
        "provider": "xai",
    }
