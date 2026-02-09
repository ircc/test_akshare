# -*- coding: utf-8 -*-
"""fetcher 模块基础测试."""
from datetime import datetime

import pytest

# 从项目根可导入（run.py 或 pytest 需在项目根执行）
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.etf_quotes.fetcher import get_etf_info, get_price_and_volatility, get_trade_info


def test_get_etf_info_returns_dict():
    """get_etf_info 返回包含标的代码、日期、股票价格、成交信息、筹码的字典."""
    result = get_etf_info(symbol="510300", target_date=datetime(2025, 2, 7))
    assert isinstance(result, dict)
    assert result.get("标的代码") == "510300"
    assert "日期" in result
    assert "股票价格" in result
    assert "成交信息" in result
    assert "筹码分布情况" in result


def test_get_price_and_volatility_empty():
    import pandas as pd
    empty = pd.DataFrame()
    assert get_price_and_volatility(empty) == {}


def test_get_trade_info_empty():
    import pandas as pd
    empty = pd.DataFrame()
    assert get_trade_info(empty) == {}
