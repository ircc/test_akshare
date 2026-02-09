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
import logging
import sys
from pathlib import Path

# 保证可导入 src 包
sys.path.insert(0, str(Path(__file__).resolve().parent))

# 配置根日志：关键步骤 INFO 输出
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)

from src.etf_quotes import get_etf_info, run_from_config


def _serialize(obj):
    if isinstance(obj, float):
        return round(obj, 4) if obj == obj else None
    if isinstance(obj, dict):
        return {k: _serialize(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_serialize(x) for x in obj]
    return obj


def _log_result_summary(logger, symbol: str, info: dict) -> None:
    """输出单条查询结果摘要到日志（日期、收盘、成交量、成交额、换手）。"""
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


def main():
    logger = logging.getLogger(__name__)
    parser = argparse.ArgumentParser(description="ETF/标的行情查询（配置或单标的）")
    parser.add_argument("--config", "-c", default=None, help="配置文件路径，默认 config/default.json")
    parser.add_argument("--symbol", "-s", default=None, help="单标的代码（与 --date 一起用时忽略 config）")
    parser.add_argument("--date", "-d", default=None, help="日期 YYYY-MM-DD，默认当天")
    parser.add_argument("--source", default=None, help="数据源: em|sina|tx，默认 em（单标的时有效）")
    args = parser.parse_args()

    logger.info("======== 开始执行 ========")

    if args.symbol:
        from datetime import datetime
        symbol = args.symbol.strip()
        date = args.date
        if date:
            try:
                target = datetime.strptime(date[:10], "%Y-%m-%d")
            except ValueError:
                logger.error("[配置] 日期格式错误，请使用 YYYY-MM-DD")
                return 1
        else:
            target = datetime.now()
        source = (args.source or "em").strip().lower()
        logger.info("[配置] 模式=单标的 symbol=%s date=%s source=%s", symbol, target.strftime("%Y-%m-%d"), source)
        info = get_etf_info(symbol=symbol, target_date=target, source=source)
        if "错误" in info:
            logger.warning("[结果] 失败 %s | %s", symbol, info.get("错误", "")[:100])
        else:
            _log_result_summary(logger, symbol, info)
        print(json.dumps(_serialize(info), ensure_ascii=False, indent=2))
        logger.info("======== 执行结束 ========")
        return 0

    config_path = args.config or "config/default.json"
    logger.info("[配置] 模式=按配置 config=%s", config_path)
    summary = run_from_config(args.config)
    logger.info("======== 执行结束 ========")
    print("已写入: %s" % summary["output_file"])
    print("标的: %s" % summary["symbols"])
    return 0


if __name__ == "__main__":
    sys.exit(main() or 0)
