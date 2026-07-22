# Trae Terminal Background Startup Design

## Goal

让 `make start` 在当前 Trae 终端中以后台进程启动前端和后端，不再弹出独立 PowerShell 窗口，并将日志写入项目根目录的 `logs` 文件夹。

## Scope

只修改 `scripts/dev.ps1` 的启动行为：

- 保留 `make start`、`make stop` 和按 3000/8000 端口停止旧进程的行为。
- 创建 `logs` 目录（如不存在）。
- 后端进程直接运行 `.venv\Scripts\python.exe -m uvicorn ...`，标准输出和错误输出写入 `logs\backend.log`。
- 前端进程直接运行 `npm run dev -- --host 0.0.0.0`，工作目录为 `frontend`，标准输出和错误输出写入 `logs\frontend.log`。
- 启动时清空本次服务的旧日志，并在当前 Trae 终端打印访问地址和日志路径。

## Out of Scope

- 不更改 Makefile、前后端应用代码、端口、服务启动命令或停止逻辑。
- 不引入并发启动依赖。
- 不自动实时显示日志；用户可在 Trae 终端中执行 `Get-Content .\logs\backend.log -Wait` 或 `Get-Content .\logs\frontend.log -Wait` 查看。

## Verification

1. 执行 `make start` 后不出现外部 PowerShell 窗口。
2. 前端监听 3000，后端健康检查返回 200。
3. `logs\backend.log` 与 `logs\frontend.log` 已生成且包含服务输出。
4. 执行 `make stop` 后 3000、8000 均不再监听。
