# -*- coding: utf-8 -*-
"""
入口：按 config 批量查询标的并输出到 output/；也支持单标的命令行。
用法:
  按配置运行（config/default.json）:
    python run.py
    python run.py --config config/default.json
  单标的（兼容旧用法）:
    python run.py --symbol 510300 --date 2025-02-09
"""
import argparse
import json
import sys
from pathlib import Path

# 保证可导入 src 包
sys.path.insert(0, str(Path(__file__).resolve().parent))

from src.etf_quotes import get_etf_info, run_from_config


def _serialize(obj):
    if isinstance(obj, float):
        return round(obj, 4) if obj == obj else None
    if isinstance(obj, dict):
        return {k: _serialize(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_serialize(x) for x in obj]
    return obj


def main():
    parser = argparse.ArgumentParser(description="ETF/标的行情查询（配置或单标的）")
    parser.add_argument("--config", "-c", default=None, help="配置文件路径，默认 config/default.json")
    parser.add_argument("--symbol", "-s", default=None, help="单标的代码（与 --date 一起用时忽略 config）")
    parser.add_argument("--date", "-d", default=None, help="日期 YYYY-MM-DD，默认当天")
    parser.add_argument("--source", default=None, help="数据源: em|sina|tx，默认 em（单标的时有效）")
    args = parser.parse_args()

    if args.symbol:
        from datetime import datetime
        symbol = args.symbol.strip()
        date = args.date
        if date:
            try:
                target = datetime.strptime(date[:10], "%Y-%m-%d")
            except ValueError:
                print("日期格式错误，请使用 YYYY-MM-DD")
                return 1
        else:
            target = datetime.now()
        source = (args.source or "em").strip().lower()
        info = get_etf_info(symbol=symbol, target_date=target, source=source)
        print(json.dumps(_serialize(info), ensure_ascii=False, indent=2))
        return 0

    summary = run_from_config(args.config)
    print("已写入: %s" % summary["output_file"])
    print("标的: %s" % summary["symbols"])
    return 0


if __name__ == "__main__":
    sys.exit(main() or 0)
