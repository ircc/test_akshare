# ETF/标的 行情与成交信息

使用 Python + akshare 按**配置**或**命令行**查询多只/单只标的的行情，结果可写入 **output/** 目录。

## 目录结构

| 目录/文件 | 说明 |
|-----------|------|
| `config/` | 配置文件，`default.json` 控制查询标的与输出 |
| `src/etf_quotes/` | 核心代码：获取日线、成交、筹码分布 |
| `docs/` | 文档（如 [usage.md](docs/usage.md)） |
| `tests/` | 测试用例 |
| `output/` | 运行结果 JSON 输出目录 |
| `run.py` | 入口脚本 |
| `requirements.txt` | 依赖清单 |

## 环境与安装

- Python 3.8+
- 安装依赖：`pip install -r requirements.txt`

## 使用方式

### 1. 按配置批量查询（推荐）

编辑 `config/default.json` 中的 `symbols` 和可选 `date`，然后：

```bash
python run.py
# 或指定配置
python run.py --config config/default.json
```

结果写入 **output/**，文件名由配置的 `output.filename` 决定（如 `quotes_2025-02-09.json`）。

### 2. 单标的命令行

```bash
python run.py --symbol 510300 --date 2025-02-09
python run.py -s 159915
```

### 3. 配置说明

- `source`：数据源 `em`（东方财富）| `sina`（新浪）| `tx`（腾讯），默认 `em`。ETF 可用 em/sina，A 股可用 em/tx。
- `date`：查询日期，`null` 为当天
- `symbols`：标的列表，支持 `"510300"` 或 `{"code": "510300", "name": "沪深300ETF"}`
- `output.dir`：输出目录（默认 `output`）
- `output.filename`：文件名，`{date}` 替换为查询日期

详见 [docs/usage.md](docs/usage.md)、[docs/sources.md](docs/sources.md)。

## 数据内容

- **股票价格**：开盘、收盘、最高、最低、波动率（振幅%）
- **成交信息**：成交量（万手）、换手率、成交额（亿元）
- **筹码分布**：akshare `stock_cyq_em`，含 90% 筹码集中度、获利比例、平均成本等

## 调试

在 VS Code/Cursor 中 F5 运行，选择 `.vscode/launch.json` 中的「按配置运行」或「单标的」配置。
