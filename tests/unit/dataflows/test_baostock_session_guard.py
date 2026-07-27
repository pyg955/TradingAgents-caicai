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
