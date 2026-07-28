"""5分钟K线重采样单元测试"""
import pandas as pd
from datetime import datetime, timedelta

from tradingagents.agents.utils.agent_utils import Toolkit


def _make_5min_bars_for_one_day(date_str: str) -> pd.DataFrame:
    """生成一个交易日的完整5分钟K线数据（上午24根 + 下午24根 = 48根）。

    上午: 09:30 ~ 11:25（24根5分钟）
    下午: 13:00 ~ 14:55（24根5分钟）
    """
    rows = []
    base = datetime.strptime(f"{date_str} 09:30:00", "%Y-%m-%d %H:%M:%S")
    # 上午 24 根：09:30, 09:35, ..., 11:25
    for i in range(24):
        dt = base + timedelta(minutes=5 * i)
        rows.append({
            "date": dt.strftime("%Y-%m-%d %H:%M:%S"),
            "open": 10.0 + i,
            "high": 10.5 + i,
            "low": 9.5 + i,
            "close": 10.2 + i,
            "vol": 1000 + i,
            "amount": 10000.0 + i * 100,
        })
    # 下午 24 根：13:00, 13:05, ..., 14:55
    pm_base = datetime.strptime(f"{date_str} 13:00:00", "%Y-%m-%d %H:%M:%S")
    for i in range(24):
        dt = pm_base + timedelta(minutes=5 * i)
        rows.append({
            "date": dt.strftime("%Y-%m-%d %H:%M:%S"),
            "open": 20.0 + i,
            "high": 20.5 + i,
            "low": 19.5 + i,
            "close": 20.2 + i,
            "vol": 2000 + i,
            "amount": 20000.0 + i * 100,
        })
    return pd.DataFrame(rows)


def test_resample_5min_to_15min():
    """15分钟K线应为3根5分钟聚合，一交易日产出16根（上午8根 + 下午8根）"""
    df_5min = _make_5min_bars_for_one_day("2026-07-25")
    result = Toolkit._resample_5min_kline(df_5min, "F15")

    assert result is not None
    # 上午24根/3=8根 + 下午24根/3=8根 = 16根
    assert len(result) == 16
    # 验证第一根 15 分钟 K 的 open 是前三根 5 分钟的 first
    assert result.iloc[0]["open"] == 10.0
    # 验证第一根的 high 是前三根的 max
    assert result.iloc[0]["high"] == 12.5  # 10.5 + 2
    # 验证 vol 是前三根之和
    assert result.iloc[0]["vol"] == 3003  # 1000 + 1001 + 1002


def test_resample_5min_to_30min():
    """30分钟K线应为6根5分钟聚合，一交易日产出8根（上午4根 + 下午4根）"""
    df_5min = _make_5min_bars_for_one_day("2026-07-25")
    result = Toolkit._resample_5min_kline(df_5min, "F30")

    assert result is not None
    assert len(result) == 8


def test_resample_5min_to_60min():
    """60分钟K线应为12根5分钟聚合，一交易日产出4根（上午2根 + 下午2根）"""
    df_5min = _make_5min_bars_for_one_day("2026-07-25")
    result = Toolkit._resample_5min_kline(df_5min, "F60")

    assert result is not None
    assert len(result) == 4


def test_resample_5min_to_120min():
    """120分钟K线应为24根5分钟聚合，一交易日产出2根（上午1根 + 下午1根）"""
    df_5min = _make_5min_bars_for_one_day("2026-07-25")
    result = Toolkit._resample_5min_kline(df_5min, "F120")

    assert result is not None
    assert len(result) == 2


def test_resample_does_not_cross_lunch_break():
    """验证上午最后一根K线不会和下午第一根K线合并"""
    df_5min = _make_5min_bars_for_one_day("2026-07-25")
    result = Toolkit._resample_5min_kline(df_5min, "F120")

    assert result is not None
    assert len(result) == 2
    # 第一根是上午的，第二根是下午的
    # 上午 120 分钟 K 的 close 应为上午最后一根 5 分钟的 close
    assert result.iloc[0]["close"] == 33.2  # 10.2 + 23 (第24根, index=23)
    # 下午 120 分钟 K 的 close 应为下午最后一根 5 分钟的 close
    assert result.iloc[1]["close"] == 43.2  # 20.2 + 23


def test_resample_multiple_days():
    """验证多交易日重采样正确"""
    df1 = _make_5min_bars_for_one_day("2026-07-24")
    df2 = _make_5min_bars_for_one_day("2026-07-25")
    df_5min = pd.concat([df1, df2], ignore_index=True)

    result = Toolkit._resample_5min_kline(df_5min, "F60")
    assert result is not None
    # 每天4根60分钟K，2天 = 8根
    assert len(result) == 8


def test_resample_empty_df():
    """空DataFrame应返回None"""
    df = pd.DataFrame(columns=["date", "open", "high", "low", "close", "vol"])
    result = Toolkit._resample_5min_kline(df, "F15")
    assert result is None


def test_resample_none_df():
    """None应返回None"""
    result = Toolkit._resample_5min_kline(None, "F15")
    assert result is None
