# -*- coding: utf-8 -*-
"""ETF/标的行情与成交信息获取（akshare）。"""
from .fetcher import get_etf_info
from .runner import run_from_config

__all__ = ["get_etf_info", "run_from_config"]
