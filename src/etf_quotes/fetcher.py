# -*- coding: utf-8 -*-
"""获取单只 ETF/标的 的日线、成交与筹码分布。支持多数据源：东方财富(em)、新浪(sina)、腾讯(tx)。"""
import logging
import time
from datetime import datetime, timedelta
from typing import Optional

import akshare as ak
import pandas as pd

logger = logging.getLogger(__name__)

DEFAULT_SYMBOL = "510300"
FETCH_MAX_RETRIES = 3
FETCH_RETRY_DELAY = 2.5

# 支持的日线数据源：em=东方财富, sina=新浪, tx=腾讯（仅 A 股）
# ETF 日线: em, sina；A 股日线: em, tx
SOURCES_ETF = ("em", "sina")
SOURCES_STOCK = ("em", "tx")


def _is_etf_symbol(code: str) -> bool:
    """根据代码前缀判断是否为 ETF（沪 51/52/56/58，深 15/16 等）."""
    c = (code or "").strip()
    if len(c) < 4:
        return False
    return c.startswith(("51", "52", "56", "58", "15", "16", "56", "58"))


def _to_sina_symbol(code: str) -> str:
    """转为新浪标的代码（需 sh/sz 前缀）."""
    c = (code or "").strip()
    if c.startswith(("51", "52", "56", "58")):
        return "sh" + c
    return "sz" + c


def _to_tx_symbol(code: str) -> str:
    """转为腾讯 A 股代码（需 sh/sz 前缀）."""
    c = (code or "").strip()
    if c.startswith("6") or c.startswith("68"):
        return "sh" + c
    return "sz" + c


def _date_to_str(d: datetime) -> str:
    return d.strftime("%Y%m%d")


def _normalize_row_columns(df: pd.DataFrame) -> pd.DataFrame:
    """统一为 日期/开盘/收盘/最高/最低/成交量/成交额/振幅/换手率，缺列填 NaN."""
    col_map = {
        "date": "日期",
        "open": "开盘",
        "close": "收盘",
        "high": "最高",
        "low": "最低",
        "volume": "成交量",
        "amount": "成交额",
    }
    out = pd.DataFrame()
    for en, cn in col_map.items():
        if en in df.columns:
            out[cn] = df[en]
        elif cn in df.columns:
            out[cn] = df[cn]
    if "成交额" not in out.columns:
        out["成交额"] = float("nan")
    if "振幅" not in out.columns:
        out["振幅"] = float("nan")
    if "换手率" not in out.columns:
        out["换手率"] = float("nan")
    if "日期" in out.columns:
        out["日期"] = pd.to_datetime(out["日期"], errors="coerce").dt.strftime("%Y-%m-%d")
    return out


def _get_daily_em_etf(symbol: str, target_date: datetime) -> pd.DataFrame:
    """东方财富 ETF 日线."""
    start_dt = target_date - timedelta(days=30)
    end_dt = target_date + timedelta(days=1)
    df = ak.fund_etf_hist_em(
        symbol=symbol,
        period="daily",
        start_date=_date_to_str(start_dt),
        end_date=_date_to_str(end_dt),
        adjust="",
    )
    if df is None or df.empty:
        return pd.DataFrame()
    df["日期"] = pd.to_datetime(df["日期"]).dt.strftime("%Y-%m-%d")
    target_str = target_date.strftime("%Y-%m-%d")
    row = df[df["日期"] == target_str]
    if row.empty:
        row = df.tail(1)
    return row


def _get_daily_sina_etf(symbol: str, target_date: datetime) -> pd.DataFrame:
    """新浪 ETF 日线（无日期参数，取全量后按日筛选）."""
    sina_code = _to_sina_symbol(symbol)
    df = ak.fund_etf_hist_sina(symbol=sina_code)
    if df is None or df.empty:
        return pd.DataFrame()
    df = _normalize_row_columns(df)
    if df.empty or "日期" not in df.columns:
        return pd.DataFrame()
    target_str = target_date.strftime("%Y-%m-%d")
    row = df[df["日期"] == target_str]
    if row.empty:
        row = df[df["日期"] <= target_str].tail(1)
    if row.empty:
        row = df.tail(1)
    return row


def _get_daily_em_stock(symbol: str, target_date: datetime) -> pd.DataFrame:
    """东方财富 A 股日线."""
    start_dt = target_date - timedelta(days=30)
    end_dt = target_date + timedelta(days=1)
    df = ak.stock_zh_a_hist(
        symbol=symbol,
        period="daily",
        start_date=_date_to_str(start_dt),
        end_date=_date_to_str(end_dt),
        adjust="",
    )
    if df is None or df.empty:
        return pd.DataFrame()
    df["日期"] = pd.to_datetime(df["日期"], errors="coerce").dt.strftime("%Y-%m-%d")
    target_str = target_date.strftime("%Y-%m-%d")
    row = df[df["日期"] == target_str]
    if row.empty:
        row = df.tail(1)
    return row


def _get_daily_tx_stock(symbol: str, target_date: datetime) -> pd.DataFrame:
    """腾讯 A 股日线（列名为英文，需统一）."""
    tx_code = _to_tx_symbol(symbol)
    start_dt = target_date - timedelta(days=60)
    end_dt = target_date + timedelta(days=1)
    df = ak.stock_zh_a_hist_tx(
        symbol=tx_code,
        start_date=_date_to_str(start_dt),
        end_date=_date_to_str(end_dt),
        adjust="",
    )
    if df is None or df.empty:
        return pd.DataFrame()
    # tx 返回 date, open, close, high, low, amount(成交量)
    df = df.rename(columns={"date": "日期", "open": "开盘", "close": "收盘", "high": "最高", "low": "最低", "amount": "成交量"})
    df["日期"] = pd.to_datetime(df["日期"], errors="coerce").dt.strftime("%Y-%m-%d")
    df["成交额"] = float("nan")
    df["振幅"] = float("nan")
    df["换手率"] = float("nan")
    target_str = target_date.strftime("%Y-%m-%d")
    row = df[df["日期"] == target_str]
    if row.empty:
        row = df[df["日期"] <= target_str].tail(1)
    if row.empty:
        row = df.tail(1)
    return row


def get_etf_daily(
    symbol: str,
    target_date: Optional[datetime] = None,
    source: str = "em",
) -> pd.DataFrame:
    """按数据源获取指定日期的日线（统一列名）；无数据时返回最近交易日."""
    if target_date is None:
        target_date = datetime.now()
    source = (source or "em").strip().lower()
    is_etf = _is_etf_symbol(symbol)
    date_str = target_date.strftime("%Y-%m-%d")
    logger.info("  [日线] 请求 标的=%s 日期=%s 数据源=%s 类型=%s", symbol, date_str, source, "ETF" if is_etf else "A股")
    row = pd.DataFrame()

    for attempt in range(FETCH_MAX_RETRIES):
        try:
            if is_etf:
                # 腾讯无 ETF 日线接口，source=tx 时 ETF 先用新浪，无数据再试东方财富
                if source == "sina" or source == "tx":
                    row = _get_daily_sina_etf(symbol, target_date)
                    if row.empty and source == "tx":
                        row = _get_daily_em_etf(symbol, target_date)
                else:
                    row = _get_daily_em_etf(symbol, target_date)
            else:
                if source == "tx":
                    row = _get_daily_tx_stock(symbol, target_date)
                else:
                    row = _get_daily_em_stock(symbol, target_date)
            break
        except Exception as e:
            logger.warning("  [日线] 重试 %d/%d 标的=%s: %s", attempt + 1, FETCH_MAX_RETRIES, symbol, e)
            if attempt == FETCH_MAX_RETRIES - 1:
                raise e
            time.sleep(FETCH_RETRY_DELAY)

    if row.empty:
        logger.warning("  [日线] 无数据 标的=%s 日期=%s", symbol, date_str)
    else:
        logger.info("  [日线] 取到 标的=%s 行日期=%s", symbol, row.iloc[0].get("日期", ""))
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
    amount = r.get("成交额", None)
    amount = float(amount) if amount is not None and pd.notna(amount) else None
    turn = r.get("换手率", None)
    turn = float(turn) if turn is not None and pd.notna(turn) else None
    return {
        "成交量(万手)": round(vol / 10000, 4),
        "换手率(%)": round(turn, 4) if turn is not None else None,
        "成交额(亿元)": round(amount / 1e8, 4) if amount is not None else None,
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
    """筹码分布目前仅支持东方财富 stock_cyq_em."""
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


def get_etf_info(
    symbol: str = DEFAULT_SYMBOL,
    target_date: Optional[datetime] = None,
    source: str = "em",
) -> dict:
    """获取单只标的的汇总信息（价格、成交、筹码）。source: em|sina|tx."""
    if target_date is None:
        target_date = datetime.now()
    source = (source or "em").strip().lower()

    try:
        daily = get_etf_daily(symbol, target_date, source=source)
    except Exception as e:
        logger.warning("  [日线] 异常 标的=%s 错误=%s", symbol, e)
        return {
            "标的代码": symbol,
            "日期": target_date.strftime("%Y-%m-%d"),
            "数据源": source,
            "错误": "获取日线失败（已重试 %d 次）: %s" % (FETCH_MAX_RETRIES, e),
            "股票价格": {},
            "成交信息": {},
            "筹码分布情况": get_chip_distribution_em(symbol, target_date),
        }

    if daily.empty:
        logger.warning("  [日线] 为空 标的=%s 日期=%s", symbol, target_date.strftime("%Y-%m-%d"))
        return {
            "标的代码": symbol,
            "日期": target_date.strftime("%Y-%m-%d"),
            "数据源": source,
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
        "数据源": source,
        "股票价格": price,
        "成交信息": trade,
        "筹码分布情况": chip,
    }
