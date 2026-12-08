# 缠论分析师模块实施计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 在 LangGraph 工作流中新增"缠论分析师"节点，接入 czsc 库执行深度缠论分析，产出 AI 解读报告与结构化图表数据，前端用 ECharts 渲染。

**Architecture:** 缠论分析师作为 `create_chanlun_analyst(llm, toolkit)` 工厂函数，通过 `get_chanlun_analysis` 工具调用 czsc 获取笔/段/中枢/买卖点/背驰分析，LLM 解读生成 Markdown 报告存入 `chanlun_report`，结构化数据存入 `chanlun_data`，前端用 ECharts 渲染图表。

**Tech Stack:** Python、LangGraph、czsc、langchain-core、Vue 3、TypeScript、ECharts。

## Global Constraints

- 分析师 ID 为 `chanlun`，节点名为 `Chanlun Analyst`，工具节点名为 `tools_chanlun`。
- 状态字段：`chanlun_report`（str）、`chanlun_tool_call_count`（int）、`chanlun_data`（dict）。
- 工具方法名：`get_chanlun_analysis`。
- 条件路由方法名：`should_continue_chanlun`，返回 `"tools_chanlun"` 或 `"Msg Clear Chanlun"`。
- 前端分析师中文名："缠论分析师"，icon：`Histogram`。
- 报告标签页标题：`🌀 缠论分析`。
- czsc 依赖版本：`czsc>=0.9.0`。
- 不修改其他分析师的现有逻辑。

---

## File Structure

- Create: `tradingagents/agents/analysts/chanlun_analyst.py` — 缠论分析师节点实现
- Modify: `tradingagents/agents/utils/agent_states.py` — 添加 chanlun 状态字段
- Modify: `tradingagents/agents/utils/agent_utils.py` — 添加 `get_chanlun_analysis` 工具方法
- Modify: `tradingagents/agents/__init__.py` — 注册 `create_chanlun_analyst`
- Modify: `tradingagents/graph/trading_graph.py` — 添加 `chanlun` ToolNode
- Modify: `tradingagents/graph/setup.py` — 添加 chanlun 分析师分支
- Modify: `tradingagents/graph/conditional_logic.py` — 添加 `should_continue_chanlun`
- Modify: `app/services/simple_analysis_service.py` — 提取 `chanlun_report` 和 `chanlun_data`
- Modify: `app/routers/analysis.py` — 返回 `chanlun_report` 和 `chanlun_data`
- Modify: `requirements.txt` — 添加 czsc 依赖
- Modify: `frontend/src/constants/analysts.ts` — 添加缠论分析师常量
- Modify: `frontend/src/views/Analysis/SingleAnalysis.vue` — 添加报告标签页和 ECharts 图表

### Task 1: 安装 czsc 依赖并添加状态字段

**Files:**
- Modify: `requirements.txt`
- Modify: `tradingagents/agents/utils/agent_states.py:53-85`

**Interfaces:**
- Produces: `AgentState` 新增 `chanlun_report`、`chanlun_tool_call_count`、`chanlun_data` 字段，供后续任务使用。

- [ ] **Step 1: 安装 czsc**

运行：

```powershell
.\.venv\Scripts\pip install "czsc>=0.9.0"
```

预期：安装成功。

- [ ] **Step 2: 将 czsc 添加到 requirements.txt**

在 `requirements.txt` 末尾添加一行 `czsc>=0.9.0`。

- [ ] **Step 3: 在 AgentState 添加 chanlun 字段**

在 `tradingagents/agents/utils/agent_states.py` 的 `AgentState` 类中，在 `fundamentals_report` 字段之后、`market_tool_call_count` 之前添加：

```python
    chanlun_report: Annotated[str, "Report from the Chanlun Analyst"]
    chanlun_data: Annotated[dict, "Structured czsc chart data for frontend rendering"]
```

在 `fundamentals_tool_call_count` 之后添加：

```python
    chanlun_tool_call_count: Annotated[int, "Chanlun analyst tool call counter"]
```

- [ ] **Step 4: 验证导入**

运行：

```powershell
.\.venv\Scripts\python -c "from tradingagents.agents.utils.agent_states import AgentState; print('OK')"
```

预期：输出 `OK`。

- [ ] **Step 5: 提交**

```powershell
git add requirements.txt tradingagents/agents/utils/agent_states.py
git commit -m "feat(chanlun): add czsc dependency and AgentState fields"
```

### Task 2: 添加 czsc 分析工具方法

**Files:**
- Modify: `tradingagents/agents/utils/agent_utils.py`（在 Toolkit 类中新增方法）

**Interfaces:**
- Consumes: `czsc.analyze.CZSC`、`czsc.objects.RawBar`、Toolkit 内部已有的 K 线数据获取逻辑（`get_stock_market_data_unified` 返回的数据）。
- Produces: `Toolkit.get_chanlun_analysis` 工具方法，返回 JSON 字符串 `{"summary": str, "chart_data": dict}`。

- [ ] **Step 1: 添加 get_chanlun_analysis 工具方法**

在 `tradingagents/agents/utils/agent_utils.py` 的 `Toolkit` 类中，在 `get_stock_market_data_unified` 方法之后，添加以下方法。注意需要先在文件顶部添加必要的 import。

在文件顶部 import 区域添加：

```python
import json as _json
```

在 Toolkit 类中 `get_stock_market_data_unified` 方法之后添加：

```python
    @tool
    @log_tool_call(tool_name="get_chanlun_analysis", log_args=True)
    def get_chanlun_analysis(self, ticker: str, start_date: str, end_date: str) -> str:
        """获取股票的缠论分析结果，包括笔、线段、中枢、买卖点、背驰等深度分析。

        Args:
            ticker: 股票代码
            start_date: 开始日期（YYYY-MM-DD）
            end_date: 结束日期（YYYY-MM-DD）

        Returns:
            JSON字符串，包含 summary（Markdown摘要）和 chart_data（结构化图表数据）
        """
        try:
            from czsc.analyze import CZSC
            from czsc.objects import RawBar
            import pandas as pd
            from datetime import datetime, timedelta

            logger.info(f"🌀 [缠论分析] 开始分析: {ticker}, {start_date} ~ {end_date}")

            # 计算日期范围（默认取最近365天）
            end_dt = datetime.strptime(end_date, "%Y-%m-%d")
            start_dt = datetime.strptime(start_date, "%Y-%m-%d")
            if (end_dt - start_dt).days < 60:
                start_dt = end_dt - timedelta(days=365)

            # 复用统一数据获取逻辑获取K线数据
            from tradingagents.utils.stock_utils import StockUtils
            market_info = StockUtils.get_market_info(ticker)

            # 获取K线数据（复用 get_stock_market_data_unified 的内部逻辑）
            # 直接调用 Toolkit 自身的方法获取原始数据
            raw_data = self.get_stock_market_data_unified.invoke({
                "ticker": ticker,
                "start_date": start_dt.strftime("%Y-%m-%d"),
                "end_date": end_date
            })

            # 解析K线数据：从 raw_data 字符串中提取 OHLCV 数据
            # get_stock_market_data_unified 返回的是格式化文本，需要重新获取结构化数据
            # 使用 dataflows 接口直接获取 DataFrame
            klines = self._get_kline_dataframe(ticker, start_dt.strftime("%Y-%m-%d"), end_date, market_info)

            if klines is None or len(klines) < 10:
                return _json.dumps({
                    "summary": "## 缠论分析摘要\n\nK线数据不足，无法进行缠论分析。至少需要10根K线。",
                    "chart_data": {}
                }, ensure_ascii=False)

            # 转换为 czsc RawBar 列表
            bars = []
            for _, row in klines.iterrows():
                bar = RawBar(
                    symbol=ticker,
                    dt=pd.to_datetime(row['date']),
                    open=float(row['open']),
                    close=float(row['close']),
                    high=float(row['high']),
                    low=float(row['low']),
                    vol=float(row.get('vol', row.get('volume', 0))),
                )
                bars.append(bar)

            # 创建 CZSC 对象，自动完成笔/段/中枢/买卖点分析
            c = CZSC(bars)

            # 提取笔列表
            bi_list = []
            for bi in c.bi_list:
                bi_list.append({
                    "start_dt": str(bi.fx_a.dt),
                    "end_dt": str(bi.fx_b.dt),
                    "direction": "up" if bi.direction.value == 1 else "down",
                    "high": float(bi.high),
                    "low": float(bi.low),
                })

            # 提取线段列表
            segment_list = []
            if hasattr(c, 'seg_list') and c.seg_list:
                for seg in c.seg_list:
                    segment_list.append({
                        "start_dt": str(seg.fx_a.dt),
                        "end_dt": str(seg.fx_b.dt),
                        "direction": "up" if seg.direction.value == 1 else "down",
                        "bi_count": len(seg.bi_list) if hasattr(seg, 'bi_list') else 0,
                    })

            # 提取中枢列表
            zs_list = []
            if hasattr(c, 'zs_list') and c.zs_list:
                for zs in c.zs_list:
                    zs_list.append({
                        "start_dt": str(getattr(zs, 'sdt', zs.start_dt if hasattr(zs, 'start_dt') else '')),
                        "end_dt": str(getattr(zs, 'edt', zs.end_dt if hasattr(zs, 'end_dt') else '')),
                        "zg": float(zs.zg),
                        "zd": float(zs.zd),
                        "zz": float(zs.zg + zs.zd) / 2,
                    })

            # 提取买卖点列表
            bs_list = []
            if hasattr(c, 'finished_bs') and c.finished_bs:
                for bs in c.finished_bs:
                    bs_list.append({
                        "dt": str(bs.dt),
                        "type": str(bs.type.value) if hasattr(bs.type, 'value') else str(bs.type),
                        "price": float(bs.price),
                        "info": str(getattr(bs, 'info', '')),
                    })

            # 背驰检测
            divergence = {"detected": False, "type": None, "description": "无背驰信号"}
            if hasattr(c, 'bi_list') and len(c.bi_list) >= 4:
                # 简单背驰检测：比较最近两笔的力度
                last_bi = c.bi_list[-1]
                prev_bi = c.bi_list[-3] if len(c.bi_list) >= 3 else None
                if prev_bi and last_bi.direction.value != prev_bi.direction.value:
                    # 同向笔力度比较
                    last_power = abs(float(last_bi.high) - float(last_bi.low))
                    prev_power = abs(float(prev_bi.high) - float(prev_bi.low))
                    if prev_power > 0 and last_power < prev_power * 0.7:
                        divergence = {
                            "detected": True,
                            "type": "趋势背驰",
                            "description": f"最近一笔力度({last_power:.2f})明显弱于前同向笔({prev_power:.2f})，存在背驰信号"
                        }

            # 走势分类
            trend_type = "盘整"
            if len(bi_list) >= 2:
                last_two = bi_list[-2:]
                if last_two[-1]["direction"] == "up" and last_two[-1]["high"] > last_two[-2]["high"]:
                    trend_type = "上涨趋势"
                elif last_two[-1]["direction"] == "down" and last_two[-1]["low"] < last_two[-2]["low"]:
                    trend_type = "下跌趋势"

            # 构建 chart_data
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

            chart_data = {
                "klines": klines_data,
                "bi_list": bi_list,
                "segment_list": segment_list,
                "zs_list": zs_list,
                "bs_list": bs_list,
                "divergence": divergence,
                "trend_type": trend_type,
            }

            # 构建 summary
            summary_parts = [
                f"## 缠论分析摘要\n",
                f"**走势类型**: {trend_type}\n",
            ]
            if zs_list:
                last_zs = zs_list[-1]
                summary_parts.append(f"**当前中枢**: [{last_zs['zd']:.2f}, {last_zs['zg']:.2f}]\n")
            if bs_list:
                last_bs = bs_list[-1]
                summary_parts.append(f"**最新买卖点**: {last_bs['type']}（价格: {last_bs['price']:.2f}）\n")
            summary_parts.append(f"**背驰状态**: {divergence['description']}\n")
            summary_parts.append(f"**笔数量**: {len(bi_list)}\n")
            summary_parts.append(f"**线段数量**: {len(segment_list)}\n")
            summary_parts.append(f"**中枢数量**: {len(zs_list)}\n")

            summary = "".join(summary_parts)

            logger.info(f"🌀 [缠论分析] 分析完成: 笔={len(bi_list)}, 段={len(segment_list)}, 中枢={len(zs_list)}, 买卖点={len(bs_list)}")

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

    def _get_kline_dataframe(self, ticker: str, start_date: str, end_date: str, market_info: dict):
        """获取K线数据的 DataFrame 格式"""
        try:
            if market_info['is_china']:
                from tradingagents.dataflows.data_source_manager import get_china_stock_kline
                df = get_china_stock_kline(ticker, start_date, end_date)
                if df is not None and len(df) > 0:
                    # 标准化列名
                    col_map = {'日期': 'date', '开盘': 'open', '收盘': 'close',
                               '最高': 'high', '最低': 'low', '成交量': 'vol'}
                    df = df.rename(columns=col_map)
                    return df
            elif market_info['is_us']:
                import yfinance as yf
                stock = yf.Ticker(ticker)
                df = stock.history(start=start_date, end=end_date)
                if df is not None and len(df) > 0:
                    df = df.reset_index()
                    df = df.rename(columns={'Date': 'date', 'Open': 'open', 'Close': 'close',
                                           'High': 'high', 'Low': 'low', 'Volume': 'vol'})
                    return df
            return None
        except Exception as e:
            logger.error(f"❌ [缠论分析] 获取K线数据失败: {e}")
            return None
```

- [ ] **Step 2: 验证工具方法可被导入**

运行：

```powershell
.\.venv\Scripts\python -c "from tradingagents.agents.utils.agent_utils import Toolkit; t = Toolkit.__dict__; print('get_chanlun_analysis' in t)"
```

预期：输出 `True`。

- [ ] **Step 3: 提交**

```powershell
git add tradingagents/agents/utils/agent_utils.py
git commit -m "feat(chanlun): add get_chanlun_analysis tool with czsc integration"
```

### Task 3: 实现缠论分析师节点

**Files:**
- Create: `tradingagents/agents/analysts/chanlun_analyst.py`
- Modify: `tradingagents/agents/__init__.py:8-48`

**Interfaces:**
- Consumes: `Toolkit.get_chanlun_analysis` 工具（Task 2 产出），`AgentState.chanlun_report`/`chanlun_data`/`chanlun_tool_call_count` 字段（Task 1 产出）。
- Produces: `create_chanlun_analyst(llm, toolkit)` 工厂函数，返回 `chanlun_analyst_node` 节点函数。被 `setup.py` 和 `__init__.py` 使用。

- [ ] **Step 1: 创建 chanlun_analyst.py**

创建 `tradingagents/agents/analysts/chanlun_analyst.py`，内容如下：

```python
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
import json
import traceback

from tradingagents.utils.logging_init import get_logger
from tradingagents.agents.utils.google_tool_handler import GoogleToolCallHandler
from tradingagents.agents.utils.instrument_utils import build_instrument_context

logger = get_logger("default")


def create_chanlun_analyst(llm, toolkit):
    """创建缠论分析师节点"""

    def chanlun_analyst_node(state):
        logger.info("🌀 [缠论分析师] ===== 节点开始 =====")

        tool_call_count = state.get("chanlun_tool_call_count", 0)
        max_tool_calls = 3

        current_date = state["trade_date"]
        ticker = state["company_of_interest"]

        logger.info(f"🌀 [缠论分析师] 股票: {ticker}, 日期: {current_date}, 工具调用: {tool_call_count}/{max_tool_calls}")

        from tradingagents.utils.stock_utils import StockUtils
        market_info = StockUtils.get_market_info(ticker)
        instrument_context = build_instrument_context(ticker)

        tools = [toolkit.get_chanlun_analysis]

        tool_names = []
        for tool in tools:
            if hasattr(tool, 'name'):
                tool_names.append(tool.name)
            elif hasattr(tool, '__name__'):
                tool_names.append(tool.__name__)

        prompt = ChatPromptTemplate.from_messages([
            ("system",
             "你是一位专业的缠论分析师，与其他分析师协作。\n"
             "\n"
             "📋 **分析对象：**\n"
             "- 股票代码：{ticker}\n"
             "- 所属市场：{market_name}\n"
             "- 分析日期：{current_date}\n"
             "- 标的约束：{instrument_context}\n"
             "\n"
             "🔧 **工具使用：**\n"
             "你可以使用以下工具：{tool_names}\n"
             "⚠️ 重要工作流程：\n"
             "1. 如果消息历史中没有工具结果，立即调用 get_chanlun_analysis 工具\n"
             "   - ticker: {ticker}\n"
             "   - start_date: {current_date}\n"
             "   - end_date: {current_date}\n"
             "2. 如果消息历史中已经有工具结果（ToolMessage），立即基于工具数据生成最终缠论分析报告\n"
             "3. 不要重复调用工具！一次工具调用就足够了！\n"
             "\n"
             "📝 **输出格式要求（必须严格遵守）：**\n"
             "\n"
             "## 🌀 缠论分析报告\n"
             "\n"
             "### 一、走势类型判断\n"
             "[基于缠论分析结果，判断当前走势类型：上涨趋势/下跌趋势/盘整]\n"
             "\n"
             "### 二、笔与线段分析\n"
             "[分析最近的笔和线段方向、力度，判断走势结构是否完整]\n"
             "\n"
             "### 三、中枢分析\n"
             "[分析当前中枢的价格区间、构成，以及价格相对于中枢的位置]\n"
             "\n"
             "### 四、买卖点分析\n"
             "[分析最新的买卖点类型（一买/二买/三买/一卖/二卖/三卖），给出交易信号解读]\n"
             "\n"
             "### 五、背驰检测\n"
             "[分析是否存在背驰信号，判断趋势是否可能反转]\n"
             "\n"
             "### 六、综合判断\n"
             "[综合以上分析，给出缠论视角的操作建议]\n"
             "\n"
             "请使用中文，基于工具返回的真实缠论数据进行分析。"),
            MessagesPlaceholder(variable_name="messages"),
        ])

        prompt = prompt.partial(tool_names=", ".join(tool_names))
        prompt = prompt.partial(current_date=current_date)
        prompt = prompt.partial(ticker=ticker)
        prompt = prompt.partial(market_name=market_info['market_name'])
        prompt = prompt.partial(instrument_context=instrument_context)

        chain = prompt | llm.bind_tools(tools)

        result = chain.invoke({"messages": state["messages"]})

        # 处理 Google 模型
        if GoogleToolCallHandler.is_google_model(llm):
            analysis_prompt_template = GoogleToolCallHandler.create_analysis_prompt(
                ticker=ticker,
                company_name=ticker,
                analyst_type="缠论分析",
                specific_requirements="重点关注笔、段、中枢、买卖点和背驰信号。"
            )
            report, messages = GoogleToolCallHandler.handle_google_tool_calls(
                result=result,
                llm=llm,
                tools=tools,
                state=state,
                analysis_prompt_template=analysis_prompt_template,
                analyst_name="缠论分析师"
            )
            return {
                "messages": [result],
                "chanlun_report": report,
                "chanlun_tool_call_count": tool_call_count + 1,
                "sender": "Chanlun Analyst",
            }

        # 非 Google 模型处理
        if len(result.tool_calls) == 0:
            report = result.content
            logger.info(f"🌀 [缠论分析师] 直接回复，长度: {len(report)}")
            return {
                "messages": [result],
                "chanlun_report": report,
                "chanlun_tool_call_count": tool_call_count + 1,
                "sender": "Chanlun Analyst",
            }

        # 有工具调用，执行工具
        try:
            from langchain_core.messages import ToolMessage, HumanMessage

            tool_messages = []
            chanlun_data = {}

            for tool_call in result.tool_calls:
                tool_name = tool_call.get('name')
                tool_args = tool_call.get('args', {})
                tool_id = tool_call.get('id')

                tool_result = None
                for tool in tools:
                    current_tool_name = getattr(tool, 'name', getattr(tool, '__name__', ''))
                    if current_tool_name == tool_name:
                        tool_result = tool.invoke(tool_args)
                        break

                if tool_result is None:
                    tool_result = f"未找到工具: {tool_name}"

                # 尝试从工具结果中提取 chart_data
                try:
                    result_dict = json.loads(tool_result)
                    if 'chart_data' in result_dict:
                        chanlun_data = result_dict['chart_data']
                except (json.JSONDecodeError, TypeError):
                    pass

                tool_message = ToolMessage(content=str(tool_result), tool_call_id=tool_id)
                tool_messages.append(tool_message)

            # 基于工具结果生成最终报告
            analysis_prompt = f"""现在请基于上述工具获取的缠论分析数据，生成详细的缠论分析报告。

**分析对象：**
- 股票代码：{ticker}
- 所属市场：{market_info['market_name']}

请按照以下格式输出报告：

## 🌀 缠论分析报告

### 一、走势类型判断
[基于走势类型判断当前市场状态]

### 二、笔与线段分析
[分析笔和线段的方向、力度和结构]

### 三、中枢分析
[分析中枢价格区间和价格位置]

### 四、买卖点分析
[分析买卖点类型和交易信号]

### 五、背驰检测
[分析背驰信号和趋势反转可能]

### 六、综合判断
[给出缠论视角的操作建议]

请使用中文，基于工具返回的真实数据进行分析。"""

            messages = state["messages"] + [result] + tool_messages + [HumanMessage(content=analysis_prompt)]
            final_result = llm.invoke(messages)
            report = final_result.content

            logger.info(f"🌀 [缠论分析师] 生成报告，长度: {len(report)}, 图表数据: {len(chanlun_data)} 项")

            return {
                "messages": [result] + tool_messages + [final_result],
                "chanlun_report": report,
                "chanlun_data": chanlun_data,
                "chanlun_tool_call_count": tool_call_count + 1,
                "sender": "Chanlun Analyst",
            }

        except Exception as e:
            logger.error(f"❌ [缠论分析师] 工具执行失败: {e}")
            traceback.print_exc()
            report = f"缠论分析师调用了工具但分析生成失败: {str(e)}"
            return {
                "messages": [result],
                "chanlun_report": report,
                "chanlun_tool_call_count": tool_call_count + 1,
                "sender": "Chanlun Analyst",
            }

    return chanlun_analyst_node
```

- [ ] **Step 2: 在 __init__.py 注册**

在 `tradingagents/agents/__init__.py` 的 `_EXPORTS` 字典中，在 `create_social_media_analyst` 行之后添加：

```python
    "create_chanlun_analyst": ("tradingagents.agents.analysts.chanlun_analyst", "create_chanlun_analyst"),
```

在 `__all__` 列表中，在 `create_social_media_analyst` 之后添加 `"create_chanlun_analyst"`。

- [ ] **Step 3: 验证导入**

运行：

```powershell
.\.venv\Scripts\python -c "from tradingagents.agents import create_chanlun_analyst; print('OK')"
```

预期：输出 `OK`。

- [ ] **Step 4: 提交**

```powershell
git add tradingagents/agents/analysts/chanlun_analyst.py tradingagents/agents/__init__.py
git commit -m "feat(chanlun): implement chanlun analyst node and register it"
```

### Task 4: 接入 LangGraph 工作流

**Files:**
- Modify: `tradingagents/graph/trading_graph.py:596-652`
- Modify: `tradingagents/graph/setup.py:8-22,65-66,85-152`
- Modify: `tradingagents/graph/conditional_logic.py`（添加 `should_continue_chanlun` 方法）

**Interfaces:**
- Consumes: `create_chanlun_analyst`（Task 3 产出），`AgentState.chanlun_*` 字段（Task 1 产出），`Toolkit.get_chanlun_analysis`（Task 2 产出）。
- Produces: LangGraph 工作流中可被 `selected_analysts=["chanlun"]` 选中的完整节点链。

- [ ] **Step 1: 在 trading_graph.py 添加 chanlun ToolNode**

在 `tradingagents/graph/trading_graph.py` 的 `_create_tool_nodes` 方法返回的字典中，在 `"fundamentals"` 条目之后添加：

```python
            "chanlun": ToolNode(
                [
                    self.toolkit.get_chanlun_analysis,
                ]
            ),
```

- [ ] **Step 2: 在 setup.py 添加 chanlun 分析师分支**

在 `tradingagents/graph/setup.py` 文件顶部的 import 中，在 `create_social_media_analyst` 之后添加：

```python
    create_chanlun_analyst,
```

在 `setup_graph` 方法中，在 `if "fundamentals" in selected_analysts:` 块之后添加：

```python
        if "chanlun" in selected_analysts:
            analyst_nodes["chanlun"] = create_chanlun_analyst(
                self.quick_thinking_llm, self.toolkit
            )
            delete_nodes["chanlun"] = create_msg_delete()
            tool_nodes["chanlun"] = self.tool_nodes["chanlun"]
```

- [ ] **Step 3: 在 conditional_logic.py 添加 should_continue_chanlun**

在 `tradingagents/graph/conditional_logic.py` 的 `ConditionalLogic` 类中，在 `should_continue_fundamentals` 方法之后添加：

```python
    def should_continue_chanlun(self, state: AgentState):
        """判断缠论分析是否应该继续"""
        from tradingagents.utils.logging_init import get_logger
        logger = get_logger("agents")

        messages = state["messages"]
        last_message = messages[-1]

        tool_call_count = state.get("chanlun_tool_call_count", 0)
        max_tool_calls = 3

        chanlun_report = state.get("chanlun_report", "")

        logger.info(f"🔀 [条件判断] should_continue_chanlun")
        logger.info(f"🔀 [条件判断] - 报告长度: {len(chanlun_report)}")
        logger.info(f"🔧 [死循环修复] - 工具调用次数: {tool_call_count}/{max_tool_calls}")

        if tool_call_count >= max_tool_calls:
            logger.warning(f"🔧 [死循环修复] 达到最大工具调用次数，强制结束: Msg Clear Chanlun")
            return "Msg Clear Chanlun"

        if chanlun_report and len(chanlun_report) > 100:
            logger.info(f"🔀 [条件判断] ✅ 报告已完成，返回: Msg Clear Chanlun")
            return "Msg Clear Chanlun"

        if hasattr(last_message, 'tool_calls') and last_message.tool_calls:
            logger.info(f"🔀 [条件判断] 🔧 检测到tool_calls，返回: tools_chanlun")
            return "tools_chanlun"

        logger.info(f"🔀 [条件判断] ✅ 无tool_calls，返回: Msg Clear Chanlun")
        return "Msg Clear Chanlun"
```

- [ ] **Step 4: 验证图构建**

运行：

```powershell
.\.venv\Scripts\python -c "from tradingagents.graph.conditional_logic import ConditionalLogic; c = ConditionalLogic(); print(hasattr(c, 'should_continue_chanlun'))"
```

预期：输出 `True`。

- [ ] **Step 5: 提交**

```powershell
git add tradingagents/graph/trading_graph.py tradingagents/graph/setup.py tradingagents/graph/conditional_logic.py
git commit -m "feat(chanlun): integrate chanlun analyst into LangGraph workflow"
```

### Task 5: 后端结果提取与 API 返回

**Files:**
- Modify: `app/services/simple_analysis_service.py:1504-1512,2377-2385`
- Modify: `app/routers/analysis.py:407-415`

**Interfaces:**
- Consumes: `AgentState.chanlun_report` 和 `AgentState.chanlun_data`（Task 1 产出）。
- Produces: API 返回结果中包含 `chanlun_report` 和 `chanlun_data`，供前端使用。

- [ ] **Step 1: 在 simple_analysis_service.py 添加 chanlun_report 到 report_fields**

在 `app/services/simple_analysis_service.py` 中找到第 1504 行附近的 `report_fields` 列表，在 `'fundamentals_report'` 之后添加 `'chanlun_report'`：

```python
                report_fields = [
                    'market_report',
                    'sentiment_report',
                    'news_report',
                    'fundamentals_report',
                    'chanlun_report',
                    'investment_plan',
                    'trader_investment_plan',
                    'final_trade_decision'
                ]
```

对第 2377 行附近的第二个 `report_fields` 列表做同样的修改。

- [ ] **Step 2: 在 simple_analysis_service.py 提取 chanlun_data**

在两个 `report_fields` 循环之后，各添加 chanlun_data 提取逻辑：

```python
                # 提取缠论图表数据
                chanlun_data = state.get('chanlun_data', {}) if isinstance(state, dict) else getattr(state, 'chanlun_data', {})
                if chanlun_data:
                    reports['chanlun_data'] = chanlun_data
                    logger.info(f"📊 [REPORTS] 提取缠论图表数据: {len(chanlun_data)} 项")
```

- [ ] **Step 3: 在 analysis.py 添加 chanlun_report 和 chanlun_data**

在 `app/routers/analysis.py` 第 407 行附近的 `report_fields` 列表中，在 `'fundamentals_report'` 之后添加 `'chanlun_report'`：

```python
                    report_fields = [
                        'market_report',
                        'sentiment_report',
                        'news_report',
                        'fundamentals_report',
                        'chanlun_report',
                        'investment_plan',
                        'trader_investment_plan',
                        'final_trade_decision'
                    ]
```

在该循环之后添加 chanlun_data 提取：

```python
                    # 提取缠论图表数据
                    chanlun_data = state.get('chanlun_data', {})
                    if chanlun_data:
                        reports['chanlun_data'] = chanlun_data
```

- [ ] **Step 4: 提交**

```powershell
git add app/services/simple_analysis_service.py app/routers/analysis.py
git commit -m "feat(chanlun): extract chanlun_report and chanlun_data in API results"
```

### Task 6: 前端分析师常量与报告标签

**Files:**
- Modify: `frontend/src/constants/analysts.ts:14-72`
- Modify: `frontend/src/views/Analysis/SingleAnalysis.vue:1256-1340`

**Interfaces:**
- Consumes: 后端返回的 `chanlun_report` 和 `chanlun_data`。
- Produces: 前端可选择"缠论分析师"，结果页展示缠论报告标签页。

- [ ] **Step 1: 在 analysts.ts 添加缠论分析师**

在 `frontend/src/constants/analysts.ts` 的 `ANALYSTS` 数组中，在 `news` 分析师之后（`social` 之前）添加：

```typescript
  {
    id: 'chanlun',
    name: '缠论分析师',
    description: '基于缠论分析笔、段、中枢和买卖点',
    icon: 'Histogram'
  },
```

在 `ANALYST_NAME_TO_ID_MAP` 中添加：

```typescript
  '缠论分析师': 'chanlun',
```

- [ ] **Step 2: 在 SingleAnalysis.vue 添加报告标签**

在 `frontend/src/views/Analysis/SingleAnalysis.vue` 的 `reportMappings` 数组中，在 `sentiment_report` 之前添加：

```typescript
    { key: 'chanlun_report', title: '🌀 缠论分析', category: '分析师团队' },
```

在 `getReportIcon` 的 `iconMap` 中添加：

```typescript
    '🌀 缠论分析': '🌀',
```

在 `getReportDescription` 的 `descMap` 中添加：

```typescript
    '🌀 缠论分析': '缠论笔/段/中枢/买卖点分析',
```

- [ ] **Step 3: 提交**

```powershell
git add frontend/src/constants/analysts.ts frontend/src/views/Analysis/SingleAnalysis.vue
git commit -m "feat(chanlun): add chanlun analyst to frontend constants and report tabs"
```

### Task 7: 前端 ECharts 缠论图表组件

**Files:**
- Modify: `frontend/src/views/Analysis/SingleAnalysis.vue`（在报告渲染区域添加图表组件）

**Interfaces:**
- Consumes: `analysisResults.chanlun_data`（包含 klines、bi_list、zs_list、bs_list 等）。
- Produces: 当 `chanlun_data` 存在时，渲染 ECharts K 线图叠加笔/中枢/买卖点标记。

- [ ] **Step 1: 在 SingleAnalysis.vue 添加缠论图表渲染**

在 `frontend/src/views/Analysis/SingleAnalysis.vue` 中，找到报告内容渲染区域（`report.content` 通过 `marked.parse` 渲染的位置）。在该区域之后添加缠论图表的条件渲染：

在 template 中，在报告内容的 `v-html` 之后添加：

```vue
                <!-- 缠论图表 -->
                <div v-if="report.title === '🌀 缠论分析' && analysisResults?.chanlun_data" class="chanlun-chart-container">
                  <h4 style="margin: 16px 0 8px;">📊 缠论结构图</h4>
                  <div ref="chanlunChartRef" style="width: 100%; height: 500px;"></div>
                </div>
```

- [ ] **Step 2: 添加 ECharts 初始化逻辑**

在 `<script setup lang="ts">` 部分，添加 ECharts 导入和图表渲染逻辑：

在 import 区域添加：

```typescript
import * as echarts from 'echarts'
```

在 `getAnalysisReports` 函数之后添加：

```typescript
const chanlunChartRef = ref<HTMLElement | null>(null)

const renderChanlunChart = (chartData: any) => {
  if (!chanlunChartRef.value || !chartData || !chartData.klines) return

  const chart = echarts.init(chanlunChartRef.value)

  const klines = chartData.klines || []
  const biList = chartData.bi_list || []
  const zsList = chartData.zs_list || []
  const bsList = chartData.bs_list || []

  const dates = klines.map((k: any) => k.date)
  const ohlc = klines.map((k: any) => [k.open, k.close, k.low, k.high])
  const volumes = klines.map((k: any) => k.vol)

  // 笔的连线数据
  const biLines: any[] = []
  biList.forEach((bi: any) => {
    const startIdx = dates.indexOf(bi.start_dt.split(' ')[0])
    const endIdx = dates.indexOf(bi.end_dt.split(' ')[0])
    if (startIdx >= 0 && endIdx >= 0) {
      biLines.push([
        { coord: [startIdx, bi.direction === 'up' ? bi.low : bi.high] },
        { coord: [endIdx, bi.direction === 'up' ? bi.high : bi.low] }
      ])
    }
  })

  // 中枢矩形标记
  const zsMarks: any[] = []
  zsList.forEach((zs: any) => {
    const startIdx = dates.indexOf(zs.start_dt.split(' ')[0])
    const endIdx = dates.indexOf(zs.end_dt.split(' ')[0])
    if (startIdx >= 0 && endIdx >= 0) {
      zsMarks.push({
        type: 'rect',
        x: startIdx,
        y: zs.zd,
        x2: endIdx,
        y2: zs.zg,
        style: { fill: 'rgba(100, 149, 237, 0.15)', stroke: 'rgba(100, 149, 237, 0.5)' }
      })
    }
  })

  // 买卖点散点
  const bsPoints: any[] = []
  bsList.forEach((bs: any) => {
    const idx = dates.indexOf(bs.dt.split(' ')[0])
    if (idx >= 0) {
      bsPoints.push({
        value: [idx, bs.price],
        itemStyle: { color: bs.type.includes('买') ? '#ff4d4f' : '#52c41a' },
        label: { show: true, formatter: bs.type, position: 'top' }
      })
    }
  })

  const option = {
    tooltip: { trigger: 'axis', axisPointer: { type: 'cross' } },
    legend: { data: ['K线', '成交量'] },
    grid: [
      { left: '10%', right: '5%', top: '5%', height: '55%' },
      { left: '10%', right: '5%', top: '68%', height: '20%' }
    ],
    xAxis: [
      { type: 'category', data: dates, scale: true, boundaryGap: false, axisLine: { onZero: false } },
      { type: 'category', gridIndex: 1, data: dates, scale: true, boundaryGap: false }
    ],
    yAxis: [
      { scale: true, splitArea: { show: true } },
      { gridIndex: 1, splitNumber: 2 }
    ],
    series: [
      {
        name: 'K线',
        type: 'candlestick',
        data: ohlc,
        itemStyle: {
          color: '#ef232a',
          color0: '#14b143',
          borderColor: '#ef232a',
          borderColor0: '#14b143'
        },
        markPoint: { data: bsPoints },
        markLine: { data: biLines, symbol: ['none', 'none'], lineStyle: { color: '#999', width: 1 } }
      },
      {
        name: '成交量',
        type: 'bar',
        xAxisIndex: 1,
        yAxisIndex: 1,
        data: volumes
      }
    ]
  }

  chart.setOption(option)
}

watch(() => analysisResults.value, (val) => {
  if (val?.chanlun_data) {
    nextTick(() => renderChanlunChart(val.chanlun_data))
  }
}, { deep: true })
```

确保在 import 区域已有 `import { ref, watch, nextTick } from 'vue'`（如已有则不重复添加）。

- [ ] **Step 3: 添加样式**

在 `<style scoped>` 区域添加：

```css
.chanlun-chart-container {
  margin-top: 16px;
  padding: 16px;
  background: #fafafa;
  border-radius: 8px;
  border: 1px solid #e8e8e8;
}
```

- [ ] **Step 4: 构建验证**

运行：

```powershell
cd frontend; npm run build
```

预期：构建成功。

- [ ] **Step 5: 提交**

```powershell
git add frontend/src/views/Analysis/SingleAnalysis.vue
git commit -m "feat(chanlun): add ECharts chanlun chart rendering in analysis results"
```
