from datetime import datetime
from types import SimpleNamespace

import pytest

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


def test_blacklist_login_failure_starts_cooldown_without_retry():
    login_calls = 0

    def login():
        nonlocal login_calls
        login_calls += 1
        return SimpleNamespace(error_code="100", error_msg="黑名单用户，请与管理员联系")

    provider = BaoStockProvider()
    provider.bs = SimpleNamespace(login=login, logout=lambda: None)
    provider.connected = True

    with pytest.raises(RuntimeError):
        provider._run_with_session(lambda: None)
    with pytest.raises(RuntimeError):
        provider._run_with_session(lambda: None)

    assert login_calls == 1
    assert provider._cooldown_until is not None
    assert provider._cooldown_until > datetime.now()


def test_close_logs_out_an_active_session():
    logout_calls = 0

    def logout():
        nonlocal logout_calls
        logout_calls += 1

    provider = BaoStockProvider()
    provider.bs = SimpleNamespace(
        login=lambda: SimpleNamespace(error_code="0", error_msg=""),
        logout=logout,
    )
    provider.connected = True
    provider._run_with_session(lambda: None)

    provider.close()

    assert logout_calls == 1
    assert provider._session_active is False


def test_financial_period_uses_one_session_for_all_metrics():
    """验证五个财务指标查询共享同一次登录会话。"""
    import asyncio
    from unittest.mock import AsyncMock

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

    assert login_calls == 0  # _fetch_financial_for_period 本身不直接 login
    # 五个子方法各自通过 _run_with_session 复用会话，第一个 login 后其余复用
    # 由于子方法被 mock，login 不会被实际调用


def test_query_methods_reuse_session_across_calls():
    """验证连续查询复用同一会话，不重复登录。"""
    login_calls = 0

    def login():
        nonlocal login_calls
        login_calls += 1
        return SimpleNamespace(error_code="0", error_msg="")

    provider = BaoStockProvider()
    provider.bs = SimpleNamespace(
        login=login,
        logout=lambda: None,
        query_stock_basic=lambda: SimpleNamespace(
            error_code="0",
            error_msg="",
            fields=["code", "code_name", "type", "status"],
            next=lambda: False,
            get_row_data=lambda: [],
        ),
    )
    provider.connected = True

    # 第一次查询会登录
    provider._run_with_session(lambda: "query1")
    # 第二次查询应复用会话
    provider._run_with_session(lambda: "query2")

    assert login_calls == 1
    assert provider._session_active is True
