# Source Deployment Fallback

When `docker pull` or `docker compose pull` fails (slow GHCR, network timeouts),
reverse-engineer the project's Dockerfile into manual source installation steps.
This reference captures the pattern from a concrete deployment (Foxel, a
Python+React private cloud storage app).

## General Pattern

1. Read `Dockerfile` to identify build stages and dependencies
2. Read `compose.yaml` for runtime config (ports, env vars, volumes)
3. Execute each Dockerfile stage manually:
   - Install language toolchains (uv/bun/npm/pip)
   - Build frontend assets
   - Install backend dependencies
   - Create data directories and startup scripts

## Pitfalls Encountered

### GHCR Pull Timeout (China Network)

Docker pull from `ghcr.io` can time out at 600s for large images. The project's
compose.yaml may list a Chinese mirror (e.g., `ghcr.nju.edu.cn`) — try it first,
but it may also be slow. Fall back to source deployment.

### PyPI Timeout (China Network)

`pip install` / `uv pip install` may time out connecting to `pypi.org`. Use a
Chinese mirror:

```bash
export UV_INDEX_URL=https://mirrors.aliyun.com/pypi/simple/
# or
uv pip install -i https://pypi.tuna.tsinghua.edu.cn/simple ...
```

Check which mirrors are reachable with `curl -sI --connect-timeout 5 <url>`.

### setuptools Flat-Layout Rejection

When a project uses a flat source layout (no `src/` directory) and newer
setuptools, `uv pip install .` may fail with:

```
error: Multiple top-level packages discovered in a flat-layout
```

**Workaround:** Don't install the project as a package. Install dependencies
directly from the dependency list:

```bash
# Instead of: uv pip install .
# Do:
uv pip install dep1 dep2 dep3 ... gunicorn
```

Extract the dependency list from `pyproject.toml` under `[project].dependencies`.

### Python 3.14+ PEP 668 (externally-managed-environment)

On modern Debian/Ubuntu with Python 3.14+, `pip install --system` is blocked.
Always use a virtual environment:

```bash
uv venv
source .venv/bin/activate
uv pip install ...
```

## Concrete Example: Foxel (Python FastAPI + React)

### Dockerfile Analysis

```dockerfile
# Stage 1: Frontend build
FROM oven/bun:1.2-slim AS frontend-builder
COPY web/package.json web/bun.lock ./
RUN bun install --frozen-lockfile
COPY web/ ./
RUN bun run build

# Stage 2: Backend
FROM python:3.14-slim
RUN pip install uv
COPY pyproject.toml uv.lock ./
RUN uv pip install --system . gunicorn
# ... migration setup, copy frontend dist, entrypoint
```

### Manual Steps

1. **Install toolchains**: `curl -LsSf https://astral.sh/uv/install.sh | sh`,
   `npm install -g bun` (bun via npm works; direct curl install also available)

2. **Build frontend**:
   ```bash
   cd repo/web && bun install && bun run build
   ```

3. **Python virtual env**:
   ```bash
   cd repo && uv venv && source .venv/bin/activate
   ```

4. **Install deps** (with mirror, avoiding `pip install .`):
   ```bash
   export UV_INDEX_URL=https://mirrors.aliyun.com/pypi/simple/
   uv pip install aioboto3 bcrypt croniter fastapi mcp paramiko \
     pillow 'pydantic[email]' pyjwt 'pymilvus[milvus-lite]' \
     pysocks python-dotenv python-multipart qdrant-client \
     telethon tortoise-orm uvicorn websockets gunicorn 'setuptools<82'
   ```

5. **Data directories**: `mkdir -p data/db data/plugins data/mount`

6. **Start**: `python -m uvicorn main:app --host 0.0.0.0 --port 8088`

### Startup Script Template

```bash
#!/bin/bash
set -e
export PATH="$HOME/.local/bin:$PATH"
FOXEL_HOME="/path/to/repo"
cd "$FOXEL_HOME"
export SECRET_KEY="..."
export TEMP_LINK_SECRET_KEY="..."
source .venv/bin/activate
exec python -m uvicorn main:app --host 0.0.0.0 --port 8088
```

## Verification Checklist

- [ ] `ss -tlnp | grep PORT` shows service listening
- [ ] `curl -sI http://localhost:PORT/` returns HTTP 200
- [ ] `/docs` endpoint accessible (FastAPI)
- [ ] Data directory has write permissions (777 for db dirs if needed)
- [ ] Startup script is executable and uses absolute paths
