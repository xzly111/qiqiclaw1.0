# Langfuse Observability Plugin

This plugin ships bundled with QiQi claw but is **opt-in** — it only loads when
you explicitly enable it.

## Enable

Pick one:

```bash
# Interactive: walks you through credentials + SDK install + enable
qiqiclaw tools  # → Langfuse Observability

# Manual
pip install langfuse
qiqiclaw plugins enable observability/langfuse
```

## Required credentials

Set these in `~/.qiqiclaw/.env` (or via `qiqiclaw tools`):

```bash
QIQICLAW_LANGFUSE_PUBLIC_KEY=pk-lf-...
QIQICLAW_LANGFUSE_SECRET_KEY=sk-lf-...
QIQICLAW_LANGFUSE_BASE_URL=https://cloud.langfuse.com   # or your self-hosted URL
```

Without the SDK or credentials the hooks no-op silently — the plugin fails
open.

## Verify

```bash
qiqiclaw plugins list                 # observability/langfuse should show "enabled"
qiqiclaw chat -q "hello"              # then check Langfuse for a "QiQi claw turn" trace
```

## Optional tuning

```bash
QIQICLAW_LANGFUSE_ENV=production       # environment tag
QIQICLAW_LANGFUSE_RELEASE=v1.0.0       # release tag
QIQICLAW_LANGFUSE_SAMPLE_RATE=0.5      # sample 50% of traces
QIQICLAW_LANGFUSE_MAX_CHARS=12000      # max chars per field (default: 12000)
QIQICLAW_LANGFUSE_DEBUG=true           # verbose plugin logging
```

## Disable

```bash
qiqiclaw plugins disable observability/langfuse
```
