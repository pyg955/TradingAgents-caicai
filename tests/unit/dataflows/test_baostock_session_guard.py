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
