# ==============================================================================
# ECC + Subsystem Deployment (Windows PowerShell)
# 用法: powershell -ExecutionPolicy Bypass -File ecc/deploy.ps1 [-DryRun]
# ==============================================================================
param([switch]$DryRun)

$ErrorActionPreference = "Stop"
$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$projectRoot = Split-Path -Parent $scriptDir
$eccSrc = Join-Path $projectRoot "ecc\everything-claude-code"

if (-not (Test-Path $eccSrc)) {
    Write-Host "[ERR] ECC source not found: $eccSrc" -ForegroundColor Red
    exit 1
}

$homeDir = $env:USERPROFILE
$claudeHome = Join-Path $homeDir ".claude"
$codexHome = Join-Path $homeDir ".codex"
$qiqiclawSkills = Join-Path $homeDir ".qiqiclaw\skills"

Write-Host "ECC Deploy (Windows)" -ForegroundColor Cyan
Write-Host "  Source: $eccSrc" -ForegroundColor Gray
Write-Host "  Claude: $claudeHome" -ForegroundColor Gray
Write-Host "  Codex:  $codexHome" -ForegroundColor Gray

function Safe-CopyDir($src, $dst, $desc) {
    if ($DryRun) {
        $count = (Get-ChildItem -Path $src -Recurse -File).Count
        Write-Host "[DRY-RUN] $desc -> $dst ($count files)" -ForegroundColor Yellow
        return
    }
    New-Item -ItemType Directory -Force -Path $dst | Out-Null
    Copy-Item -Path "$src\*" -Destination $dst -Recurse -Force
    Write-Host "[OK] $desc" -ForegroundColor Green
}

function Safe-CopyFile($src, $dst, $desc) {
    if ($DryRun) {
        Write-Host "[DRY-RUN] $desc -> $dst" -ForegroundColor Yellow
        return
    }
    New-Item -ItemType Directory -Force -Path (Split-Path $dst -Parent) | Out-Null
    Copy-Item -Path $src -Destination $dst -Force
    Write-Host "[OK] $desc" -ForegroundColor Green
}

# ── Deploy to Claude Code ──
Write-Host "`n[1/3] Deploying to Claude Code..." -ForegroundColor Cyan
Safe-CopyDir (Join-Path $eccSrc "agents")   (Join-Path $claudeHome "agents")   "Agents"
Safe-CopyDir (Join-Path $eccSrc "commands") (Join-Path $claudeHome "commands") "Commands"
Safe-CopyDir (Join-Path $eccSrc "rules")    (Join-Path $claudeHome "rules\ecc") "Rules"
Safe-CopyDir (Join-Path $eccSrc "hooks")    (Join-Path $claudeHome "hooks")    "Hooks"
Safe-CopyFile (Join-Path $eccSrc "AGENTS.md") (Join-Path $claudeHome "AGENTS.md") "AGENTS.md"
Safe-CopyDir (Join-Path $eccSrc "skills")   (Join-Path $claudeHome "skills\ecc") "Skills"
Safe-CopyDir (Join-Path $eccSrc "scripts")  (Join-Path $claudeHome "scripts")  "Scripts"

if (Test-Path (Join-Path $eccSrc "mcp-configs\mcp-servers.json")) {
    Safe-CopyFile (Join-Path $eccSrc "mcp-configs\mcp-servers.json") (Join-Path $claudeHome "mcp-configs\mcp-servers.json") "MCP configs"
}

# ── Deploy to Codex ──
Write-Host "`n[2/3] Deploying to Codex..." -ForegroundColor Cyan
Safe-CopyDir (Join-Path $eccSrc "agents")   (Join-Path $codexHome "agents")    "Agents"
Safe-CopyFile (Join-Path $eccSrc "AGENTS.md") (Join-Path $codexHome "AGENTS.md") "AGENTS.md"
Safe-CopyDir (Join-Path $eccSrc "skills")   (Join-Path $codexHome "skills")    "Skills"

if (Test-Path (Join-Path $eccSrc ".codex\agents")) {
    Safe-CopyDir (Join-Path $eccSrc ".codex\agents") (Join-Path $codexHome "agents") "Codex agents (.toml)"
}

# Codex config.toml — preserve OneAPI if exists
$codexConfig = Join-Path $codexHome "config.toml"
$eccCodexConfig = Join-Path $eccSrc ".codex\config.toml"
if (Test-Path $eccCodexConfig) {
    if ($DryRun) {
        Write-Host "[DRY-RUN] Merge config.toml" -ForegroundColor Yellow
    } else {
        $hasOneApi = $false
        if (Test-Path $codexConfig) {
            $hasOneApi = (Select-String -Path $codexConfig -Pattern "oneapi" -Quiet)
            if ($hasOneApi) {
                Copy-Item $codexConfig "$codexConfig.bak.$(Get-Date -Format 'yyyyMMddHHmmss')"
            }
        }
        Copy-Item $eccCodexConfig $codexConfig -Force

        if ($hasOneApi) {
            # Replace the model selection comments with OneAPI config
            $content = Get-Content $codexConfig -Raw
            $old = '# Model selection.*?repo-local or global model overrides\.' -replace '\n',''
            $new = @"
# Model selection — using OneAPI proxy
model_provider = "oneapi"
model = "gpt-5.5"
model_reasoning_effort = "high"
disable_response_storage = true
preferred_auth_method = "apikey"

[model_providers.oneapi]
name = "oneapi"
base_url = "https://oneapi.hk/v1"
wire_api = "responses"
"@
            $content = $content -replace '(?s)# Model selection\n# Leave.*?overrides\.\n', $new
            Set-Content $codexConfig $content -NoNewline
        }
        Write-Host "[OK] Codex config.toml" -ForegroundColor Green
    }
}

# ── Deploy QiQi claw skills ──
Write-Host "`n[3/3] Deploying QiQi claw skills..." -ForegroundColor Cyan
$skillSrc = Join-Path $projectRoot "skills\autonomous-ai-agents\subsystem-orchestration"
$skillDst = Join-Path $qiqiclawSkills "autonomous-ai-agents\subsystem-orchestration"

if (Test-Path $skillSrc) {
    if ($DryRun) {
        Write-Host "[DRY-RUN] subsystem-orchestration -> $skillDst" -ForegroundColor Yellow
    } else {
        if (Test-Path $skillDst) { Remove-Item -Recurse -Force $skillDst }
        New-Item -ItemType Directory -Force -Path (Split-Path $skillDst -Parent) | Out-Null
        Copy-Item -Path $skillSrc -Destination $skillDst -Recurse
        Write-Host "[OK] Subsystem-orchestration skill" -ForegroundColor Green
    }
}

Write-Host "`n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Green
Write-Host "  Deployment complete!" -ForegroundColor Green
Write-Host "  Claude Code: 48 agents, 68 commands, 60+ skills" -ForegroundColor Gray
Write-Host "  Codex CLI:   51 agents, 21 skills, 6 MCP servers" -ForegroundColor Gray
Write-Host "  QiQi claw:   subsystem-orchestration skill" -ForegroundColor Gray
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Green
