# -*- coding: utf-8 -*-
"""加载 config 目录下的 JSON 配置."""
import json
from datetime import datetime
from pathlib import Path
from typing import Any, List

# 项目根目录（run.py 所在）
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent


def load_config(path: str = None) -> dict:
    """加载配置。未指定 path 时使用 config/default.json."""
    if path is None:
        path = PROJECT_ROOT / "config" / "default.json"
    else:
        path = Path(path)
    if not path.is_absolute():
        path = PROJECT_ROOT / path
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def get_symbols(config: dict) -> List[str]:
    """从配置中解析标的代码列表。支持 symbols: ["510300", ...] 或 symbols: [{"code": "510300"}, ...]."""
    raw = config.get("symbols") or []
    codes = []
    for item in raw:
        if isinstance(item, str):
            codes.append(item.strip())
        elif isinstance(item, dict) and item.get("code"):
            codes.append(str(item["code"]).strip())
    return codes


def get_date(config: dict) -> datetime:
    """配置中的 date（YYYY-MM-DD）；为 null 时用当天."""
    d = config.get("date")
    if not d:
        return datetime.now()
    if isinstance(d, datetime):
        return d
    return datetime.strptime(str(d).strip()[:10], "%Y-%m-%d")


def get_source(config: dict) -> str:
    """数据源：em=东方财富, sina=新浪, tx=腾讯。默认 em."""
    s = (config.get("source") or "em").strip().lower()
    if s in ("em", "sina", "tx"):
        return s
    return "em"


def get_output_dir(config: dict) -> Path:
    """输出目录，相对项目根."""
    out = config.get("output") or {}
    dirname = out.get("dir", "output")
    p = PROJECT_ROOT / dirname
    p.mkdir(parents=True, exist_ok=True)
    return p


def get_output_filename(config: dict, date_str: str) -> str:
    """输出文件名，支持 {date} 占位."""
    out = config.get("output") or {}
    name = out.get("filename", "quotes_{date}.json")
    return name.replace("{date}", date_str)
