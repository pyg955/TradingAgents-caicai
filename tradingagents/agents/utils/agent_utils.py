from langchain_core.messages import BaseMessage, HumanMessage, ToolMessage, AIMessage
from typing import List
from typing import Annotated
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.messages import RemoveMessage
from langchain_core.tools import tool
from datetime import date, timedelta, datetime
import functools
import json as _json
import pandas as pd
import os
from dateutil.relativedelta import relativedelta
from langchain_openai import ChatOpenAI
import tradingagents.dataflows.interface as interface
from tradingagents.default_config import DEFAULT_CONFIG
from langchain_core.messages import HumanMessage

# 导入统一日志系统和工具日志装饰器
from tradingagents.utils.logging_init import get_logger
from tradingagents.utils.tool_logging import log_tool_call, log_analysis_step

# 导入日志模块
from tradingagents.utils.logging_manager import get_logger
logger = get_logger('agents')


def create_msg_delete():
    def delete_messages(state):
        """Clear messages and add placeholder for Anthropic compatibility"""
        messages = state["messages"]
        
        # Remove all messages
        removal_operations = [RemoveMessage(id=m.id) for m in messages]
        
        # Add a minimal placeholder message
        placeholder = HumanMessage(content="Continue")
        
        return {"messages": removal_operations + [placeholder]}
    
    return delete_messages


class Toolkit:
    _config = DEFAULT_CONFIG.copy()

    @classmethod
    def update_config(cls, config):
        """Update the class-level configuration."""
        cls._config.update(config)

    @property
    def config(self):
        """Access the configuration."""
        return self._config

    def __init__(self, config=None):
        if config:
            self.update_config(config)

    @staticmethod
    @tool
    def get_reddit_news(
        curr_date: Annotated[str, "Date you want to get news for in yyyy-mm-dd format"],
    ) -> str:
        """
        Retrieve global news from Reddit within a specified time frame.
        Args:
            curr_date (str): Date you want to get news for in yyyy-mm-dd format
        Returns:
            str: A formatted dataframe containing the latest global news from Reddit in the specified time frame.
        """
        
        global_news_result = interface.get_reddit_global_news(curr_date, 7, 5)

        return global_news_result

    @staticmethod
    @tool
    def get_finnhub_news(
        ticker: Annotated[
            str,
            "Search query of a company, e.g. 'AAPL, TSM, etc.",
        ],
        start_date: Annotated[str, "Start date in yyyy-mm-dd format"],
        end_date: Annotated[str, "End date in yyyy-mm-dd format"],
    ):
        """
        Retrieve the latest news about a given stock from Finnhub within a date range
        Args:
            ticker (str): Ticker of a company. e.g. AAPL, TSM
            start_date (str): Start date in yyyy-mm-dd format
            end_date (str): End date in yyyy-mm-dd format
        Returns:
            str: A formatted dataframe containing news about the company within the date range from start_date to end_date
        """

        end_date_str = end_date

        end_date = datetime.strptime(end_date, "%Y-%m-%d")
        start_date = datetime.strptime(start_date, "%Y-%m-%d")
        look_back_days = (end_date - start_date).days

        finnhub_news_result = interface.get_finnhub_news(
            ticker, end_date_str, look_back_days
        )

        return finnhub_news_result

    @staticmethod
    @tool
    def get_reddit_stock_info(
        ticker: Annotated[
            str,
            "Ticker of a company. e.g. AAPL, TSM",
        ],
        curr_date: Annotated[str, "Current date you want to get news for"],
    ) -> str:
        """
        Retrieve the latest news about a given stock from Reddit, given the current date.
        Args:
            ticker (str): Ticker of a company. e.g. AAPL, TSM
            curr_date (str): current date in yyyy-mm-dd format to get news for
        Returns:
            str: A formatted dataframe containing the latest news about the company on the given date
        """

        stock_news_results = interface.get_reddit_company_news(ticker, curr_date, 7, 5)

        return stock_news_results

    @staticmethod
    @tool
    def get_chinese_social_sentiment(
        ticker: Annotated[str, "Ticker of a company. e.g. AAPL, TSM"],
        curr_date: Annotated[str, "Current date in yyyy-mm-dd format"],
    ) -> str:
        """
        获取中国社交媒体和财经平台上关于特定股票的情绪分析和讨论热度。
        整合雪球、东方财富股吧、新浪财经等中国本土平台的数据。
        Args:
            ticker (str): 股票代码，如 AAPL, TSM
            curr_date (str): 当前日期，格式为 yyyy-mm-dd
        Returns:
            str: 包含中国投资者情绪分析、讨论热度、关键观点的格式化报告
        """
        try:
            # 这里可以集成多个中国平台的数据
            chinese_sentiment_results = interface.get_chinese_social_sentiment(ticker, curr_date)
            return chinese_sentiment_results
        except Exception as e:
            # 如果中国平台数据获取失败，回退到原有的Reddit数据
            return interface.get_reddit_company_news(ticker, curr_date, 7, 5)

    @staticmethod
    # @tool  # 已移除：请使用 get_stock_fundamentals_unified 或 get_stock_market_data_unified
    def get_china_stock_data(
        stock_code: Annotated[str, "中国股票代码，如 000001(平安银行), 600519(贵州茅台)"],
        start_date: Annotated[str, "开始日期，格式 yyyy-mm-dd"],
        end_date: Annotated[str, "结束日期，格式 yyyy-mm-dd"],
    ) -> str:
        """
        获取中国A股实时和历史数据，通过Tushare等高质量数据源提供专业的股票数据。
        支持实时行情、历史K线、技术指标等全面数据，自动使用最佳数据源。
        Args:
            stock_code (str): 中国股票代码，如 000001(平安银行), 600519(贵州茅台)
            start_date (str): 开始日期，格式 yyyy-mm-dd
            end_date (str): 结束日期，格式 yyyy-mm-dd
        Returns:
            str: 包含实时行情、历史数据、技术指标的完整股票分析报告
        """
        try:
            logger.debug(f"📊 [DEBUG] ===== agent_utils.get_china_stock_data 开始调用 =====")
            logger.debug(f"📊 [DEBUG] 参数: stock_code={stock_code}, start_date={start_date}, end_date={end_date}")

            from tradingagents.dataflows.interface import get_china_stock_data_unified
            logger.debug(f"📊 [DEBUG] 成功导入统一数据源接口")

            logger.debug(f"📊 [DEBUG] 正在调用统一数据源接口...")
            result = get_china_stock_data_unified(stock_code, start_date, end_date)

            logger.debug(f"📊 [DEBUG] 统一数据源接口调用完成")
            logger.debug(f"📊 [DEBUG] 返回结果类型: {type(result)}")
            logger.debug(f"📊 [DEBUG] 返回结果长度: {len(result) if result else 0}")
            logger.debug(f"📊 [DEBUG] 返回结果前200字符: {str(result)[:200]}...")
            logger.debug(f"📊 [DEBUG] ===== agent_utils.get_china_stock_data 调用结束 =====")

            return result
        except Exception as e:
            import traceback
            error_details = traceback.format_exc()
            logger.error(f"❌ [DEBUG] ===== agent_utils.get_china_stock_data 异常 =====")
            logger.error(f"❌ [DEBUG] 错误类型: {type(e).__name__}")
            logger.error(f"❌ [DEBUG] 错误信息: {str(e)}")
            logger.error(f"❌ [DEBUG] 详细堆栈:")
            print(error_details)
            logger.error(f"❌ [DEBUG] ===== 异常处理结束 =====")
            return f"中国股票数据获取失败: {str(e)}。请检查网络连接或稍后重试。"

    @staticmethod
    @tool
    def get_china_market_overview(
        curr_date: Annotated[str, "当前日期，格式 yyyy-mm-dd"],
    ) -> str:
        """
        获取中国股市整体概览，包括主要指数的实时行情。
        涵盖上证指数、深证成指、创业板指、科创50等主要指数。
        Args:
            curr_date (str): 当前日期，格式 yyyy-mm-dd
        Returns:
            str: 包含主要指数实时行情的市场概览报告
        """
        try:
            # 使用Tushare获取主要指数数据
            from tradingagents.dataflows.providers.china.tushare import get_tushare_adapter

            adapter = get_tushare_adapter()


            # 使用Tushare获取主要指数信息
            # 这里可以扩展为获取具体的指数数据
            return f"""# 中国股市概览 - {curr_date}

## 📊 主要指数
- 上证指数: 数据获取中...
- 深证成指: 数据获取中...
- 创业板指: 数据获取中...
- 科创50: 数据获取中...

## 💡 说明
市场概览功能正在从TDX迁移到Tushare，完整功能即将推出。
当前可以使用股票数据获取功能分析个股。

数据来源: Tushare专业数据源
更新时间: {curr_date}
"""

        except Exception as e:
            return f"中国市场概览获取失败: {str(e)}。正在从TDX迁移到Tushare数据源。"

    @staticmethod
    @tool
    def get_YFin_data(
        symbol: Annotated[str, "ticker symbol of the company"],
        start_date: Annotated[str, "Start date in yyyy-mm-dd format"],
        end_date: Annotated[str, "End date in yyyy-mm-dd format"],
    ) -> str:
        """
        Retrieve the stock price data for a given ticker symbol from Yahoo Finance.
        Args:
            symbol (str): Ticker symbol of the company, e.g. AAPL, TSM
            start_date (str): Start date in yyyy-mm-dd format
            end_date (str): End date in yyyy-mm-dd format
        Returns:
            str: A formatted dataframe containing the stock price data for the specified ticker symbol in the specified date range.
        """

        result_data = interface.get_YFin_data(symbol, start_date, end_date)

        return result_data

    @staticmethod
    @tool
    def get_YFin_data_online(
        symbol: Annotated[str, "ticker symbol of the company"],
        start_date: Annotated[str, "Start date in yyyy-mm-dd format"],
        end_date: Annotated[str, "End date in yyyy-mm-dd format"],
    ) -> str:
        """
        Retrieve the stock price data for a given ticker symbol from Yahoo Finance.
        Args:
            symbol (str): Ticker symbol of the company, e.g. AAPL, TSM
            start_date (str): Start date in yyyy-mm-dd format
            end_date (str): End date in yyyy-mm-dd format
        Returns:
            str: A formatted dataframe containing the stock price data for the specified ticker symbol in the specified date range.
        """

        result_data = interface.get_YFin_data_online(symbol, start_date, end_date)

        return result_data

    @staticmethod
    @tool
    def get_stockstats_indicators_report(
        symbol: Annotated[str, "ticker symbol of the company"],
        indicator: Annotated[
            str, "technical indicator to get the analysis and report of"
        ],
        curr_date: Annotated[
            str, "The current trading date you are trading on, YYYY-mm-dd"
        ],
        look_back_days: Annotated[int, "how many days to look back"] = 30,
    ) -> str:
        """
        Retrieve stock stats indicators for a given ticker symbol and indicator.
        Args:
            symbol (str): Ticker symbol of the company, e.g. AAPL, TSM
            indicator (str): Technical indicator to get the analysis and report of
            curr_date (str): The current trading date you are trading on, YYYY-mm-dd
            look_back_days (int): How many days to look back, default is 30
        Returns:
            str: A formatted dataframe containing the stock stats indicators for the specified ticker symbol and indicator.
        """

        result_stockstats = interface.get_stock_stats_indicators_window(
            symbol, indicator, curr_date, look_back_days, False
        )

        return result_stockstats

    @staticmethod
    @tool
    def get_stockstats_indicators_report_online(
        symbol: Annotated[str, "ticker symbol of the company"],
        indicator: Annotated[
            str, "technical indicator to get the analysis and report of"
        ],
        curr_date: Annotated[
            str, "The current trading date you are trading on, YYYY-mm-dd"
        ],
        look_back_days: Annotated[int, "how many days to look back"] = 30,
    ) -> str:
        """
        Retrieve stock stats indicators for a given ticker symbol and indicator.
        Args:
            symbol (str): Ticker symbol of the company, e.g. AAPL, TSM
            indicator (str): Technical indicator to get the analysis and report of
            curr_date (str): The current trading date you are trading on, YYYY-mm-dd
            look_back_days (int): How many days to look back, default is 30
        Returns:
            str: A formatted dataframe containing the stock stats indicators for the specified ticker symbol and indicator.
        """

        result_stockstats = interface.get_stock_stats_indicators_window(
            symbol, indicator, curr_date, look_back_days, True
        )

        return result_stockstats

    @staticmethod
    @tool
    def get_finnhub_company_insider_sentiment(
        ticker: Annotated[str, "ticker symbol for the company"],
        curr_date: Annotated[
            str,
            "current date of you are trading at, yyyy-mm-dd",
        ],
    ):
        """
        Retrieve insider sentiment information about a company (retrieved from public SEC information) for the past 30 days
        Args:
            ticker (str): ticker symbol of the company
            curr_date (str): current date you are trading at, yyyy-mm-dd
        Returns:
            str: a report of the sentiment in the past 30 days starting at curr_date
        """

        data_sentiment = interface.get_finnhub_company_insider_sentiment(
            ticker, curr_date, 30
        )

        return data_sentiment

    @staticmethod
    @tool
    def get_finnhub_company_insider_transactions(
        ticker: Annotated[str, "ticker symbol"],
        curr_date: Annotated[
            str,
            "current date you are trading at, yyyy-mm-dd",
        ],
    ):
        """
        Retrieve insider transaction information about a company (retrieved from public SEC information) for the past 30 days
        Args:
            ticker (str): ticker symbol of the company
            curr_date (str): current date you are trading at, yyyy-mm-dd
        Returns:
            str: a report of the company's insider transactions/trading information in the past 30 days
        """

        data_trans = interface.get_finnhub_company_insider_transactions(
            ticker, curr_date, 30
        )

        return data_trans

    @staticmethod
    @tool
    def get_simfin_balance_sheet(
        ticker: Annotated[str, "ticker symbol"],
        freq: Annotated[
            str,
            "reporting frequency of the company's financial history: annual/quarterly",
        ],
        curr_date: Annotated[str, "current date you are trading at, yyyy-mm-dd"],
    ):
        """
        Retrieve the most recent balance sheet of a company
        Args:
            ticker (str): ticker symbol of the company
            freq (str): reporting frequency of the company's financial history: annual / quarterly
            curr_date (str): current date you are trading at, yyyy-mm-dd
        Returns:
            str: a report of the company's most recent balance sheet
        """

        data_balance_sheet = interface.get_simfin_balance_sheet(ticker, freq, curr_date)

        return data_balance_sheet

    @staticmethod
    @tool
    def get_simfin_cashflow(
        ticker: Annotated[str, "ticker symbol"],
        freq: Annotated[
            str,
            "reporting frequency of the company's financial history: annual/quarterly",
        ],
        curr_date: Annotated[str, "current date you are trading at, yyyy-mm-dd"],
    ):
        """
        Retrieve the most recent cash flow statement of a company
        Args:
            ticker (str): ticker symbol of the company
            freq (str): reporting frequency of the company's financial history: annual / quarterly
            curr_date (str): current date you are trading at, yyyy-mm-dd
        Returns:
                str: a report of the company's most recent cash flow statement
        """

        data_cashflow = interface.get_simfin_cashflow(ticker, freq, curr_date)

        return data_cashflow

    @staticmethod
    @tool
    def get_simfin_income_stmt(
        ticker: Annotated[str, "ticker symbol"],
        freq: Annotated[
            str,
            "reporting frequency of the company's financial history: annual/quarterly",
        ],
        curr_date: Annotated[str, "current date you are trading at, yyyy-mm-dd"],
    ):
        """
        Retrieve the most recent income statement of a company
        Args:
            ticker (str): ticker symbol of the company
            freq (str): reporting frequency of the company's financial history: annual / quarterly
            curr_date (str): current date you are trading at, yyyy-mm-dd
        Returns:
                str: a report of the company's most recent income statement
        """

        data_income_stmt = interface.get_simfin_income_statements(
            ticker, freq, curr_date
        )

        return data_income_stmt

    @staticmethod
    @tool
    def get_google_news(
        query: Annotated[str, "Query to search with"],
        curr_date: Annotated[str, "Curr date in yyyy-mm-dd format"],
    ):
        """
        Retrieve the latest news from Google News based on a query and date range.
        Args:
            query (str): Query to search with
            curr_date (str): Current date in yyyy-mm-dd format
            look_back_days (int): How many days to look back
        Returns:
            str: A formatted string containing the latest news from Google News based on the query and date range.
        """

        google_news_results = interface.get_google_news(query, curr_date, 7)

        return google_news_results

    @staticmethod
    @tool
    def get_realtime_stock_news(
        ticker: Annotated[str, "Ticker of a company. e.g. AAPL, TSM"],
        curr_date: Annotated[str, "Current date in yyyy-mm-dd format"],
    ) -> str:
        """
        获取股票的实时新闻分析，解决传统新闻源的滞后性问题。
        整合多个专业财经API，提供15-30分钟内的最新新闻。
        支持多种新闻源轮询机制，优先使用实时新闻聚合器，失败时自动尝试备用新闻源。
        对于A股和港股，会优先使用中文财经新闻源（如东方财富）。
        
        Args:
            ticker (str): 股票代码，如 AAPL, TSM, 600036.SH
            curr_date (str): 当前日期，格式为 yyyy-mm-dd
        Returns:
            str: 包含实时新闻分析、紧急程度评估、时效性说明的格式化报告
        """
        from tradingagents.dataflows.realtime_news_utils import get_realtime_stock_news
        return get_realtime_stock_news(ticker, curr_date, hours_back=6)

    @staticmethod
    @tool
    def get_stock_news_openai(
        ticker: Annotated[str, "the company's ticker"],
        curr_date: Annotated[str, "Current date in yyyy-mm-dd format"],
    ):
        """
        Retrieve the latest news about a given stock by using OpenAI's news API.
        Args:
            ticker (str): Ticker of a company. e.g. AAPL, TSM
            curr_date (str): Current date in yyyy-mm-dd format
        Returns:
            str: A formatted string containing the latest news about the company on the given date.
        """

        openai_news_results = interface.get_stock_news_openai(ticker, curr_date)

        return openai_news_results

    @staticmethod
    @tool
    def get_global_news_openai(
        curr_date: Annotated[str, "Current date in yyyy-mm-dd format"],
    ):
        """
        Retrieve the latest macroeconomics news on a given date using OpenAI's macroeconomics news API.
        Args:
            curr_date (str): Current date in yyyy-mm-dd format
        Returns:
            str: A formatted string containing the latest macroeconomic news on the given date.
        """

        openai_news_results = interface.get_global_news_openai(curr_date)

        return openai_news_results

    @staticmethod
    # @tool  # 已移除：请使用 get_stock_fundamentals_unified
    def get_fundamentals_openai(
        ticker: Annotated[str, "the company's ticker"],
        curr_date: Annotated[str, "Current date in yyyy-mm-dd format"],
    ):
        """
        Retrieve the latest fundamental information about a given stock on a given date by using OpenAI's news API.
        Args:
            ticker (str): Ticker of a company. e.g. AAPL, TSM
            curr_date (str): Current date in yyyy-mm-dd format
        Returns:
            str: A formatted string containing the latest fundamental information about the company on the given date.
        """
        logger.debug(f"📊 [DEBUG] get_fundamentals_openai 被调用: ticker={ticker}, date={curr_date}")

        # 检查是否为中国股票
        import re
        if re.match(r'^\d{6}$', str(ticker)):
            logger.debug(f"📊 [DEBUG] 检测到中国A股代码: {ticker}")
            # 使用统一接口获取中国股票名称
            try:
                from tradingagents.dataflows.interface import get_china_stock_info_unified
                stock_info = get_china_stock_info_unified(ticker)

                # 解析股票名称
                if "股票名称:" in stock_info:
                    company_name = stock_info.split("股票名称:")[1].split("\n")[0].strip()
                else:
                    company_name = f"股票代码{ticker}"

                logger.debug(f"📊 [DEBUG] 中国股票名称映射: {ticker} -> {company_name}")
            except Exception as e:
                logger.error(f"⚠️ [DEBUG] 从统一接口获取股票名称失败: {e}")
                company_name = f"股票代码{ticker}"

            # 修改查询以包含正确的公司名称
            modified_query = f"{company_name}({ticker})"
            logger.debug(f"📊 [DEBUG] 修改后的查询: {modified_query}")
        else:
            logger.debug(f"📊 [DEBUG] 检测到非中国股票: {ticker}")
            modified_query = ticker

        try:
            openai_fundamentals_results = interface.get_fundamentals_openai(
                modified_query, curr_date
            )
            logger.debug(f"📊 [DEBUG] OpenAI基本面分析结果长度: {len(openai_fundamentals_results) if openai_fundamentals_results else 0}")
            return openai_fundamentals_results
        except Exception as e:
            logger.error(f"❌ [DEBUG] OpenAI基本面分析失败: {str(e)}")
            return f"基本面分析失败: {str(e)}"

    @staticmethod
    # @tool  # 已移除：请使用 get_stock_fundamentals_unified
    def get_china_fundamentals(
        ticker: Annotated[str, "中国A股股票代码，如600036"],
        curr_date: Annotated[str, "当前日期，格式为yyyy-mm-dd"],
    ):
        """
        获取中国A股股票的基本面信息，使用中国股票数据源。
        Args:
            ticker (str): 中国A股股票代码，如600036, 000001
            curr_date (str): 当前日期，格式为yyyy-mm-dd
        Returns:
            str: 包含股票基本面信息的格式化字符串
        """
        logger.debug(f"📊 [DEBUG] get_china_fundamentals 被调用: ticker={ticker}, date={curr_date}")

        # 检查是否为中国股票
        import re
        if not re.match(r'^\d{6}$', str(ticker)):
            return f"错误：{ticker} 不是有效的中国A股代码格式"

        try:
            # 使用统一数据源接口获取股票数据（默认Tushare，支持备用数据源）
            from tradingagents.dataflows.interface import get_china_stock_data_unified
            logger.debug(f"📊 [DEBUG] 正在获取 {ticker} 的股票数据...")

            # 获取最近30天的数据用于基本面分析
            from datetime import datetime, timedelta
            end_date = datetime.strptime(curr_date, '%Y-%m-%d')
            start_date = end_date - timedelta(days=30)

            stock_data = get_china_stock_data_unified(
                ticker,
                start_date.strftime('%Y-%m-%d'),
                end_date.strftime('%Y-%m-%d')
            )

            logger.debug(f"📊 [DEBUG] 股票数据获取完成，长度: {len(stock_data) if stock_data else 0}")

            if not stock_data or "获取失败" in stock_data or "❌" in stock_data:
                return f"无法获取股票 {ticker} 的基本面数据：{stock_data}"

            # 调用真正的基本面分析
            from tradingagents.dataflows.optimized_china_data import OptimizedChinaDataProvider

            # 创建分析器实例
            analyzer = OptimizedChinaDataProvider()

            # 生成真正的基本面分析报告
            fundamentals_report = analyzer._generate_fundamentals_report(ticker, stock_data)

            logger.debug(f"📊 [DEBUG] 中国基本面分析报告生成完成")
            logger.debug(f"📊 [DEBUG] get_china_fundamentals 结果长度: {len(fundamentals_report)}")

            return fundamentals_report

        except Exception as e:
            import traceback
            error_details = traceback.format_exc()
            logger.error(f"❌ [DEBUG] get_china_fundamentals 失败:")
            logger.error(f"❌ [DEBUG] 错误: {str(e)}")
            logger.error(f"❌ [DEBUG] 堆栈: {error_details}")
            return f"中国股票基本面分析失败: {str(e)}"

    @staticmethod
    # @tool  # 已移除：请使用 get_stock_fundamentals_unified 或 get_stock_market_data_unified
    def get_hk_stock_data_unified(
        symbol: Annotated[str, "港股代码，如：0700.HK、9988.HK等"],
        start_date: Annotated[str, "开始日期，格式：YYYY-MM-DD"],
        end_date: Annotated[str, "结束日期，格式：YYYY-MM-DD"]
    ) -> str:
        """
        获取港股数据的统一接口，优先使用AKShare数据源，备用Yahoo Finance

        Args:
            symbol: 港股代码 (如: 0700.HK)
            start_date: 开始日期 (YYYY-MM-DD)
            end_date: 结束日期 (YYYY-MM-DD)

        Returns:
            str: 格式化的港股数据
        """
        logger.debug(f"🇭🇰 [DEBUG] get_hk_stock_data_unified 被调用: symbol={symbol}, start_date={start_date}, end_date={end_date}")

        try:
            from tradingagents.dataflows.interface import get_hk_stock_data_unified

            result = get_hk_stock_data_unified(symbol, start_date, end_date)

            logger.debug(f"🇭🇰 [DEBUG] 港股数据获取完成，长度: {len(result) if result else 0}")

            return result

        except Exception as e:
            import traceback
            error_details = traceback.format_exc()
            logger.error(f"❌ [DEBUG] get_hk_stock_data_unified 失败:")
            logger.error(f"❌ [DEBUG] 错误: {str(e)}")
            logger.error(f"❌ [DEBUG] 堆栈: {error_details}")
            return f"港股数据获取失败: {str(e)}"

    @staticmethod
    @tool
    @log_tool_call(tool_name="get_stock_fundamentals_unified", log_args=True)
    def get_stock_fundamentals_unified(
        ticker: Annotated[str, "股票代码（支持A股、港股、美股）"],
        start_date: Annotated[str, "开始日期，格式：YYYY-MM-DD"] = None,
        end_date: Annotated[str, "结束日期，格式：YYYY-MM-DD"] = None,
        curr_date: Annotated[str, "当前日期，格式：YYYY-MM-DD"] = None
    ) -> str:
        """
        统一的股票基本面分析工具
        自动识别股票类型（A股、港股、美股）并调用相应的数据源
        支持基于分析级别的数据获取策略

        Args:
            ticker: 股票代码（如：000001、0700.HK、AAPL）
            start_date: 开始日期（可选，格式：YYYY-MM-DD）
            end_date: 结束日期（可选，格式：YYYY-MM-DD）
            curr_date: 当前日期（可选，格式：YYYY-MM-DD）

        Returns:
            str: 基本面分析数据和报告
        """
        logger.info(f"📊 [统一基本面工具] 分析股票: {ticker}")

        # 🔧 获取分析级别配置，支持基于级别的数据获取策略
        research_depth = Toolkit._config.get('research_depth', '标准')
        logger.info(f"🔧 [分析级别] 当前分析级别: {research_depth}")
        
        # 数字等级到中文等级的映射
        numeric_to_chinese = {
            1: "快速",
            2: "基础", 
            3: "标准",
            4: "深度",
            5: "全面"
        }
        
        # 标准化研究深度：支持数字输入
        if isinstance(research_depth, (int, float)):
            research_depth = int(research_depth)
            if research_depth in numeric_to_chinese:
                chinese_depth = numeric_to_chinese[research_depth]
                logger.info(f"🔢 [等级转换] 数字等级 {research_depth} → 中文等级 '{chinese_depth}'")
                research_depth = chinese_depth
            else:
                logger.warning(f"⚠️ 无效的数字等级: {research_depth}，使用默认标准分析")
                research_depth = "标准"
        elif isinstance(research_depth, str):
            # 如果是字符串形式的数字，转换为整数
            if research_depth.isdigit():
                numeric_level = int(research_depth)
                if numeric_level in numeric_to_chinese:
                    chinese_depth = numeric_to_chinese[numeric_level]
                    logger.info(f"🔢 [等级转换] 字符串数字 '{research_depth}' → 中文等级 '{chinese_depth}'")
                    research_depth = chinese_depth
                else:
                    logger.warning(f"⚠️ 无效的字符串数字等级: {research_depth}，使用默认标准分析")
                    research_depth = "标准"
            # 如果已经是中文等级，直接使用
            elif research_depth in ["快速", "基础", "标准", "深度", "全面"]:
                logger.info(f"📝 [等级确认] 使用中文等级: '{research_depth}'")
            else:
                logger.warning(f"⚠️ 未知的研究深度: {research_depth}，使用默认标准分析")
                research_depth = "标准"
        else:
            logger.warning(f"⚠️ 无效的研究深度类型: {type(research_depth)}，使用默认标准分析")
            research_depth = "标准"
        
        # 根据分析级别调整数据获取策略
        # 🔧 修正映射关系：data_depth 应该与 research_depth 保持一致
        if research_depth == "快速":
            # 快速分析：获取基础数据，减少数据源调用
            data_depth = "basic"
            logger.info(f"🔧 [分析级别] 快速分析模式：获取基础数据")
        elif research_depth == "基础":
            # 基础分析：获取标准数据
            data_depth = "standard"
            logger.info(f"🔧 [分析级别] 基础分析模式：获取标准数据")
        elif research_depth == "标准":
            # 标准分析：获取标准数据（不是full！）
            data_depth = "standard"
            logger.info(f"🔧 [分析级别] 标准分析模式：获取标准数据")
        elif research_depth == "深度":
            # 深度分析：获取完整数据
            data_depth = "full"
            logger.info(f"🔧 [分析级别] 深度分析模式：获取完整数据")
        elif research_depth == "全面":
            # 全面分析：获取最全面的数据，包含所有可用数据源
            data_depth = "comprehensive"
            logger.info(f"🔧 [分析级别] 全面分析模式：获取最全面数据")
        else:
            # 默认使用标准分析
            data_depth = "standard"
            logger.info(f"🔧 [分析级别] 未知级别，使用标准分析模式")

        # 添加详细的股票代码追踪日志
        logger.info(f"🔍 [股票代码追踪] 统一基本面工具接收到的原始股票代码: '{ticker}' (类型: {type(ticker)})")
        logger.info(f"🔍 [股票代码追踪] 股票代码长度: {len(str(ticker))}")
        logger.info(f"🔍 [股票代码追踪] 股票代码字符: {list(str(ticker))}")

        # 保存原始ticker用于对比
        original_ticker = ticker

        try:
            from tradingagents.utils.stock_utils import StockUtils
            from datetime import datetime, timedelta

            # 自动识别股票类型
            market_info = StockUtils.get_market_info(ticker)
            is_china = market_info['is_china']
            is_hk = market_info['is_hk']
            is_us = market_info['is_us']

            logger.info(f"🔍 [股票代码追踪] StockUtils.get_market_info 返回的市场信息: {market_info}")
            logger.info(f"📊 [统一基本面工具] 股票类型: {market_info['market_name']}")
            logger.info(f"📊 [统一基本面工具] 货币: {market_info['currency_name']} ({market_info['currency_symbol']})")

            # 检查ticker是否在处理过程中发生了变化
            if str(ticker) != str(original_ticker):
                logger.warning(f"🔍 [股票代码追踪] 警告：股票代码发生了变化！原始: '{original_ticker}' -> 当前: '{ticker}'")

            # 设置默认日期
            if not curr_date:
                curr_date = datetime.now().strftime('%Y-%m-%d')
        
            # 基本面分析优化：不需要大量历史数据，只需要当前价格和财务数据
            # 根据数据深度级别设置不同的分析模块数量，而非历史数据范围
            # 🔧 修正映射关系：analysis_modules 应该与 data_depth 保持一致
            if data_depth == "basic":  # 快速分析：基础模块
                analysis_modules = "basic"
                logger.info(f"📊 [基本面策略] 快速分析模式：获取基础财务指标")
            elif data_depth == "standard":  # 基础/标准分析：标准模块
                analysis_modules = "standard"
                logger.info(f"📊 [基本面策略] 标准分析模式：获取标准财务分析")
            elif data_depth == "full":  # 深度分析：完整模块
                analysis_modules = "full"
                logger.info(f"📊 [基本面策略] 深度分析模式：获取完整基本面分析")
            elif data_depth == "comprehensive":  # 全面分析：综合模块
                analysis_modules = "comprehensive"
                logger.info(f"📊 [基本面策略] 全面分析模式：获取综合基本面分析")
            else:
                analysis_modules = "standard"  # 默认标准分析
                logger.info(f"📊 [基本面策略] 默认模式：获取标准基本面分析")
            
            # 基本面分析策略：
            # 1. 获取10天数据（保证能拿到数据，处理周末/节假日）
            # 2. 只使用最近2天数据参与分析（仅需当前价格）
            days_to_fetch = 10  # 固定获取10天数据
            days_to_analyze = 2  # 只分析最近2天

            logger.info(f"📅 [基本面策略] 获取{days_to_fetch}天数据，分析最近{days_to_analyze}天")

            if not start_date:
                start_date = (datetime.now() - timedelta(days=days_to_fetch)).strftime('%Y-%m-%d')

            if not end_date:
                end_date = curr_date

            result_data = []

            if is_china:
                # 中国A股：基本面分析优化策略 - 只获取必要的当前价格和基本面数据
                logger.info(f"🇨🇳 [统一基本面工具] 处理A股数据，数据深度: {data_depth}...")
                logger.info(f"🔍 [股票代码追踪] 进入A股处理分支，ticker: '{ticker}'")
                logger.info(f"💡 [优化策略] 基本面分析只获取当前价格和财务数据，不获取历史日线数据")

                # 优化策略：基本面分析不需要大量历史日线数据
                # 只获取当前股价信息（最近1-2天即可）和基本面财务数据
                try:
                    # 获取最新股价信息（只需要最近1-2天的数据）
                    from datetime import datetime, timedelta
                    recent_end_date = curr_date
                    recent_start_date = (datetime.strptime(curr_date, '%Y-%m-%d') - timedelta(days=2)).strftime('%Y-%m-%d')

                    from tradingagents.dataflows.interface import get_china_stock_data_unified
                    logger.info(f"🔍 [股票代码追踪] 调用 get_china_stock_data_unified（仅获取最新价格），传入参数: ticker='{ticker}', start_date='{recent_start_date}', end_date='{recent_end_date}'")
                    current_price_data = get_china_stock_data_unified(ticker, recent_start_date, recent_end_date)

                    # 🔍 调试：打印返回数据的前500字符
                    logger.info(f"🔍 [基本面工具调试] A股价格数据返回长度: {len(current_price_data)}")
                    logger.info(f"🔍 [基本面工具调试] A股价格数据前500字符:\n{current_price_data[:500]}")

                    result_data.append(f"## A股当前价格信息\n{current_price_data}")
                except Exception as e:
                    logger.error(f"❌ [基本面工具调试] A股价格数据获取失败: {e}")
                    result_data.append(f"## A股当前价格信息\n获取失败: {e}")
                    current_price_data = ""

                try:
                    # 获取基本面财务数据（这是基本面分析的核心）
                    from tradingagents.dataflows.optimized_china_data import OptimizedChinaDataProvider
                    analyzer = OptimizedChinaDataProvider()
                    logger.info(f"🔍 [股票代码追踪] 调用 OptimizedChinaDataProvider._generate_fundamentals_report，传入参数: ticker='{ticker}', analysis_modules='{analysis_modules}'")

                    # 传递分析模块参数到基本面分析方法
                    fundamentals_data = analyzer._generate_fundamentals_report(ticker, current_price_data, analysis_modules)

                    # 🔍 调试：打印返回数据的前500字符
                    logger.info(f"🔍 [基本面工具调试] A股基本面数据返回长度: {len(fundamentals_data)}")
                    logger.info(f"🔍 [基本面工具调试] A股基本面数据前500字符:\n{fundamentals_data[:500]}")

                    result_data.append(f"## A股基本面财务数据\n{fundamentals_data}")
                except Exception as e:
                    logger.error(f"❌ [基本面工具调试] A股基本面数据获取失败: {e}")
                    result_data.append(f"## A股基本面财务数据\n获取失败: {e}")

            elif is_hk:
                # 港股：使用AKShare数据源，支持多重备用方案
                logger.info(f"🇭🇰 [统一基本面工具] 处理港股数据，数据深度: {data_depth}...")

                hk_data_success = False

                # 🔥 统一策略：所有级别都获取完整数据
                # 原因：提示词是统一的，如果数据不完整会导致LLM基于不存在的数据进行分析（幻觉）
                logger.info(f"🔍 [港股基本面] 统一策略：获取完整数据（忽略 data_depth 参数）")

                # 主要数据源：AKShare
                try:
                    from tradingagents.dataflows.interface import get_hk_stock_data_unified
                    hk_data = get_hk_stock_data_unified(ticker, start_date, end_date)

                    # 🔍 调试：打印返回数据的前500字符
                    logger.info(f"🔍 [基本面工具调试] 港股数据返回长度: {len(hk_data)}")
                    logger.info(f"🔍 [基本面工具调试] 港股数据前500字符:\n{hk_data[:500]}")

                    # 检查数据质量
                    if hk_data and len(hk_data) > 100 and "❌" not in hk_data:
                        result_data.append(f"## 港股数据\n{hk_data}")
                        hk_data_success = True
                        logger.info(f"✅ [统一基本面工具] 港股主要数据源成功")
                    else:
                        logger.warning(f"⚠️ [统一基本面工具] 港股主要数据源质量不佳")

                except Exception as e:
                    logger.error(f"❌ [基本面工具调试] 港股数据获取失败: {e}")

                # 备用方案：基础港股信息
                if not hk_data_success:
                    try:
                        from tradingagents.dataflows.interface import get_hk_stock_info_unified
                        hk_info = get_hk_stock_info_unified(ticker)

                        basic_info = f"""## 港股基础信息

**股票代码**: {ticker}
**股票名称**: {hk_info.get('name', f'港股{ticker}')}
**交易货币**: 港币 (HK$)
**交易所**: 香港交易所 (HKG)
**数据源**: {hk_info.get('source', '基础信息')}

⚠️ 注意：详细的价格和财务数据暂时无法获取，建议稍后重试或使用其他数据源。

**基本面分析建议**：
- 建议查看公司最新财报
- 关注港股市场整体走势
- 考虑汇率因素对投资的影响
"""
                        result_data.append(basic_info)
                        logger.info(f"✅ [统一基本面工具] 港股备用信息成功")

                    except Exception as e2:
                        # 最终备用方案
                        fallback_info = f"""## 港股信息（备用）

**股票代码**: {ticker}
**股票类型**: 港股
**交易货币**: 港币 (HK$)
**交易所**: 香港交易所 (HKG)

❌ 数据获取遇到问题: {str(e2)}

**建议**：
- 请稍后重试
- 或使用其他数据源
- 检查股票代码格式是否正确
"""
                        result_data.append(fallback_info)
                        logger.error(f"❌ [统一基本面工具] 港股所有数据源都失败: {e2}")

            else:
                # 美股：使用OpenAI/Finnhub数据源
                logger.info(f"🇺🇸 [统一基本面工具] 处理美股数据...")

                # 🔥 统一策略：所有级别都获取完整数据
                # 原因：提示词是统一的，如果数据不完整会导致LLM基于不存在的数据进行分析（幻觉）
                logger.info(f"🔍 [美股基本面] 统一策略：获取完整数据（忽略 data_depth 参数）")

                try:
                    from tradingagents.dataflows.interface import get_fundamentals_openai
                    us_data = get_fundamentals_openai(ticker, curr_date)
                    result_data.append(f"## 美股基本面数据\n{us_data}")
                    logger.info(f"✅ [统一基本面工具] 美股数据获取成功")
                except Exception as e:
                    result_data.append(f"## 美股基本面数据\n获取失败: {e}")
                    logger.error(f"❌ [统一基本面工具] 美股数据获取失败: {e}")

            # 组合所有数据
            combined_result = f"""# {ticker} 基本面分析数据

**股票类型**: {market_info['market_name']}
**货币**: {market_info['currency_name']} ({market_info['currency_symbol']})
**分析日期**: {curr_date}
**数据深度级别**: {data_depth}

{chr(10).join(result_data)}

---
*数据来源: 根据股票类型自动选择最适合的数据源*
"""

            # 添加详细的数据获取日志
            logger.info(f"📊 [统一基本面工具] ===== 数据获取完成摘要 =====")
            logger.info(f"📊 [统一基本面工具] 股票代码: {ticker}")
            logger.info(f"📊 [统一基本面工具] 股票类型: {market_info['market_name']}")
            logger.info(f"📊 [统一基本面工具] 数据深度级别: {data_depth}")
            logger.info(f"📊 [统一基本面工具] 获取的数据模块数量: {len(result_data)}")
            logger.info(f"📊 [统一基本面工具] 总数据长度: {len(combined_result)} 字符")
            
            # 记录每个数据模块的详细信息
            for i, data_section in enumerate(result_data, 1):
                section_lines = data_section.split('\n')
                section_title = section_lines[0] if section_lines else "未知模块"
                section_length = len(data_section)
                logger.info(f"📊 [统一基本面工具] 数据模块 {i}: {section_title} ({section_length} 字符)")
                
                # 如果数据包含错误信息，特别标记
                if "获取失败" in data_section or "❌" in data_section:
                    logger.warning(f"⚠️ [统一基本面工具] 数据模块 {i} 包含错误信息")
                else:
                    logger.info(f"✅ [统一基本面工具] 数据模块 {i} 获取成功")
            
            # 根据数据深度级别记录具体的获取策略
            if data_depth in ["basic", "standard"]:
                logger.info(f"📊 [统一基本面工具] 基础/标准级别策略: 仅获取核心价格数据和基础信息")
            elif data_depth in ["full", "detailed", "comprehensive"]:
                logger.info(f"📊 [统一基本面工具] 完整/详细/全面级别策略: 获取价格数据 + 基本面数据")
            else:
                logger.info(f"📊 [统一基本面工具] 默认策略: 获取完整数据")
            
            logger.info(f"📊 [统一基本面工具] ===== 数据获取摘要结束 =====")
            
            return combined_result

        except Exception as e:
            error_msg = f"统一基本面分析工具执行失败: {str(e)}"
            logger.error(f"❌ [统一基本面工具] {error_msg}")
            return error_msg

    @staticmethod
    @tool
    @log_tool_call(tool_name="get_stock_market_data_unified", log_args=True)
    def get_stock_market_data_unified(
        ticker: Annotated[str, "股票代码（支持A股、港股、美股）"],
        start_date: Annotated[str, "开始日期，格式：YYYY-MM-DD。注意：系统会自动扩展到配置的回溯天数（通常为365天），你只需要传递分析日期即可"],
        end_date: Annotated[str, "结束日期，格式：YYYY-MM-DD。通常与start_date相同，传递当前分析日期即可"]
    ) -> str:
        """
        统一的股票市场数据工具
        自动识别股票类型（A股、港股、美股）并调用相应的数据源获取价格和技术指标数据

        ⚠️ 重要：系统会自动扩展日期范围到配置的回溯天数（通常为365天），以确保技术指标计算有足够的历史数据。
        你只需要传递当前分析日期作为 start_date 和 end_date 即可，无需手动计算历史日期范围。

        Args:
            ticker: 股票代码（如：000001、0700.HK、AAPL）
            start_date: 开始日期（格式：YYYY-MM-DD）。传递当前分析日期即可，系统会自动扩展
            end_date: 结束日期（格式：YYYY-MM-DD）。传递当前分析日期即可

        Returns:
            str: 市场数据和技术分析报告

        示例：
            如果分析日期是 2025-11-09，传递：
            - ticker: "00700.HK"
            - start_date: "2025-11-09"
            - end_date: "2025-11-09"
            系统会自动获取 2024-11-09 到 2025-11-09 的365天历史数据
        """
        logger.info(f"📈 [统一市场工具] 分析股票: {ticker}")

        try:
            from tradingagents.utils.stock_utils import StockUtils

            # 自动识别股票类型
            market_info = StockUtils.get_market_info(ticker)
            is_china = market_info['is_china']
            is_hk = market_info['is_hk']
            is_us = market_info['is_us']

            logger.info(f"📈 [统一市场工具] 股票类型: {market_info['market_name']}")
            logger.info(f"📈 [统一市场工具] 货币: {market_info['currency_name']} ({market_info['currency_symbol']}")

            result_data = []

            if is_china:
                # 中国A股：使用中国股票数据源
                logger.info(f"🇨🇳 [统一市场工具] 处理A股市场数据...")

                try:
                    from tradingagents.dataflows.interface import get_china_stock_data_unified
                    stock_data = get_china_stock_data_unified(ticker, start_date, end_date)

                    # 🔍 调试：打印返回数据的前500字符
                    logger.info(f"🔍 [市场工具调试] A股数据返回长度: {len(stock_data)}")
                    logger.info(f"🔍 [市场工具调试] A股数据前500字符:\n{stock_data[:500]}")

                    result_data.append(f"## A股市场数据\n{stock_data}")
                except Exception as e:
                    logger.error(f"❌ [市场工具调试] A股数据获取失败: {e}")
                    result_data.append(f"## A股市场数据\n获取失败: {e}")

            elif is_hk:
                # 港股：使用AKShare数据源
                logger.info(f"🇭🇰 [统一市场工具] 处理港股市场数据...")

                try:
                    from tradingagents.dataflows.interface import get_hk_stock_data_unified
                    hk_data = get_hk_stock_data_unified(ticker, start_date, end_date)

                    # 🔍 调试：打印返回数据的前500字符
                    logger.info(f"🔍 [市场工具调试] 港股数据返回长度: {len(hk_data)}")
                    logger.info(f"🔍 [市场工具调试] 港股数据前500字符:\n{hk_data[:500]}")

                    result_data.append(f"## 港股市场数据\n{hk_data}")
                except Exception as e:
                    logger.error(f"❌ [市场工具调试] 港股数据获取失败: {e}")
                    result_data.append(f"## 港股市场数据\n获取失败: {e}")

            else:
                # 美股：优先使用FINNHUB API数据源
                logger.info(f"🇺🇸 [统一市场工具] 处理美股市场数据...")

                try:
                    from tradingagents.dataflows.providers.us.optimized import get_us_stock_data_cached
                    us_data = get_us_stock_data_cached(ticker, start_date, end_date)
                    result_data.append(f"## 美股市场数据\n{us_data}")
                except Exception as e:
                    result_data.append(f"## 美股市场数据\n获取失败: {e}")

            # 组合所有数据
            combined_result = f"""# {ticker} 市场数据分析

**股票类型**: {market_info['market_name']}
**货币**: {market_info['currency_name']} ({market_info['currency_symbol']})
**分析期间**: {start_date} 至 {end_date}

{chr(10).join(result_data)}

---
*数据来源: 根据股票类型自动选择最适合的数据源*
"""

            logger.info(f"📈 [统一市场工具] 数据获取完成，总长度: {len(combined_result)}")
            return combined_result

        except Exception as e:
            error_msg = f"统一市场数据工具执行失败: {str(e)}"
            logger.error(f"❌ [统一市场工具] {error_msg}")
            return error_msg

    @staticmethod
    @tool
    @log_tool_call(tool_name="get_chanlun_analysis", log_args=True)
    def get_chanlun_analysis(ticker: str, start_date: str, end_date: str, freq: str = "D") -> str:
        """获取股票的缠论分析结果，包括笔、分型、中枢、买卖点信号、背驰等深度分析。

        基于 czsc 0.10.12 API，集成信号函数库。

        Args:
            ticker: 股票代码
            start_date: 开始日期（YYYY-MM-DD）
            end_date: 结束日期（YYYY-MM-DD）
            freq: K线周期，可选值：D(日)、W(周)、M(月)、F120(120分钟)、F60(60分钟)、F30(30分钟)、F15(15分钟)、F5(5分钟)

        Returns:
            JSON字符串，包含 summary（Markdown摘要）和 chart_data（结构化图表数据）
        """
        try:
            import czsc
            from czsc import CZSC, RawBar, Freq, Direction
            from czsc.core import Mark
            from czsc.utils.sig import get_zs_seq
            from czsc.signals import (
                cxt_first_buy_V221126, cxt_first_sell_V221126,
                cxt_third_buy_V230228, cxt_second_bs_V230320,
                cxt_bi_end_V230104, cxt_bi_status_V230101,
                cxt_bi_base_V230228, cxt_bi_trend_V230824,
                cxt_three_bi_V230618, cxt_five_bi_V230619,
                cxt_seven_bi_V230620, cxt_nine_bi_V230621,
                tas_macd_bc_V221201, tas_macd_first_bs_V221201,
                tas_macd_second_bs_V221201, tas_boll_bc_V221118,
            )
            import pandas as pd
            from datetime import datetime, timedelta

            # 周期映射
            freq_map = {
                "D": Freq.D, "W": Freq.W, "M": Freq.M,
                "F120": Freq.F120, "F60": Freq.F60, "F30": Freq.F30,
                "F15": Freq.F15, "F5": Freq.F5,
            }
            freq_enum = freq_map.get(freq, Freq.D)
            freq_label = {"D": "日K", "W": "周K", "M": "月K",
                          "F120": "120分钟", "F60": "60分钟", "F30": "30分钟",
                          "F15": "15分钟", "F5": "5分钟"}.get(freq, "日K")

            logger.info(f"🌀 [缠论分析] 开始分析: {ticker}, {start_date} ~ {end_date}, 周期={freq_label}")

            # 严格使用用户指定的日期范围，不再自动扩展
            end_dt = datetime.strptime(end_date, "%Y-%m-%d")
            start_dt = datetime.strptime(start_date, "%Y-%m-%d")

            # 获取K线数据
            from tradingagents.utils.stock_utils import StockUtils
            market_info = StockUtils.get_market_info(ticker)

            klines = Toolkit._get_kline_dataframe(ticker, start_dt.strftime("%Y-%m-%d"), end_date, market_info, freq=freq)

            if klines is None or len(klines) < 3:
                return _json.dumps({
                    "summary": f"## 缠论分析摘要\n\nK线数据不足（{freq_label}仅 {len(klines) if klines is not None else 0} 根），无法进行缠论分析。至少需要3根K线。",
                    "chart_data": {}
                }, ensure_ascii=False)

            # 转换为 czsc RawBar 列表
            bars = []
            for bar_id, (_, row) in enumerate(klines.iterrows()):
                volume = float(row.get('vol', row.get('volume', 0)))
                bar = RawBar(
                    symbol=ticker,
                    id=bar_id,
                    dt=pd.to_datetime(row['date']),
                    freq=freq_enum,
                    open=float(row['open']),
                    close=float(row['close']),
                    high=float(row['high']),
                    low=float(row['low']),
                    vol=volume,
                    amount=float(row.get('amount', 0)),
                )
                bars.append(bar)

            # 创建 CZSC 对象，自动完成笔/分型/中枢分析
            c = CZSC(bars)

            # ========== 提取笔列表（含丰富力度指标） ==========
            bi_list = []
            for bi in c.bi_list:
                is_up = bi.direction == Direction.Up
                bi_list.append({
                    "start_dt": str(bi.fx_a.dt),
                    "end_dt": str(bi.fx_b.dt),
                    "direction": "up" if is_up else "down",
                    "high": float(bi.high),
                    "low": float(bi.low),
                    "power": float(bi.power),
                    "power_price": float(bi.power_price),
                    "change": float(bi.change),
                    "slope": float(bi.slope),
                    "angle": float(bi.angle),
                    "length": int(bi.length),
                    "rsq": float(getattr(bi, 'rsq', 0)),
                    "snr": float(getattr(bi, 'SNR', 0)),
                })

            # ========== 提取分型列表 ==========
            fx_list = []
            for fx in c.fx_list:
                fx_list.append({
                    "dt": str(fx.dt),
                    "mark": "top" if fx.mark == Mark.G else "bottom",
                    "high": float(fx.high),
                    "low": float(fx.low),
                    "fx": float(fx.fx),
                    "power": str(fx.power_str),
                })

            # ========== 提取中枢列表 ==========
            zs_seq = get_zs_seq(c.bi_list)
            zs_list = []
            for zs in zs_seq:
                zs_list.append({
                    "start_dt": str(zs.sdt),
                    "end_dt": str(zs.edt),
                    "zg": float(zs.zg),
                    "zd": float(zs.zd),
                    "zz": float((zs.zg + zs.zd) / 2),
                    "gg": float(zs.gg),
                    "dd": float(zs.dd),
                    "sdir": "up" if zs.sdir == Direction.Up else "down",
                    "edir": "up" if zs.edir == Direction.Up else "down",
                    "is_valid": bool(zs.is_valid),
                })

            # ========== 信号分析（买卖点 + 背驰 + 笔形态） ==========
            signal_specs = [
                ("一买", cxt_first_buy_V221126),
                ("一卖", cxt_first_sell_V221126),
                ("二买卖", cxt_second_bs_V230320),
                ("三买", cxt_third_buy_V230228),
                ("笔结束", cxt_bi_end_V230104),
                ("笔状态", cxt_bi_status_V230101),
                ("笔基础", cxt_bi_base_V230228),
                ("笔趋势", cxt_bi_trend_V230824),
                ("三笔形态", cxt_three_bi_V230618),
                ("五笔形态", cxt_five_bi_V230619),
                ("七笔形态", cxt_seven_bi_V230620),
                ("九笔形态", cxt_nine_bi_V230621),
                ("MACD背驰", tas_macd_bc_V221201),
                ("MACD一买卖", tas_macd_first_bs_V221201),
                ("MACD二买卖", tas_macd_second_bs_V221201),
                ("BOLL背驰", tas_boll_bc_V221118),
            ]

            def _is_signal_active(sig_val: str) -> bool:
                """判断信号是否为活跃/有意义状态。

                czsc 信号值格式：{状态描述}_{标签}，例如：
                - 其他_任意_任意_0 → 无任何模式（不活跃）
                - 向下_延伸_任意_0 → 当前为向下延伸状态（活跃，虽然末尾是 _0）
                - 一买_任意_任意_1 → 一买信号触发（活跃）
                - 死叉_任意_任意_0 → MACD 死叉状态（活跃）

                判断规则：
                1. 末尾标签非 _0 → 信号触发，活跃
                2. 前缀不是 "其他" → 有具体状态描述，活跃
                3. 其他情况 → 不活跃
                """
                if not sig_val:
                    return False
                # 末尾标签非 _0 → 明确触发的信号
                parts = sig_val.rsplit('_', 1)
                if len(parts) == 2 and parts[1] != '0':
                    return True
                # 前缀不是 "其他" → 有具体状态描述（如"向下延伸"、"死叉"）
                if not sig_val.startswith('其他') and sig_val != '0':
                    return True
                return False

            # 扫描最近 N 根 K 线的信号，找出最新状态和最近触发记录
            scan_window = 20  # 扫描最近 20 根 K 线
            signals = []
            active_signals = []
            for name, func in signal_specs:
                current_sig_val = None
                current_sig_key = None
                recent_active_val = None
                recent_active_di = None
                try:
                    # 获取当前最新状态（di=1）
                    s = func(c, di=1)
                    if s:
                        current_sig_key = list(s.keys())[0]
                        current_sig_val = str(list(s.values())[0])
                    # 扫描最近 scan_window 根 K 线，找出最近的活跃信号
                    for di in range(1, scan_window + 1):
                        try:
                            s2 = func(c, di=di)
                            if s2:
                                v = str(list(s2.values())[0])
                                if _is_signal_active(v):
                                    recent_active_val = v
                                    recent_active_di = di
                                    break
                        except Exception:
                            continue
                except Exception:
                    pass

                if current_sig_val:
                    is_active = _is_signal_active(current_sig_val)
                    # 计算最近触发日期（用于前端在图上标记）
                    trigger_date = None
                    if recent_active_di and len(klines) >= recent_active_di:
                        trigger_idx = len(klines) - recent_active_di
                        trigger_date = str(klines.iloc[trigger_idx]['date'])[:10]
                    sig_info = {
                        "name": name,
                        "key": current_sig_key,
                        "value": current_sig_val,
                        "active": is_active,
                        "recent_active_value": recent_active_val,
                        "recent_active_di": recent_active_di,  # 距今多少根K线
                        "trigger_date": trigger_date,  # 最近触发日期
                    }
                    signals.append(sig_info)
                    if is_active:
                        active_signals.append({
                            "name": name,
                            "value": current_sig_val,
                            "recent_active_di": recent_active_di,
                            "trigger_date": trigger_date,
                        })
                    elif recent_active_val:
                        # 当前不活跃但最近触发过
                        active_signals.append({
                            "name": f"{name}(近{recent_active_di}日)",
                            "value": recent_active_val,
                            "recent_active_di": recent_active_di,
                            "trigger_date": trigger_date,
                        })

            # ========== 背驰检测（力度 + MACD信号） ==========
            # 同时记录背驰段对应的笔索引，便于前端在图上标记
            divergence = {
                "detected": False, "type": None, "description": "无背驰信号",
                "bi_indices": [],  # 形成背驰的笔索引（在 bi_list 中的下标）
                "trigger_date": None,  # 背驰触发日期
            }
            if len(c.bi_list) >= 4:
                last_bi_idx = len(c.bi_list) - 1
                prev_bi_idx = last_bi_idx - 2  # 同向笔（隔一笔）
                last_bi = c.bi_list[last_bi_idx]
                prev_bi = c.bi_list[prev_bi_idx] if prev_bi_idx >= 0 else None
                if prev_bi and last_bi.direction == prev_bi.direction:
                    last_power = abs(float(last_bi.high) - float(last_bi.low))
                    prev_power = abs(float(prev_bi.high) - float(prev_bi.low))
                    if prev_power > 0 and last_power < prev_power * 0.7:
                        divergence = {
                            "detected": True,
                            "type": "力度背驰",
                            "description": f"最近同向笔力度({last_power:.2f})弱于前笔({prev_power:.2f})，存在背驰",
                            "bi_indices": [prev_bi_idx, last_bi_idx],
                            "trigger_date": str(last_bi.fx_b.dt)[:10],
                        }
            # MACD 背驰信号
            for sig in active_signals:
                if '背驰' in sig['name'] or 'BC' in sig['value'].upper():
                    if not divergence["detected"]:
                        # 根据 di 计算触发日期
                        trigger_date = None
                        if sig.get('recent_active_di') and len(klines) >= sig['recent_active_di']:
                            trigger_idx = len(klines) - sig['recent_active_di']
                            trigger_date = str(klines.iloc[trigger_idx]['date'])[:10]
                        divergence = {
                            "detected": True,
                            "type": "MACD背驰",
                            "description": f"{sig['name']}: {sig['value']}",
                            "bi_indices": divergence.get("bi_indices", []),
                            "trigger_date": trigger_date,
                        }

            # ========== 未完成笔 ==========
            ubi_info = None
            if c.ubi:
                ubi = c.ubi
                ubi_info = {
                    "direction": "up" if ubi.get("direction") == Direction.Up else "down",
                    "high": float(ubi.get("high", 0)),
                    "low": float(ubi.get("low", 0)),
                }

            # ========== 走势分类 ==========
            trend_type = "盘整"
            if len(bi_list) >= 2:
                last_two = bi_list[-2:]
                if last_two[-1]["direction"] == "up" and last_two[-1]["high"] > last_two[-2]["high"]:
                    trend_type = "上涨趋势"
                elif last_two[-1]["direction"] == "down" and last_two[-1]["low"] < last_two[-2]["low"]:
                    trend_type = "下跌趋势"

            # ========== 计算 MACD ==========
            close_prices = klines['close'].astype(float).reset_index(drop=True)
            ema12 = close_prices.ewm(span=12, adjust=False).mean()
            ema26 = close_prices.ewm(span=26, adjust=False).mean()
            dif = ema12 - ema26
            dea = dif.ewm(span=9, adjust=False).mean()
            macd_hist = (dif - dea) * 2
            macd_data = []
            for i in range(len(klines)):
                macd_data.append({
                    "dif": round(float(dif.iloc[i]), 4) if not pd.isna(dif.iloc[i]) else 0,
                    "dea": round(float(dea.iloc[i]), 4) if not pd.isna(dea.iloc[i]) else 0,
                    "macd": round(float(macd_hist.iloc[i]), 4) if not pd.isna(macd_hist.iloc[i]) else 0,
                })

            # ========== 构建 chart_data ==========
            klines_data = []
            for _, row in klines.iterrows():
                klines_data.append({
                    "date": str(row['date']),
                    "open": float(row['open']),
                    "high": float(row['high']),
                    "low": float(row['low']),
                    "close": float(row['close']),
                    "vol": float(row.get('vol', row.get('volume', 0))),
                })

            # 实际数据的日期范围（便于前端展示给用户）
            actual_start_date = str(klines['date'].min())[:10]
            actual_end_date = str(klines['date'].max())[:10]

            chart_data = {
                "klines": klines_data,
                "bi_list": bi_list,
                "fx_list": fx_list,
                "zs_list": zs_list,
                "signals": signals,
                "active_signals": active_signals,
                "divergence": divergence,
                "trend_type": trend_type,
                "ubi": ubi_info,
                "last_bi_extend": bool(c.last_bi_extend),
                "czsc_version": czsc.__version__,
                "freq": freq,
                "freq_label": freq_label,
                "macd": macd_data,
                "actual_start_date": actual_start_date,
                "actual_end_date": actual_end_date,
            }

            # ========== 构建 summary ==========
            summary_parts = [
                f"## 缠论分析摘要\n",
                f"**走势类型**: {trend_type}\n\n",
            ]
            if ubi_info:
                summary_parts.append(f"**未完成笔**: {'↑' if ubi_info['direction'] == 'up' else '↓'} "
                                     f"[{ubi_info['low']:.2f} ~ {ubi_info['high']:.2f}]\n")
            if c.last_bi_extend:
                summary_parts.append(f"**最后一笔延伸中**\n")
            summary_parts.append(f"\n### 笔分析\n")
            summary_parts.append(f"- 笔数量: {len(bi_list)}\n")
            summary_parts.append(f"- 分型数量: {len(fx_list)}\n")
            if bi_list:
                last_bi = bi_list[-1]
                summary_parts.append(f"- 最后一笔: {'↑' if last_bi['direction'] == 'up' else '↓'} "
                                     f"力度={last_bi['power']:.2f} 斜率={last_bi['slope']:.4f} "
                                     f"角度={last_bi['angle']:.1f}° 涨跌幅={last_bi['change']:.2%}\n")

            summary_parts.append(f"\n### 中枢分析\n")
            summary_parts.append(f"- 中枢数量: {len(zs_list)}\n")
            if zs_list:
                last_zs = zs_list[-1]
                summary_parts.append(f"- 最新中枢: [{last_zs['zd']:.2f}, {last_zs['zg']:.2f}]"
                                     f" 中轴={last_zs['zz']:.2f}\n")

            summary_parts.append(f"\n### 信号分析\n")
            if active_signals:
                summary_parts.append(f"- 活跃信号: {len(active_signals)} 个\n")
                for sig in active_signals:
                    summary_parts.append(f"  - **{sig['name']}**: {sig['value']}\n")
            else:
                summary_parts.append(f"- 无活跃信号\n")

            summary_parts.append(f"\n### 背驰检测\n")
            summary_parts.append(f"- {divergence['description']}\n")

            summary = "".join(summary_parts)

            logger.info(f"🌀 [缠论分析] 分析完成: 笔={len(bi_list)}, 分型={len(fx_list)}, "
                        f"中枢={len(zs_list)}, 信号={len(active_signals)}/{len(signals)}")

            return _json.dumps({
                "summary": summary,
                "chart_data": chart_data
            }, ensure_ascii=False)

        except ImportError:
            logger.error("❌ [缠论分析] czsc 库未安装")
            return _json.dumps({
                "summary": "## 缠论分析摘要\n\nczsc 库未安装，缠论分析暂不可用。请运行 `pip install czsc` 安装。",
                "chart_data": {}
            }, ensure_ascii=False)
        except Exception as e:
            logger.error(f"❌ [缠论分析] 分析失败: {e}")
            import traceback
            traceback.print_exc()
            return _json.dumps({
                "summary": f"## 缠论分析摘要\n\n缠论分析失败: {str(e)}",
                "chart_data": {}
            }, ensure_ascii=False)

    @staticmethod
    def _fetch_from_baostock(ticker: str, start_date: str, end_date: str, freq: str):
        """通过 BaoStock 直连获取 K 线数据。支持日/周/月/5分/15分/30分/60分。

        Returns:
            DataFrame 或 None
        """
        try:
            # 先做 TCP 端口可达性检测，避免 baostock.login() 在端口不可达时
            # 抛出混乱错误（WinError 10057 / error_code=10002007）
            import socket as _socket
            import baostock.common.contants as _bs_cons
            bs_host = _bs_cons.BAOSTOCK_SERVER_IP
            bs_port = _bs_cons.BAOSTOCK_SERVER_PORT
            try:
                _s = _socket.socket(_socket.AF_INET, _socket.SOCK_STREAM)
                _s.settimeout(5)
                _s.connect((bs_host, bs_port))
                _s.close()
            except Exception as _ne:
                logger.warning(
                    f"⚠️ [缠论分析] BaoStock 服务器 {bs_host}:{bs_port} 不可达: {_ne}。"
                    f"跳过 BaoStock 查询。"
                )
                return None

            import baostock as bs
            s = str(ticker).strip().upper()
            if s.endswith('.SH') or s.endswith('.SZ'):
                code, exch = s.split('.')
                bs_code = f"{'sh' if exch == 'SH' else 'sz'}.{code}"
            elif s.startswith('6'):
                bs_code = f"sh.{s[:6]}"
            else:
                bs_code = f"sz.{s[:6]}"

            # BaoStock frequency 映射
            bs_freq_map = {"D": "d", "W": "w", "M": "m",
                           "F5": "5", "F15": "15", "F30": "30",
                           "F60": "60", "F120": "60"}
            bs_freq = bs_freq_map.get(freq, "d")

            lg = bs.login()
            if lg.error_code != '0':
                raise Exception(f"BaoStock登录失败: {lg.error_msg}")
            try:
                rs = bs.query_history_k_data_plus(
                    code=bs_code,
                    fields="date,code,open,high,low,close,volume,amount",
                    start_date=start_date,
                    end_date=end_date,
                    frequency=bs_freq,
                    adjustflag="2"
                )
                if rs.error_code != '0':
                    raise Exception(f"BaoStock查询失败: {rs.error_msg}")

                data_list = []
                while (rs.error_code == '0') & rs.next():
                    data_list.append(rs.get_row_data())

                if data_list:
                    df = pd.DataFrame(data_list, columns=rs.fields)
                    for col in ['open', 'high', 'low', 'close', 'volume', 'amount']:
                        if col in df.columns:
                            df[col] = pd.to_numeric(df[col], errors='coerce')
                    if 'volume' in df.columns:
                        df = df.rename(columns={'volume': 'vol'})
                    logger.info(f"📊 [缠论分析] BaoStock 直连成功: {bs_code} freq={bs_freq}, {len(df)} 条")
                    return df
                else:
                    logger.warning(f"⚠️ [缠论分析] BaoStock 无数据: {bs_code} freq={bs_freq}")
                    return None
            finally:
                bs.logout()
        except Exception as bs_err:
            logger.warning(f"⚠️ [缠论分析] BaoStock 直连失败: {bs_err}")
            return None

    @staticmethod
    def _get_kline_dataframe(ticker: str, start_date: str, end_date: str, market_info: dict, freq: str = "D"):
        """获取K线数据的 DataFrame 格式

        数据源优先级（按项目约定）：
        1. MongoDB 缓存（tradingagents.stock_daily_quotes，最稳定，所有实时数据源失败时的保底）
        2. BaoStock 直连（支持日/周/月/5分/15分/30分/60分）
        3. AKShare 兜底

        对于周K/月K：先取日K数据，再聚合重采样。
        对于分钟K：跳过 MongoDB 缓存，直接走 BaoStock 分钟数据。

        注意：MongoDB 缓存仅有日K数据。若返回数据未覆盖用户指定日期范围，
        会尝试用 BaoStock 补全。
        """
        try:
            if market_info['is_china']:
                # 分钟级 K 线：实时拉取5分钟数据并按需重采样，不查 MongoDB 缓存（缓存只有日K）
                is_minute_freq = freq in ("F5", "F15", "F30", "F60", "F120")

                if is_minute_freq:
                    # ========== 分钟K：实时拉取5分钟数据，重采样为目标周期 ==========
                    # 始终请求5分钟原始数据（最近15个自然日）
                    from datetime import datetime as _dt, timedelta as _td
                    fetch_end = _dt.now().strftime("%Y-%m-%d")
                    fetch_start = (_dt.now() - _td(days=15)).strftime("%Y-%m-%d")

                    df_5min = Toolkit._fetch_from_baostock(ticker, fetch_start, fetch_end, "F5")
                    if df_5min is None or len(df_5min) < 3:
                        # BaoStock 失败（可能被拉黑），降级到 AKShare
                        logger.info(f"📊 [缠论分析] BaoStock 5分钟K线失败，尝试 AKShare 降级: {ticker}")
                        df_5min = Toolkit._fetch_5min_from_akshare(ticker, fetch_start, fetch_end)
                    if df_5min is None or len(df_5min) < 3:
                        logger.warning(f"⚠️ [缠论分析] 5分钟K线数据不足: {ticker}")
                        return None

                    logger.info(f"📊 [缠论分析] 获取5分钟K线成功: {ticker}, {len(df_5min)} 条")

                    # F5 直接返回，其他周期重采样
                    if freq == "F5":
                        return df_5min

                    df_resampled = Toolkit._resample_5min_kline(df_5min, freq)
                    if df_resampled is not None and len(df_resampled) >= 3:
                        return df_resampled

                    logger.warning(f"⚠️ [缠论分析] 重采样为{freq}失败或数据不足")
                    return None

                # ========== 1. MongoDB 缓存直查（仅日/周/月K）==========
                if not is_minute_freq:
                    try:
                        from pymongo import MongoClient
                        code6 = str(ticker).strip()[:6].zfill(6)
                        mongo_host = os.environ.get("MONGODB_HOST", "localhost")
                        mongo_port = int(os.environ.get("MONGODB_PORT", "27017"))
                        mongo_user = os.environ.get("MONGODB_USERNAME", "")
                        mongo_pass = os.environ.get("MONGODB_PASSWORD", "")

                        if mongo_user and mongo_pass:
                            uri = f"mongodb://{mongo_user}:{mongo_pass}@{mongo_host}:{mongo_port}/"
                        else:
                            uri = f"mongodb://{mongo_host}:{mongo_port}/"

                        client = MongoClient(uri, serverSelectionTimeoutMS=3000)
                        db = client["tradingagents"]
                        coll = db["stock_daily_quotes"]

                        query = {
                            "symbol": code6,
                            "trade_date": {"$gte": start_date, "$lte": end_date},
                        }
                        docs = list(coll.find(query, {"_id": 0}).sort("trade_date", 1))
                        client.close()

                        if docs:
                            df = pd.DataFrame(docs)
                            # 按 trade_date 去重（同日多数据源时保留 akshare，因其数据更全）
                            if "data_source" in df.columns:
                                df['_src_rank'] = df["data_source"].map(
                                    {"akshare": 0, "baostock": 1, "tushare": 2}
                                ).fillna(9).astype(int)
                                df = df.sort_values(["trade_date", "_src_rank"])
                                df = df.drop_duplicates(subset=["trade_date"], keep="first")
                                df = df.drop(columns=["_src_rank"])

                            # 标准化列名
                            rename_map = {"trade_date": "date", "volume": "vol"}
                            df = df.rename(columns={k: v for k, v in rename_map.items() if k in df.columns})

                            # 确保数值列
                            for col in ["open", "high", "low", "close", "vol", "amount"]:
                                if col in df.columns:
                                    df[col] = pd.to_numeric(df[col], errors="coerce")

                            # 检查数据范围是否完整覆盖用户指定区间
                            actual_start = str(df['date'].min())[:10]
                            actual_end = str(df['date'].max())[:10]
                            range_complete = (actual_start <= start_date) and (actual_end >= end_date)

                            # 周K/月K：从日K聚合重采样
                            if freq in ("W", "M"):
                                df = Toolkit._resample_kline(df, freq)
                                if df is not None and len(df) > 0:
                                    logger.info(f"📊 [缠论分析] MongoDB 日K聚合为{freq}: {code6}, {len(df)} 条 ({actual_start} ~ {actual_end})")
                                    if range_complete:
                                        return df
                                    # 数据范围不完整，尝试 BaoStock 补全
                                    logger.info(f"📊 [缠论分析] MongoDB 数据范围不完整({actual_start}~{actual_end})，尝试 BaoStock 补全")
                                    bs_df = Toolkit._fetch_from_baostock(ticker, start_date, end_date, freq)
                                    if bs_df is not None and len(bs_df) >= len(df):
                                        logger.info(f"📊 [缠论分析] BaoStock 补全成功: {len(bs_df)} 条")
                                        return bs_df
                                    logger.info(f"📊 [缠论分析] BaoStock 补全失败，使用 MongoDB 数据")
                                    return df
                            else:
                                logger.info(f"📊 [缠论分析] MongoDB 缓存获取成功: {code6}, {len(df)} 条 ({actual_start} ~ {actual_end})")
                                if range_complete:
                                    return df
                                # 数据范围不完整，尝试 BaoStock 补全
                                logger.info(f"📊 [缠论分析] MongoDB 数据范围不完整({actual_start}~{actual_end} vs 用户要求 {start_date}~{end_date})，尝试 BaoStock 补全")
                                bs_df = Toolkit._fetch_from_baostock(ticker, start_date, end_date, freq)
                                if bs_df is not None and len(bs_df) > len(df):
                                    logger.info(f"📊 [缠论分析] BaoStock 数据更完整: {len(bs_df)} 条")
                                    return bs_df
                                logger.info(f"📊 [缠论分析] BaoStock 数据不完整，使用 MongoDB 数据")
                                return df
                        else:
                            logger.warning(f"⚠️ [缠论分析] MongoDB 缓存无数据: {code6}")
                    except Exception as mg_err:
                        logger.warning(f"⚠️ [缠论分析] MongoDB 缓存查询失败: {mg_err}")

                # ========== 2. BaoStock 直连（支持日/周/月）==========
                bs_df = Toolkit._fetch_from_baostock(ticker, start_date, end_date, freq)
                if bs_df is not None:
                    return bs_df

                # ========== 3. AKShare 降级（BaoStock 被拉黑或不可用时）==========
                logger.info(f"📊 [缠论分析] BaoStock 失败，尝试 AKShare 降级: {ticker}, freq={freq}")
                ak_df = Toolkit._fetch_daily_from_akshare(ticker, start_date, end_date, freq)
                if ak_df is not None:
                    return ak_df
                return None
            elif market_info['is_us']:
                import yfinance as yf
                stock = yf.Ticker(ticker)
                interval_map = {"D": "1d", "W": "1wk", "M": "1mo",
                                "F60": "60m", "F30": "30m", "F15": "15m", "F5": "5m"}
                interval = interval_map.get(freq, "1d")
                df = stock.history(start=start_date, end=end_date, interval=interval)
                if df is not None and len(df) > 0:
                    df = df.reset_index()
                    df = df.rename(columns={'Date': 'date', 'Datetime': 'date',
                                           'Open': 'open', 'Close': 'close',
                                           'High': 'high', 'Low': 'low', 'Volume': 'vol'})
                    return df
            return None
        except Exception as e:
            logger.error(f"❌ [缠论分析] 获取K线数据失败: {e}")
            return None

    @staticmethod
    def _resample_kline(df: pd.DataFrame, freq: str) -> pd.DataFrame:
        """将日K线数据重采样为周K或月K"""
        try:
            if 'date' not in df.columns:
                return None
            df = df.copy()
            df['date'] = pd.to_datetime(df['date'])
            df = df.set_index('date')
            # 重采样规则（pandas 2.2+ 使用 ME 替代 M）
            rule = "W-FRI" if freq == "W" else "ME"
            agg = {
                'open': 'first',
                'high': 'max',
                'low': 'min',
                'close': 'last',
            }
            if 'vol' in df.columns:
                agg['vol'] = 'sum'
            if 'amount' in df.columns:
                agg['amount'] = 'sum'
            resampled = df.resample(rule).agg(agg).dropna(subset=['open', 'close'])
            resampled = resampled.reset_index()
            resampled['date'] = resampled['date'].dt.strftime('%Y-%m-%d')
            return resampled
        except Exception as e:
            logger.warning(f"⚠️ [缠论分析] 重采样失败: {e}")
            return None

    @staticmethod
    def _fetch_daily_from_akshare(ticker: str, start_date: str, end_date: str, freq: str):
        """通过 AKShare 获取日/周/月K线数据（BaoStock 降级数据源）。

        Args:
            ticker: 股票代码
            start_date: 开始日期（YYYY-MM-DD）
            end_date: 结束日期（YYYY-MM-DD）
            freq: 周期 D/W/M

        Returns:
            DataFrame 或 None，列含 date/open/high/low/close/vol/amount
        """
        try:
            import akshare as ak
            s = str(ticker).strip().upper()
            if s.endswith('.SH') or s.endswith('.SZ'):
                code6 = s.split('.')[0]
            else:
                code6 = s[:6].zfill(6)

            freq_map = {"D": "daily", "W": "weekly", "M": "monthly"}
            period = freq_map.get(freq, "daily")

            df = ak.stock_zh_a_hist(symbol=code6, period=period, start_date=start_date.replace("-", ""), end_date=end_date.replace("-", ""), adjust="qfq")
            if df is None or len(df) == 0:
                return None

            # AKShare 返回列名：日期,开盘,收盘,最高,最低,成交量,成交额,...
            rename_map = {
                "日期": "date", "开盘": "open", "收盘": "close",
                "最高": "high", "最低": "low", "成交量": "vol", "成交额": "amount",
            }
            df = df.rename(columns={k: v for k, v in rename_map.items() if k in df.columns})

            # 确保数值列
            for col in ['open', 'high', 'low', 'close', 'vol', 'amount']:
                if col in df.columns:
                    df[col] = pd.to_numeric(df[col], errors='coerce')

            if len(df) > 0:
                logger.info(f"📊 [缠论分析] AKShare {freq}K线成功: {code6}, {len(df)} 条")
                return df
            return None
        except Exception as e:
            logger.warning(f"⚠️ [缠论分析] AKShare 日K线失败: {e}")
            return None

    @staticmethod
    def _fetch_5min_from_akshare(ticker: str, start_date: str, end_date: str):
        """通过 AKShare 获取5分钟K线数据（BaoStock 降级数据源）。

        Args:
            ticker: 股票代码
            start_date: 开始日期（YYYY-MM-DD）
            end_date: 结束日期（YYYY-MM-DD）

        Returns:
            DataFrame 或 None，列含 date/open/high/low/close/vol/amount
        """
        try:
            import akshare as ak
            s = str(ticker).strip().upper()
            if s.endswith('.SH') or s.endswith('.SZ'):
                code6 = s.split('.')[0]
            else:
                code6 = s[:6].zfill(6)

            df = ak.stock_zh_a_minute(symbol=code6, period="5", adjust="qfq")
            if df is None or len(df) == 0:
                return None

            # AKShare 返回的列名为 day, open, high, low, close, volume, amount
            rename_map = {"day": "date", "volume": "vol"}
            df = df.rename(columns={k: v for k, v in rename_map.items() if k in df.columns})

            # 筛选日期范围
            if 'date' in df.columns:
                df['date'] = df['date'].astype(str)
                df = df[(df['date'] >= start_date) & (df['date'] <= end_date + " 23:59:59")]

            # 确保数值列
            for col in ['open', 'high', 'low', 'close', 'vol', 'amount']:
                if col in df.columns:
                    df[col] = pd.to_numeric(df[col], errors='coerce')

            if len(df) > 0:
                logger.info(f"📊 [缠论分析] AKShare 5分钟K线成功: {code6}, {len(df)} 条")
                return df
            return None
        except Exception as e:
            logger.warning(f"⚠️ [缠论分析] AKShare 5分钟K线失败: {e}")
            return None

    @staticmethod
    def _resample_5min_kline(df_5min: pd.DataFrame, target_freq: str) -> pd.DataFrame:
        """将5分钟K线数据重采样为15/30/60/120分钟K线。

        按 A 股交易时段（09:30-11:30, 13:00-15:00）分组聚合，
        确保不跨午休合并。锚点对齐主流行情终端。

        Args:
            df_5min: 5分钟K线数据，需包含 date 列（含时间）
            target_freq: 目标周期，F15/F30/F60/F120

        Returns:
            重采样后的 DataFrame，date 列为字符串格式
        """
        try:
            if df_5min is None or len(df_5min) == 0:
                return None
            if 'date' not in df_5min.columns:
                return None

            df = df_5min.copy()
            df['date'] = pd.to_datetime(df['date'])
            df = df.sort_values('date').reset_index(drop=True)

            # 提取交易日和时间段标记
            df['trade_day'] = df['date'].dt.date
            df['hour'] = df['date'].dt.hour

            # 标记上午/下午 session：09:30-11:30 为上午，13:00-15:00 为下午
            df['session'] = df.apply(
                lambda r: 'am' if r['hour'] < 12 else 'pm', axis=1
            )

            # 每根5分钟K线在当日 session 内的序号（从0开始）
            df['session_seq'] = df.groupby(['trade_day', 'session']).cumcount()

            # 目标周期包含的5分钟根数
            period_map = {"F15": 3, "F30": 6, "F60": 12, "F120": 24}
            period_size = period_map.get(target_freq, 3)
            # 每个目标周期桶的编号
            df['bucket'] = df['session_seq'] // period_size

            # 聚合
            agg = {
                'open': 'first',
                'high': 'max',
                'low': 'min',
                'close': 'last',
            }
            if 'vol' in df.columns:
                agg['vol'] = 'sum'
            if 'amount' in df.columns:
                agg['amount'] = 'sum'

            grouped = df.groupby(['trade_day', 'session', 'bucket']).agg(agg).reset_index()

            # 取每根目标K线的结束时间：该桶最后一根5分钟K线的 date
            last_dates = df.groupby(['trade_day', 'session', 'bucket'])['date'].max().reset_index()
            last_dates = last_dates.rename(columns={'date': 'date'})

            result = grouped.merge(last_dates, on=['trade_day', 'session', 'bucket'])
            cols = ['date', 'open', 'high', 'low', 'close']
            if 'vol' in grouped.columns:
                cols.append('vol')
            if 'amount' in grouped.columns:
                cols.append('amount')
            result = result[cols]
            result = result.sort_values('date').reset_index(drop=True)
            result['date'] = result['date'].dt.strftime('%Y-%m-%d %H:%M:%S')

            logger.info(f"📊 [缠论分析] 5分钟重采样为{target_freq}: {len(result)} 条")
            return result
        except Exception as e:
            logger.warning(f"⚠️ [缠论分析] 5分钟重采样失败: {e}")
            return None

    @staticmethod
    @tool
    @log_tool_call(tool_name="get_stock_news_unified", log_args=True)
    def get_stock_news_unified(
        ticker: Annotated[str, "股票代码（支持A股、港股、美股）"],
        curr_date: Annotated[str, "当前日期，格式：YYYY-MM-DD"]
    ) -> str:
        """
        统一的股票新闻工具
        自动识别股票类型（A股、港股、美股）并调用相应的新闻数据源

        Args:
            ticker: 股票代码（如：000001、0700.HK、AAPL）
            curr_date: 当前日期（格式：YYYY-MM-DD）

        Returns:
            str: 新闻分析报告
        """
        logger.info(f"📰 [统一新闻工具] 分析股票: {ticker}")

        try:
            from tradingagents.utils.stock_utils import StockUtils
            from datetime import datetime, timedelta

            # 自动识别股票类型
            market_info = StockUtils.get_market_info(ticker)
            is_china = market_info['is_china']
            is_hk = market_info['is_hk']
            is_us = market_info['is_us']

            logger.info(f"📰 [统一新闻工具] 股票类型: {market_info['market_name']}")

            # 计算新闻查询的日期范围
            end_date = datetime.strptime(curr_date, '%Y-%m-%d')
            start_date = end_date - timedelta(days=7)
            start_date_str = start_date.strftime('%Y-%m-%d')

            result_data = []

            if is_china or is_hk:
                # 中国A股和港股：使用AKShare东方财富新闻和Google新闻（中文搜索）
                logger.info(f"🇨🇳🇭🇰 [统一新闻工具] 处理中文新闻...")

                # 1. 尝试获取AKShare东方财富新闻
                try:
                    # 处理股票代码
                    clean_ticker = ticker.replace('.SH', '').replace('.SZ', '').replace('.SS', '')\
                                   .replace('.HK', '').replace('.XSHE', '').replace('.XSHG', '')
                    
                    logger.info(f"🇨🇳🇭🇰 [统一新闻工具] 尝试获取东方财富新闻: {clean_ticker}")

                    # 通过 AKShare Provider 获取新闻
                    from tradingagents.dataflows.providers.china.akshare import AKShareProvider

                    provider = AKShareProvider()

                    # 获取东方财富新闻
                    news_df = provider.get_stock_news_sync(symbol=clean_ticker)

                    if news_df is not None and not news_df.empty:
                        # 格式化东方财富新闻
                        em_news_items = []
                        for _, row in news_df.iterrows():
                            # AKShare 返回的字段名
                            news_title = row.get('新闻标题', '') or row.get('标题', '')
                            news_time = row.get('发布时间', '') or row.get('时间', '')
                            news_url = row.get('新闻链接', '') or row.get('链接', '')

                            news_item = f"- **{news_title}** [{news_time}]({news_url})"
                            em_news_items.append(news_item)
                        
                        # 添加到结果中
                        if em_news_items:
                            em_news_text = "\n".join(em_news_items)
                            result_data.append(f"## 东方财富新闻\n{em_news_text}")
                            logger.info(f"🇨🇳🇭🇰 [统一新闻工具] 成功获取{len(em_news_items)}条东方财富新闻")
                except Exception as em_e:
                    logger.error(f"❌ [统一新闻工具] 东方财富新闻获取失败: {em_e}")
                    result_data.append(f"## 东方财富新闻\n获取失败: {em_e}")

                # 2. 获取Google新闻作为补充
                try:
                    # 获取公司中文名称用于搜索
                    if is_china:
                        # A股使用股票代码搜索，添加更多中文关键词
                        clean_ticker = ticker.replace('.SH', '').replace('.SZ', '').replace('.SS', '')\
                                       .replace('.XSHE', '').replace('.XSHG', '')
                        search_query = f"{clean_ticker} 股票 公司 财报 新闻"
                        logger.info(f"🇨🇳 [统一新闻工具] A股Google新闻搜索关键词: {search_query}")
                    else:
                        # 港股使用代码搜索
                        search_query = f"{ticker} 港股"
                        logger.info(f"🇭🇰 [统一新闻工具] 港股Google新闻搜索关键词: {search_query}")

                    from tradingagents.dataflows.interface import get_google_news
                    news_data = get_google_news(search_query, curr_date)
                    result_data.append(f"## Google新闻\n{news_data}")
                    logger.info(f"🇨🇳🇭🇰 [统一新闻工具] 成功获取Google新闻")
                except Exception as google_e:
                    logger.error(f"❌ [统一新闻工具] Google新闻获取失败: {google_e}")
                    result_data.append(f"## Google新闻\n获取失败: {google_e}")

            else:
                # 美股：使用Finnhub新闻
                logger.info(f"🇺🇸 [统一新闻工具] 处理美股新闻...")

                try:
                    from tradingagents.dataflows.interface import get_finnhub_news
                    news_data = get_finnhub_news(ticker, start_date_str, curr_date)
                    result_data.append(f"## 美股新闻\n{news_data}")
                except Exception as e:
                    result_data.append(f"## 美股新闻\n获取失败: {e}")

            # 组合所有数据
            combined_result = f"""# {ticker} 新闻分析

**股票类型**: {market_info['market_name']}
**分析日期**: {curr_date}
**新闻时间范围**: {start_date_str} 至 {curr_date}

{chr(10).join(result_data)}

---
*数据来源: 根据股票类型自动选择最适合的新闻源*
"""

            logger.info(f"📰 [统一新闻工具] 数据获取完成，总长度: {len(combined_result)}")
            return combined_result

        except Exception as e:
            error_msg = f"统一新闻工具执行失败: {str(e)}"
            logger.error(f"❌ [统一新闻工具] {error_msg}")
            return error_msg

    @staticmethod
    @tool
    @log_tool_call(tool_name="get_stock_sentiment_unified", log_args=True)
    def get_stock_sentiment_unified(
        ticker: Annotated[str, "股票代码（支持A股、港股、美股）"],
        curr_date: Annotated[str, "当前日期，格式：YYYY-MM-DD"]
    ) -> str:
        """
        统一的股票情绪分析工具
        自动识别股票类型（A股、港股、美股）并调用相应的情绪数据源

        Args:
            ticker: 股票代码（如：000001、0700.HK、AAPL）
            curr_date: 当前日期（格式：YYYY-MM-DD）

        Returns:
            str: 情绪分析报告
        """
        logger.info(f"😊 [统一情绪工具] 分析股票: {ticker}")

        try:
            from tradingagents.utils.stock_utils import StockUtils

            # 自动识别股票类型
            market_info = StockUtils.get_market_info(ticker)
            is_china = market_info['is_china']
            is_hk = market_info['is_hk']
            is_us = market_info['is_us']

            logger.info(f"😊 [统一情绪工具] 股票类型: {market_info['market_name']}")

            result_data = []

            if is_china or is_hk:
                # 中国A股和港股：使用社交媒体情绪分析
                logger.info(f"🇨🇳🇭🇰 [统一情绪工具] 处理中文市场情绪...")

                try:
                    # 可以集成微博、雪球、东方财富等中文社交媒体情绪
                    # 目前使用基础的情绪分析
                    sentiment_summary = f"""
## 中文市场情绪分析

**股票**: {ticker} ({market_info['market_name']})
**分析日期**: {curr_date}

### 市场情绪概况
- 由于中文社交媒体情绪数据源暂未完全集成，当前提供基础分析
- 建议关注雪球、东方财富、同花顺等平台的讨论热度
- 港股市场还需关注香港本地财经媒体情绪

### 情绪指标
- 整体情绪: 中性
- 讨论热度: 待分析
- 投资者信心: 待评估

*注：完整的中文社交媒体情绪分析功能正在开发中*
"""
                    result_data.append(sentiment_summary)
                except Exception as e:
                    result_data.append(f"## 中文市场情绪\n获取失败: {e}")

            else:
                # 美股：使用Reddit情绪分析
                logger.info(f"🇺🇸 [统一情绪工具] 处理美股情绪...")

                try:
                    from tradingagents.dataflows.interface import get_reddit_sentiment

                    sentiment_data = get_reddit_sentiment(ticker, curr_date)
                    result_data.append(f"## 美股Reddit情绪\n{sentiment_data}")
                except Exception as e:
                    result_data.append(f"## 美股Reddit情绪\n获取失败: {e}")

            # 组合所有数据
            combined_result = f"""# {ticker} 情绪分析

**股票类型**: {market_info['market_name']}
**分析日期**: {curr_date}

{chr(10).join(result_data)}

---
*数据来源: 根据股票类型自动选择最适合的情绪数据源*
"""

            logger.info(f"😊 [统一情绪工具] 数据获取完成，总长度: {len(combined_result)}")
            return combined_result

        except Exception as e:
            error_msg = f"统一情绪分析工具执行失败: {str(e)}"
            logger.error(f"❌ [统一情绪工具] {error_msg}")
            return error_msg
