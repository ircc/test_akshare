# 沪深300ETF(510300) 行情与成交信息

使用 Python + akshare 获取**指定标的**（默认 510300）在**指定日期**（默认当天）的以下信息：

1. **股票价格**：开盘价、收盘价、最高价、最低价、波动率（当日振幅%）
2. **成交信息**：成交量、换手率、成交额
3. **筹码分布**：使用 akshare 官方接口 **stock_cyq_em**（[文档-筹码分布](https://akshare.akfamily.xyz/data/stock/stock.html#id184)），返回获利比例、平均成本、**90%筹码集中度**、90/70 成本区间等；若标的或日期不支持则返回说明占位

## 环境要求

- Python 3.8+
- 依赖：`akshare`、`pandas`

## 安装与运行

```bash
pip install -r requirements.txt
# 使用 Python 3 运行（若系统默认 python 为 2.7，可用 py -3）
py -3 get_etf_510300_info.py
py -3 get_etf_510300_info.py --symbol 510300 --date 2025-02-07
py -3 get_etf_510300_info.py --symbol 159915
```

**调试**：在 VS Code/Cursor 中按 F5 或使用“运行和调试”，选择 `.vscode/launch.json` 中的配置（如“Python: 当前脚本(默认 510300)”或“Python: 指定标的与日期”）。可修改 `launch.json` 中 `args` 的 `--symbol`、`--date` 以调试其它标的或日期。

## 筹码分布说明

脚本使用 akshare 官方接口 **stock_cyq_em**（东方财富-日K-筹码分布），官方文档：[股票数据-筹码分布](https://akshare.akfamily.xyz/data/stock/stock.html#id184)。返回字段包括：获利比例、平均成本、**90%筹码集中度**、90 成本区间、70%筹码集中度等。该接口主要面向 A 股/ETF 行情页（如 510300）；若某标的或日期请求失败，会退回说明占位，可在东方财富 PC/Web 端查看。
