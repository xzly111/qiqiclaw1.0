# Decepticon LiteLLM credential wiring notes

Session-derived notes for local Docker Compose deployments of PurpleAILAB/Decepticon.

## Credential modes

Decepticon's LiteLLM config supports both API-key providers and subscription/OAuth-style routes.

- OpenAI API-key route:
  - `.env`: `OPENAI_API_KEY=<key>`
  - `.env`: `DECEPTICON_AUTH_PRIORITY=openai_api,...`
  - LiteLLM models include `openai/gpt-5.5`, `openai/gpt-5.4`, `openai/gpt-5-nano`, `openai/gpt-5.3-codex`.
- Codex/ChatGPT OAuth route:
  - `.env`: `DECEPTICON_AUTH_CHATGPT=true`
  - `.env`: `DECEPTICON_AUTH_PRIORITY=openai_oauth,...`
  - `.env`: `CODEX_AUTH_VOLUME=/host/path/auth.json`
  - `.env`: `CODEX_AUTH_PATH=/root/.codex/auth.json`
  - Requires Codex auth JSON shape with `tokens.access_token`, `tokens.refresh_token`, and `tokens.id_token`.
  - If the file only contains `OPENAI_API_KEY`, it is not OAuth and `auth/gpt-*` routes will fail with missing-token auth errors.

## Safe inspection rules

Do not print API keys, tokens, secrets, or entire auth JSON files. It is safe to inspect only:

- file existence/permissions/size
- JSON top-level key names/types, not values
- sanitized `.env` keys and booleans/paths
- LiteLLM model IDs returned by `/v1/models` using the internal master key

## Verification sequence

1. Confirm auth file presence without contents:
   `test -f /home/szd/.codex/auth.json && ls -l /home/szd/.codex/auth.json`
2. Inspect JSON shape only with Python, replacing values by type names.
3. Patch `.env` according to API-key vs OAuth mode.
4. Recreate only affected services:
   `docker compose up -d --no-deps --force-recreate litellm langgraph`
5. Wait for health:
   `docker inspect -f '{{.State.Health.Status}}' decepticon-litellm decepticon-langgraph`
6. Query model list using `LITELLM_MASTER_KEY` from `.env` but never print the key:
   `curl -H "Authorization: Bearer $KEY" http://127.0.0.1:4000/v1/models`
7. Optionally run a tiny completion probe, but treat timeouts as provider/network/model-availability issues if containers remain healthy and model list is correct.

## Pitfall observed

A `~/.codex/auth.json` can be a small JSON containing only `OPENAI_API_KEY`. In that case, configure Decepticon as OpenAI API-key mode, not ChatGPT OAuth mode. Trying OAuth first produces a 401 like: credentials missing `tokens.access_token`, `tokens.refresh_token`, or `tokens.id_token`.
