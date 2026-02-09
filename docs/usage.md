# 使用说明

## 目录结构

- `config/`：配置文件，默认 `default.json` 控制查询标的与输出
- `src/etf_quotes/`：核心逻辑（获取日线、成交、筹码，按配置运行）
- `output/`：运行结果 JSON 输出目录
- `tests/`：测试用例
- `run.py`：入口脚本

## 配置文件

`config/default.json` 示例：

```json
{
  "source": "em",
  "date": null,
  "symbols": [
    { "code": "510300", "name": "沪深300ETF" },
    { "code": "159915", "name": "创业板ETF" }
  ],
  "output": {
    "dir": "output",
    "filename": "quotes_{date}.json"
  }
}
```

- `source`：数据源，`em`（东方财富）| `sina`（新浪）| `tx`（腾讯），默认 `em`。详见 [数据源说明](sources.md)。
- `date`：查询日期，`null` 表示当天
- `symbols`：标的列表，可为字符串 `"510300"` 或对象 `{"code": "510300", "name": "可选名称"}`
- `output.dir`：输出目录（相对项目根）
- `output.filename`：文件名，`{date}` 会替换为查询日期

## 运行方式

1. **按配置批量查询（结果写入 output/）**

   ```bash
   python run.py
   python run.py --config config/default.json
   ```

2. **单标的命令行**

   ```bash
   python run.py --symbol 510300 --date 2025-02-09
   ```

## 输出文件

默认输出到 `output/quotes_YYYY-MM-DD.json`，结构示例：

```json
{
  "date": "2025-02-09",
  "config_symbols": ["510300", "159915"],
  "results": [
    { "标的代码": "510300", "日期": "2025-02-09", "股票价格": {...}, "成交信息": {...}, "筹码分布情况": {...} },
    ...
  ]
}
```
