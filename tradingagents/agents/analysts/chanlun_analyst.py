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
