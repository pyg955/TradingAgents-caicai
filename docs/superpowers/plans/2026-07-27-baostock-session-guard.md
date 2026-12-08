# BaoStock 会话复用与限流保护 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 在保持现有 BaoStockProvider 异步 API 不变的前提下，复用进程内 BaoStock 会话、串行化访问，并在黑名单/限流后启动冷却，避免重复登录加剧服务端拒绝。

**Architecture:** 在 `BaoStockProvider` 内集中维护线程锁、会话状态和冷却截止时间。所有现有登录—查询—登出流程改为通过单一同步执行器完成，首次调用登录并复用会话，所有请求在锁内串行执行；黑名单或限流登录失败进入 30 分钟冷却。财务数据在同一守卫会话内完成五类指标查询。

**Tech Stack:** Python 3.10+、asyncio、threading、unittest.mock、pytest、baostock、pandas。

## Global Constraints

- 仅修改 `tradingagents/dataflows/providers/china/baostock.py` 与新增的专用单元测试。
- 不修改 `agent_utils.py`、缠论分析、`data_source_manager.py` 或数据源优先级。
- 保持 `BaoStockProvider` 现有公开异步方法的参数与返回值不变。
- 黑名单或限流消息触发 30 分钟冷却；冷却期间不得再次调用 `bs.login()`。
- 常规查询不得调用 `bs.logout()`；仅 `close()` 负责显式登出。

---

### Task 1: 添加会话守卫和冷却状态

**Files:**
- Modify: `tradingagents/dataflows/providers/china/baostock.py:6-132`
- Create: `tests/unit/dataflows/test_baostock_session_guard.py`

**Interfaces:**
- Consumes: `BaoStockProvider.bs.login()`, `BaoStockProvider.bs.logout()`。
- Produces: `_run_with_session(operation: Callable[[], T]) -> T`、`close() -> None`，供后续查询方法调用。

- [ ] **Step 1: 写入失败测试，验证连续操作复用登录会话**

```python
from types import SimpleNamespace
from tradingagents.dataflows.providers.china.baostock import BaoStockProvider


def test_run_with_session_reuses_one_login_for_multiple_operations():
    provider = BaoStockProvider()
    provider.bs = SimpleNamespace(
        login=lambda: SimpleNamespace(error_code="0", error_msg=""),
        logout=lambda: None,
    )
    provider.connected = True

    assert provider._run_with_session(lambda: "first") == "first"
    assert provider._run_with_session(lambda: "second") == "second"
    assert provider._session_active is True
```

- [ ] **Step 2: 运行测试，确认因执行器不存在而失败**

Run: `pytest tests/unit/dataflows/test_baostock_session_guard.py::test_run_with_session_reuses_one_login_for_multiple_operations -v`

Expected: FAIL，提示 `BaoStockProvider` 没有 `_run_with_session`。

- [ ] **Step 3: 实现最小会话执行器和 close 方法**

```python
from threading import RLock
from typing import Callable, TypeVar

T = TypeVar("T")

# __init__ 中
self._session_lock = RLock()
self._session_active = False
self._cooldown_until: Optional[datetime] = None


def _run_with_session(self, operation: Callable[[], T]) -> T:
    with self._session_lock:
        self._ensure_session()
        try:
            return operation()
        except Exception:
            self._session_active = False
            raise


def close(self) -> None:
    with self._session_lock:
        if self._session_active:
            self.bs.logout()
            self._session_active = False
```

同时实现 `_ensure_session()`：冷却期抛出连接不可用异常；非冷却期只在 `_session_active` 为假时调用 `bs.login()`；登录成功后设为真。

- [ ] **Step 4: 运行测试，确认通过**

Run: `pytest tests/unit/dataflows/test_baostock_session_guard.py::test_run_with_session_reuses_one_login_for_multiple_operations -v`

Expected: PASS。

- [ ] **Step 5: 提交**

```bash
git add tradingagents/dataflows/providers/china/baostock.py tests/unit/dataflows/test_baostock_session_guard.py
git commit -m "feat: reuse BaoStock session within provider"
```

### Task 2: 添加黑名单冷却与显式关闭测试

**Files:**
- Modify: `tradingagents/dataflows/providers/china/baostock.py:19-132`
- Modify: `tests/unit/dataflows/test_baostock_session_guard.py`

**Interfaces:**
- Consumes: `_run_with_session(operation)`、`close()`。
- Produces: 黑名单/限流冷却行为，后续公开查询统一受保护。

- [ ] **Step 1: 写入失败测试，验证黑名单不重复登录及 close 登出**

```python
from datetime import datetime
from types import SimpleNamespace
import pytest


def test_blacklist_login_failure_starts_cooldown_without_retry():
    login_calls = 0

    def login():
        nonlocal login_calls
        login_calls += 1
        return SimpleNamespace(error_code="100", error_msg="黑名单用户")

    provider = BaoStockProvider()
    provider.bs = SimpleNamespace(login=login, logout=lambda: None)
    provider.connected = True

    with pytest.raises(RuntimeError):
        provider._run_with_session(lambda: None)
    with pytest.raises(RuntimeError):
        provider._run_with_session(lambda: None)

    assert login_calls == 1
    assert provider._cooldown_until > datetime.now()


def test_close_logs_out_an_active_session():
    logout_calls = 0

    def logout():
        nonlocal logout_calls
        logout_calls += 1

    provider = BaoStockProvider()
    provider.bs = SimpleNamespace(logout=logout)
    provider._session_active = True

    provider.close()

    assert logout_calls == 1
    assert provider._session_active is False
```

- [ ] **Step 2: 运行测试，确认当前实现未设置冷却或关闭状态**

Run: `pytest tests/unit/dataflows/test_baostock_session_guard.py -v`

Expected: FAIL，冷却/关闭相关断言失败。

- [ ] **Step 3: 实现冷却判定**

```python
SESSION_COOLDOWN_MINUTES = 30


def _ensure_session(self) -> None:
    now = datetime.now()
    if self._cooldown_until and now < self._cooldown_until:
        raise RuntimeError("BaoStock 当前处于冷却期")
    if self._session_active:
        return

    result = self.bs.login()
    if result.error_code != "0":
        message = result.error_msg or "未知登录错误"
        if "黑名单" in message or "限流" in message:
            self._cooldown_until = now + timedelta(minutes=self.SESSION_COOLDOWN_MINUTES)
        raise RuntimeError(f"BaoStock 登录失败: {message}")
    self._session_active = True
```

- [ ] **Step 4: 运行测试，确认通过**

Run: `pytest tests/unit/dataflows/test_baostock_session_guard.py -v`

Expected: PASS。

- [ ] **Step 5: 提交**

```bash
git add tradingagents/dataflows/providers/china/baostock.py tests/unit/dataflows/test_baostock_session_guard.py
git commit -m "fix: cool down BaoStock after blacklist responses"
```

### Task 3: 将公开查询迁移至会话执行器

**Files:**
- Modify: `tradingagents/dataflows/providers/china/baostock.py:134-979`
- Modify: `tests/unit/dataflows/test_baostock_session_guard.py`

**Interfaces:**
- Consumes: `_run_with_session(operation)`，在操作内假设已登录。
- Produces: 保持原返回值的 `get_stock_list_sync`、`get_stock_list`、`get_valuation_data`、`_get_stock_info_detail`、`get_stock_quotes`、`get_historical_data`、五类财务指标方法。

- [ ] **Step 1: 写入失败测试，验证财务指标共享会话**

```python
import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock


def test_financial_period_uses_one_session_for_all_metrics():
    login_calls = 0

    def login():
        nonlocal login_calls
        login_calls += 1
        return SimpleNamespace(error_code="0", error_msg="")

    provider = BaoStockProvider()
    provider.bs = SimpleNamespace(login=login, logout=lambda: None)
    provider.connected = True
    provider._get_profit_data = AsyncMock(return_value={"profit": 1})
    provider._get_operation_data = AsyncMock(return_value={"operation": 1})
    provider._get_growth_data = AsyncMock(return_value={"growth": 1})
    provider._get_balance_data = AsyncMock(return_value={"balance": 1})
    provider._get_cash_flow_data = AsyncMock(return_value={"cash": 1})

    asyncio.run(provider._fetch_financial_for_period("600000", 2025, 4))

    assert login_calls == 1
```

- [ ] **Step 2: 运行测试，确认当前财务查询未建立会话**

Run: `pytest tests/unit/dataflows/test_baostock_session_guard.py::test_financial_period_uses_one_session_for_all_metrics -v`

Expected: FAIL，`login_calls` 为 0 或多个子方法仍自管登录。

- [ ] **Step 3: 迁移每个登录—查询—登出块**

将每个内部同步函数中以下结构：

```python
lg = self.bs.login()
if lg.error_code != "0":
    raise Exception(f"登录失败: {lg.error_msg}")
try:
    return query()
finally:
    self.bs.logout()
```

替换为：

```python
def query():
    return query_result

return self._run_with_session(query)
```

对 `_fetch_financial_for_period`，以一个同步函数连续执行五个 BaoStock 查询，并用一次 `_run_with_session` 包裹；不得让五个 `_get_*_data` 分别登录。保留所有 DataFrame 转换、字段名和错误返回约定。

- [ ] **Step 4: 运行专项测试与现有相关测试**

Run: `pytest tests/unit/dataflows/test_baostock_session_guard.py tests/unit/dataflows/test_unified_dataframe.py -v`

Expected: PASS。

- [ ] **Step 5: 执行语法检查**

Run: `python -m compileall tradingagents/dataflows/providers/china/baostock.py`

Expected: exit code 0。

- [ ] **Step 6: 提交**

```bash
git add tradingagents/dataflows/providers/china/baostock.py tests/unit/dataflows/test_baostock_session_guard.py
git commit -m "refactor: serialize BaoStock provider queries"
```
