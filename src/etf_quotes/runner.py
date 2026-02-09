# -*- coding: utf-8 -*-
"""按配置批量查询并写入 output 目录."""
import json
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


def run_from_config(config_path: str = None) -> Dict[str, Any]:
    """
    按配置查询所有标的，并写入 output 目录。
    返回汇总结果（含 results 列表与 output_file 路径）。
    """
    config = load_config(config_path)
    symbols = get_symbols(config)
    target_date = get_date(config)
    source = get_source(config)
    date_str = target_date.strftime("%Y-%m-%d")

    results: List[Dict] = []
    for code in symbols:
        if not code:
            continue
        info = get_etf_info(symbol=code, target_date=target_date, source=source)
        results.append(_serialize(info))

    out_dir = get_output_dir(config)
    filename = get_output_filename(config, date_str)
    output_file = out_dir / filename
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
