# Trae Terminal Background Startup Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 让 `make start` 在当前 Trae 终端中后台启动前后端，避免创建独立 PowerShell 窗口，并记录服务日志。

**Architecture:** 保留 `scripts/dev.ps1` 的端口停止和依赖检查逻辑。启动时创建项目根目录 `logs`，清空本次日志后，使用 `Start-Process` 直接启动 Python 和 npm 可执行文件，将各自标准输出与标准错误重定向至独立日志文件。

**Tech Stack:** GNU Make、Windows PowerShell 5、Uvicorn、npm/Vite。

## Global Constraints

- 仅修改 `scripts/dev.ps1` 启动分支。
- 不修改 Makefile、前后端应用代码、端口、服务启动命令或停止逻辑。
- 后端继续监听 8000，前端继续监听 3000。
- 后端环境变量必须为 `PYTHONUTF8=1`、`PYTHONIOENCODING=utf-8`。
- 日志目标为 `logs\backend.log`、`logs\frontend.log`。

---

### Task 1: 在当前终端后台启动服务

**Files:**
- Modify: `scripts/dev.ps1:44-52`
- Test: PowerShell 手动命令

**Interfaces:**
- Consumes: `$python`、`$frontend`、`$root`、`Stop-DevServers`。
- Produces: 后台监听 8000 与 3000 的服务进程，以及项目根目录下的两个日志文件。

- [ ] **Step 1: 验证当前脚本会创建子 PowerShell**

运行：

```powershell
make start
```

预期：打开两个独立 PowerShell 窗口，因为脚本使用 `Start-Process powershell -NoExit`。

- [ ] **Step 2: 替换启动实现**

将 `scripts/dev.ps1` 的 `$backendCommand`、`$frontendCommand`、两个 `Start-Process powershell` 调用与启动提示替换为：

```powershell
$logs = Join-Path $root 'logs'
New-Item -ItemType Directory -Force -Path $logs | Out-Null

$backendLog = Join-Path $logs 'backend.log'
$frontendLog = Join-Path $logs 'frontend.log'
Clear-Content -Path $backendLog -ErrorAction SilentlyContinue
Clear-Content -Path $frontendLog -ErrorAction SilentlyContinue

$backendEnvironment = @{
    PYTHONUTF8 = '1'
    PYTHONIOENCODING = 'utf-8'
}
Start-Process -FilePath $python -ArgumentList '-m', 'uvicorn', 'app.main:app', '--host', '0.0.0.0', '--port', '8000' -WorkingDirectory $root -RedirectStandardOutput $backendLog -RedirectStandardError $backendLog -Environment $backendEnvironment
Start-Process -FilePath 'npm' -ArgumentList 'run', 'dev', '--', '--host', '0.0.0.0' -WorkingDirectory $frontend -RedirectStandardOutput $frontendLog -RedirectStandardError $frontendLog

Write-Host 'Starting frontend and backend in the background:'
Write-Host '  Frontend: http://localhost:3000'
Write-Host '  Backend:  http://localhost:8000'
Write-Host "  Backend log:  $backendLog"
Write-Host "  Frontend log: $frontendLog"
```

- [ ] **Step 3: 验证启动与日志**

运行：

```powershell
make start
Start-Sleep -Seconds 35
(Invoke-WebRequest -UseBasicParsing http://127.0.0.1:8000/api/health).StatusCode
Get-NetTCPConnection -LocalPort 3000 -State Listen
Test-Path .\logs\backend.log
Test-Path .\logs\frontend.log
```

预期：命令不打开独立 PowerShell 窗口；健康检查输出 `200`；3000 正在监听；两个 `Test-Path` 都输出 `True`。

- [ ] **Step 4: 验证停止行为不变**

运行：

```powershell
make stop
Get-NetTCPConnection -LocalPort 3000,8000 -State Listen -ErrorAction SilentlyContinue
```

预期：没有监听 3000 或 8000 的连接。

- [ ] **Step 5: 提交**

```powershell
git add scripts/dev.ps1
git commit -m "feat: run local services in background"
```
