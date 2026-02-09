# -*- coding: utf-8 -*-
"""获取单只 ETF/标的 的日线、成交与筹码分布。"""
import time
from datetime import datetime, timedelta
from typing import Optional

import akshare as ak
import pandas as pd

DEFAULT_SYMBOL = "510300"
FETCH_MAX_RETRIES = 3
FETCH_RETRY_DELAY = 2.5


def _date_to_str(d: datetime) -> str:
    return d.strftime("%Y%m%d")


def get_etf_daily(symbol: str, target_date: Optional[datetime] = None) -> pd.DataFrame:
    """获取指定日期的日线数据；无数据时返回最近交易日."""
    if target_date is None:
        target_date = datetime.now()
    start_dt = target_date - timedelta(days=30)
    end_dt = target_date + timedelta(days=1)
    start = _date_to_str(start_dt)
    end = _date_to_str(end_dt)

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
            if attempt == FETCH_MAX_RETRIES - 1:
                raise e
            time.sleep(FETCH_RETRY_DELAY)

    if df is None or df.empty:
        return pd.DataFrame()
    df["日期"] = pd.to_datetime(df["日期"]).dt.strftime("%Y-%m-%d")
    target_str = target_date.strftime("%Y-%m-%d")
    row = df[df["日期"] == target_str]
    if row.empty:
        row = df.tail(1)
    return row


def get_price_and_volatility(row: pd.DataFrame) -> dict:
    if row is None or row.empty:
        return {}
    r = row.iloc[0]
    amplitude = float(r.get("振幅", 0) or 0)
    return {
        "开盘价": float(r.get("开盘", 0) or 0),
        "收盘价": float(r.get("收盘", 0) or 0),
        "最高价": float(r.get("最高", 0) or 0),
        "最低价": float(r.get("最低", 0) or 0),
        "波动率(振幅%)": round(amplitude, 4),
    }


def get_trade_info(row: pd.DataFrame) -> dict:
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


def _chip_fallback(symbol: str) -> dict:
    return {
        "筹码分布情况": "当前标的或日期无法获取（akshare stock_cyq_em 仅支持部分 A 股/ETF）",
        "90%筹码集中度": None,
        "说明": "可尝试在东方财富 PC/Web 端查看标的 %s 的筹码分布。" % symbol,
    }


def get_chip_distribution_em(
    symbol: str,
    target_date: Optional[datetime] = None,
    adjust: str = "",
) -> dict:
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
            "90成本区间": [
                round(float(r.get("90成本-低", 0) or 0), 4),
                round(float(r.get("90成本-高", 0) or 0), 4),
            ],
            "70%筹码集中度": round(float(r.get("70集中度", 0) or 0), 4),
        }
    except Exception:
        return _chip_fallback(symbol)


def get_etf_info(symbol: str = DEFAULT_SYMBOL, target_date: Optional[datetime] = None) -> dict:
    """获取单只标的的汇总信息（价格、成交、筹码）。"""
    if target_date is None:
        target_date = datetime.now()

    try:
        daily = get_etf_daily(symbol, target_date)
    except Exception as e:
        return {
            "标的代码": symbol,
            "日期": target_date.strftime("%Y-%m-%d"),
            "错误": "获取日线失败（已重试 %d 次）: %s" % (FETCH_MAX_RETRIES, e),
            "股票价格": {},
            "成交信息": {},
            "筹码分布情况": get_chip_distribution_em(symbol, target_date),
        }

    if daily.empty:
        return {
            "标的代码": symbol,
            "日期": target_date.strftime("%Y-%m-%d"),
            "错误": "未获取到日线数据，请检查日期或标的代码",
            "股票价格": {},
            "成交信息": {},
            "筹码分布情况": get_chip_distribution_em(symbol, target_date),
        }

    actual_date = daily.iloc[0]["日期"]
    price = get_price_and_volatility(daily)
    trade = get_trade_info(daily)
    actual_dt = (
        pd.to_datetime(actual_date).to_pydatetime()
        if isinstance(actual_date, str)
        else target_date
    )
    chip = get_chip_distribution_em(symbol, actual_dt)

    return {
        "标的代码": symbol,
        "日期": actual_date,
        "股票价格": price,
        "成交信息": trade,
        "筹码分布情况": chip,
    }
