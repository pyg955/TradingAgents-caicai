# Windows Make Start Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 让 Windows PowerShell 用户在项目根目录执行 `make start` 一键重启并启动前后端，执行 `make stop` 停止两项服务。

**Architecture:** 在根目录新增 Makefile，将 `start` 和 `stop` 目标委托给一个专职 PowerShell 脚本。该脚本仅管理 3000（Vite）和 8000（Uvicorn）端口：停止旧进程、验证 Python/Node 依赖、在独立 PowerShell 进程启动后端与前端，并显示访问地址。

**Tech Stack:** GNU Make、PowerShell 5、Python 虚拟环境、Uvicorn、npm/Vite。

## Global Constraints

- Windows PowerShell 是唯一支持目标。
- `make start` 必须从项目根目录执行。
- 后端使用 `.venv\Scripts\python.exe -m uvicorn app.main:app --host 0.0.0.0 --port 8000`。
- 前端使用 `npm run dev -- --host 0.0.0.0`，工作目录为 `frontend`。
- 后端子进程必须设置 `PYTHONUTF8=1` 和 `PYTHONIOENCODING=utf-8`。
- 仅停止监听 3000 与 8000 端口的进程，不操作数据库、Redis 或其他端口。

---

### Task 1: PowerShell 服务编排脚本

**Files:**
- Create: `scripts/dev.ps1`
- Test: 手动 PowerShell 命令

**Interfaces:**
- Consumes: 项目根目录、`.venv\Scripts\python.exe`、`frontend\package.json`、`npm`。
- Produces: `scripts/dev.ps1 -Action start` 和 `scripts/dev.ps1 -Action stop`。

- [ ] **Step 1: 写入失败验证命令**

在根目录执行：

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\dev.ps1 -Action start
```

预期：失败，因为 `scripts/dev.ps1` 尚不存在。

- [ ] **Step 2: 确认失败原因**

预期输出包含：

```text
The argument '.\scripts\dev.ps1' is not recognized
```

- [ ] **Step 3: 创建最小实现**

创建 `scripts/dev.ps1`：

```powershell
param(
    [ValidateSet('start', 'stop')]
    [string]$Action = 'start'
)

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$ports = @(8000, 3000)

function Stop-DevServers {
    foreach ($port in $ports) {
        $connections = Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue
        $pids = $connections | Select-Object -ExpandProperty OwningProcess -Unique
        foreach ($pid in $pids) {
            Stop-Process -Id $pid -Force
            Write-Host "已停止端口 $port 的进程 ($pid)"
        }
    }
}

if ($Action -eq 'stop') {
    Stop-DevServers
    exit 0
}

Stop-DevServers

$python = Join-Path $root '.venv\Scripts\python.exe'
$frontend = Join-Path $root 'frontend'
if (-not (Test-Path $python)) {
    throw "未找到 Python 虚拟环境: $python"
}
if (-not (Test-Path (Join-Path $frontend 'package.json'))) {
    throw "未找到前端目录: $frontend"
}
if (-not (Get-Command npm -ErrorAction SilentlyContinue)) {
    throw '未找到 npm，请安装 Node.js 后重试'
}

$backendCommand = "`$env:PYTHONUTF8='1'; `$env:PYTHONIOENCODING='utf-8'; & '$python' -m uvicorn app.main:app --host 0.0.0.0 --port 8000"
$frontendCommand = "Set-Location '$frontend'; npm run dev -- --host 0.0.0.0"

Start-Process powershell -ArgumentList '-NoExit', '-Command', $backendCommand -WorkingDirectory $root
Start-Process powershell -ArgumentList '-NoExit', '-Command', $frontendCommand -WorkingDirectory $frontend

Write-Host '前后端正在启动：'
Write-Host '  前端: http://localhost:3000'
Write-Host '  后端: http://localhost:8000'
```

- [ ] **Step 4: 验证服务启动**

运行：

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\dev.ps1 -Action start
Start-Sleep -Seconds 8
(Invoke-WebRequest -UseBasicParsing http://127.0.0.1:8000/api/health).StatusCode
```

预期：脚本显示两个访问地址，健康检查输出 `200`，浏览器可打开 `http://localhost:3000`。

- [ ] **Step 5: 验证停止行为**

运行：

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\dev.ps1 -Action stop
Get-NetTCPConnection -LocalPort 3000,8000 -State Listen -ErrorAction SilentlyContinue
```

预期：没有监听 3000 或 8000 的连接。

- [ ] **Step 6: 提交**

```powershell
git add scripts/dev.ps1
git commit -m "feat: add Windows dev service script"
```

### Task 2: Make 命令入口

**Files:**
- Create: `Makefile`
- Test: PowerShell `make` 命令

**Interfaces:**
- Consumes: `scripts/dev.ps1 -Action start` 与 `scripts/dev.ps1 -Action stop`。
- Produces: `make start` 与 `make stop`。

- [ ] **Step 1: 写入失败验证命令**

在根目录执行：

```powershell
make start
```

预期：失败，因为根目录没有 Makefile。

- [ ] **Step 2: 确认失败原因**

预期输出包含：

```text
No targets specified and no makefile found
```

- [ ] **Step 3: 创建最小 Makefile**

创建根目录 `Makefile`：

```make
.PHONY: start stop

start:
	powershell -ExecutionPolicy Bypass -File .\scripts\dev.ps1 -Action start

stop:
	powershell -ExecutionPolicy Bypass -File .\scripts\dev.ps1 -Action stop
```

其中命令行首字符必须是 Tab。

- [ ] **Step 4: 验证 Make 入口**

运行：

```powershell
make start
Start-Sleep -Seconds 8
(Invoke-WebRequest -UseBasicParsing http://127.0.0.1:8000/api/health).StatusCode
make stop
```

预期：`make start` 启动两个服务，健康检查输出 `200`；`make stop` 停止二者。

- [ ] **Step 5: 提交**

```powershell
git add Makefile scripts/dev.ps1
git commit -m "feat: add make targets for local development"
```
