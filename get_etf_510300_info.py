# -*- coding: utf-8 -*-
"""
获取 ETF/标的 指定日期的行情与成交信息（通过 akshare fund_etf_hist_em，支持 ETF 代码如 510300）。
使用 akshare 获取：价格、成交、波动率；筹码分布需说明 akshare 限制。
需要 Python 3.8+，运行示例：
  py -3 get_etf_510300_info.py [--symbol 510300] [--date YYYY-MM-DD]
"""

import time
from datetime import datetime, timedelta
from typing import Optional

import akshare as ak
import pandas as pd


# 默认标的代码（沪深300ETF）
DEFAULT_SYMBOL = "000977"

# 请求失败时重试次数与间隔（秒），应对东方财富接口偶发连接断开
FETCH_MAX_RETRIES = 3
FETCH_RETRY_DELAY = 2.5


def _date_to_str(d: datetime) -> str:
    """日期转 YYYYMMDD 字符串。"""
    return d.strftime("%Y%m%d")


def get_etf_daily(
    symbol: str = DEFAULT_SYMBOL,
    target_date: Optional[datetime] = None,
) -> pd.DataFrame:
    """
    获取 ETF 指定日期的日线数据（含开盘、收盘、最高、最低、成交量、成交额、换手率、振幅等）。
    若 target_date 为 None，使用当天；若当天无数据则取最近交易日。
    """
    if target_date is None:
        target_date = datetime.now()
    start = _date_to_str(target_date)
    end = start
    # 多取一段时间，避免当天未收盘或非交易日导致空数据
    start_dt = target_date - timedelta(days=30)
    start = _date_to_str(start_dt)
    end_dt = target_date + timedelta(days=1)
    end = _date_to_str(end_dt)

    last_error = None
    for attempt in range(FETCH_MAX_RETRIES):
        try:
            df = ak.fund_etf_hist_em(
                symbol=symbol,
                period="daily",
                start_date=start,
                end_date=end,
                adjust="",
            )
            break
        except Exception as e:
            last_error = e
            if attempt < FETCH_MAX_RETRIES - 1:
                time.sleep(FETCH_RETRY_DELAY)
            else:
                raise last_error

    if df is None or df.empty:
        return pd.DataFrame()

    # 统一列名（akshare 可能返回中文列名）
    df["日期"] = pd.to_datetime(df["日期"]).dt.strftime("%Y-%m-%d")
    target_str = target_date.strftime("%Y-%m-%d")
    row = df[df["日期"] == target_str]
    if row.empty:
        # 取区间内最后一行作为“最近交易日”
        row = df.tail(1)
    return row


def get_price_and_volatility(row: pd.DataFrame) -> dict:
    """从日线行提取：开盘、收盘、最高、最低、波动率（当日振幅%）。"""
    if row is None or row.empty:
        return {}
    r = row.iloc[0]
    # 波动率：用当日振幅(%) 表示当日价格波动幅度
    amplitude = float(r.get("振幅", 0) or 0)
    return {
        "开盘价": float(r.get("开盘", 0) or 0),
        "收盘价": float(r.get("收盘", 0) or 0),
        "最高价": float(r.get("最高", 0) or 0),
        "最低价": float(r.get("最低", 0) or 0),
        "波动率(振幅%)": round(amplitude, 4),
    }


def get_trade_info(row: pd.DataFrame) -> dict:
    """从日线行提取：成交量、换手率、成交额。"""
    if row is None or row.empty:
        return {}
    r = row.iloc[0]
    vol = float(r.get("成交量", 0) or 0)
    amount = float(r.get("成交额", 0) or 0)
    return {
        "成交量(万手)": round(vol / 10000, 4),
        "换手率(%)": round(float(r.get("换手率", 0) or 0), 4),
        "成交额(亿元)": round(amount / 1e8, 4),
    }


def get_chip_distribution_em(
    symbol: str = DEFAULT_SYMBOL,
    target_date: Optional[datetime] = None,
    adjust: str = "",
) -> dict:
    """
    筹码分布与 90% 筹码集中度。
    使用 akshare 官方接口 stock_cyq_em（东方财富-日K-筹码分布），
    文档：https://akshare.akfamily.xyz/data/stock/stock.html#id184
    返回：获利比例、平均成本、90/70 成本区间及集中度等；若不支持该标的或请求失败则返回说明占位。
    """
    try:
        df = ak.stock_cyq_em(symbol=symbol, adjust=adjust)
        if df is None or df.empty:
            return _chip_fallback(symbol)
        target_d = (target_date or datetime.now()).date()
        df["日期"] = pd.to_datetime(df["日期"], errors="coerce").dt.date
        row = df[df["日期"] == target_d]
        if row.empty:
            row = df[df["日期"] <= target_d].tail(1)
        if row.empty:
            row = df.tail(1)
        if row.empty:
            return _chip_fallback(symbol)
        r = row.iloc[0]
        return {
            "筹码分布情况": "来自 akshare stock_cyq_em（东方财富日K筹码分布）",
            "日期": str(r.get("日期", "")),
            "获利比例(%)": round(float(r.get("获利比例", 0) or 0), 4),
            "平均成本": round(float(r.get("平均成本", 0) or 0), 4),
            "90%筹码集中度": round(float(r.get("90集中度", 0) or 0), 4),
            "90成本区间": [round(float(r.get("90成本-低", 0) or 0), 4), round(float(r.get("90成本-高", 0) or 0), 4)],
            "70%筹码集中度": round(float(r.get("70集中度", 0) or 0), 4),
        }
    except Exception:
        return _chip_fallback(symbol)


def _chip_fallback(symbol: str) -> dict:
    """筹码接口不可用时的占位说明。"""
    return {
        "筹码分布情况": "当前标的或日期无法获取（akshare 提供 stock_cyq_em 接口，仅支持部分 A 股/ETF）",
        "90%筹码集中度": None,
        "说明": "可尝试在东方财富 PC/Web 端查看标的 %s 的筹码分布。" % symbol,
    }


def get_etf_info(
    symbol: str = DEFAULT_SYMBOL,
    target_date: Optional[datetime] = None,
) -> dict:
    """
    获取指定 ETF/标的 指定日期的汇总信息。
    - symbol: 标的代码（如 510300），需为 akshare fund_etf_hist_em 支持的 ETF 代码。
    - target_date: 指定日期，默认当天；若当天无数据则用最近交易日。
    返回包含：标的代码、日期、股票价格、成交信息、筹码分布说明。
    """
    if target_date is None:
        target_date = datetime.now()

    try:
        daily = get_etf_daily(symbol, target_date)
    except Exception as e:
        return {
            "标的代码": symbol,
            "日期": target_date.strftime("%Y-%m-%d"),
            "错误": "获取日线数据失败（已重试 %d 次，可能是网络或数据源限制）: %s" % (FETCH_MAX_RETRIES, e),
            "股票价格": {},
            "成交信息": {},
            "筹码分布情况": get_chip_distribution_em(symbol, target_date),
        }

    if daily.empty:
        return {
            "标的代码": symbol,
            "日期": target_date.strftime("%Y-%m-%d"),
            "错误": "未获取到日线数据，请检查日期是否为交易日或标的代码是否正确",
            "股票价格": {},
            "成交信息": {},
            "筹码分布情况": get_chip_distribution_em(symbol, target_date),
        }

    actual_date = daily.iloc[0]["日期"]
    price = get_price_and_volatility(daily)
    trade = get_trade_info(daily)
    actual_dt = pd.to_datetime(actual_date).to_pydatetime() if isinstance(actual_date, str) else target_date
    chip = get_chip_distribution_em(symbol, actual_dt)

    return {
        "标的代码": symbol,
        "日期": actual_date,
        "股票价格": price,
        "成交信息": trade,
        "筹码分布情况": chip,
    }


def main():
    import argparse
    import json

    parser = argparse.ArgumentParser(description="获取 ETF/标的 指定日期的行情与成交信息")
    parser.add_argument(
        "--symbol",
        type=str,
        default=DEFAULT_SYMBOL,
        help="标的代码，如 510300（沪深300ETF），默认 %s" % DEFAULT_SYMBOL,
    )
    parser.add_argument(
        "--date",
        type=str,
        default=None,
        help="日期，格式 YYYY-MM-DD，默认当天",
    )
    args = parser.parse_args()

    symbol = (args.symbol or "").strip()
    if not symbol:
        symbol = DEFAULT_SYMBOL

    if args.date:
        try:
            target = datetime.strptime(args.date, "%Y-%m-%d")
        except ValueError:
            print("日期格式错误，请使用 YYYY-MM-DD")
            return
    else:
        target = datetime.now()

    info = get_etf_info(symbol=symbol, target_date=target)

    # 控制小数与整数的输出格式
    def _serialize(obj):
        if isinstance(obj, float):
            return round(obj, 4) if obj == obj else None  # avoid nan
        if isinstance(obj, dict):
            return {k: _serialize(v) for k, v in obj.items()}
        if isinstance(obj, (list, tuple)):
            return [_serialize(x) for x in obj]
        return obj

    print("%s 行情与成交信息" % symbol)
    print("=" * 50)
    print(json.dumps(_serialize(info), ensure_ascii=False, indent=2))
    return info


if __name__ == "__main__":
    main()
