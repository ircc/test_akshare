# -*- coding: utf-8 -*-
"""按配置批量查询并写入 output 目录."""
import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List

from .config_loader import (
    PROJECT_ROOT,
    get_date,
    get_output_dir,
    get_output_filename,
    get_source,
    get_symbols,
    load_config,
)
from .fetcher import get_etf_info


def _serialize(obj: Any) -> Any:
    if isinstance(obj, float):
        return round(obj, 4) if obj == obj else None
    if isinstance(obj, dict):
        return {k: _serialize(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_serialize(x) for x in obj]
    return obj


def _log_result_summary(logger: logging.Logger, symbol: str, info: Dict) -> None:
    """输出单条查询结果摘要（日期、收盘、成交量、成交额、换手）。"""
    if "错误" in info:
        logger.warning("[结果] %s | 失败: %s", symbol, (info.get("错误") or "")[:100])
        return
    price = info.get("股票价格") or {}
    trade = info.get("成交信息") or {}
    date = info.get("日期", "")
    close = price.get("收盘价")
    vol = trade.get("成交量(万手)")
    amount = trade.get("成交额(亿元)")
    turn = trade.get("换手率(%)")
    parts = ["日期=%s" % date]
    if close is not None:
        parts.append("收盘=%.4g" % close)
    if vol is not None:
        parts.append("成交量(万手)=%.2f" % vol)
    if amount is not None:
        parts.append("成交额(亿元)=%.2f" % amount)
    if turn is not None:
        parts.append("换手(%%)=%.2f" % turn)
    logger.info("[结果] %s | %s", symbol, " ".join(parts))


def run_from_config(config_path: str = None) -> Dict[str, Any]:
    """
    按配置查询所有标的，并写入 output 目录。
    返回汇总结果（含 results 列表与 output_file 路径）。
    """
    logger = logging.getLogger(__name__)
    config = load_config(config_path)
    symbols = get_symbols(config)
    target_date = get_date(config)
    source = get_source(config)
    date_str = target_date.strftime("%Y-%m-%d")

    logger.info("[配置] 日期=%s 数据源=%s 标的数=%d", date_str, source, len(symbols))
    logger.info("[配置] 标的: %s", ", ".join(symbols))

    results: List[Dict] = []
    for i, code in enumerate(symbols, 1):
        if not code:
            continue
        logger.info("")
        logger.info("[查询 %d/%d] %s", i, len(symbols), code)
        info = get_etf_info(symbol=code, target_date=target_date, source=source)
        results.append(_serialize(info))
        _log_result_summary(logger, code, info)

    out_dir = get_output_dir(config)
    filename = get_output_filename(config, date_str)
    output_file = out_dir / filename
    logger.info("")
    logger.info("[输出] 写入 %s 共 %d 条", output_file, len(results))
    payload = {
        "date": date_str,
        "source": source,
        "config_symbols": symbols,
        "results": results,
    }
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)

    return {
        "date": date_str,
        "source": source,
        "symbols": symbols,
        "results": results,
        "output_file": str(output_file),
    }
