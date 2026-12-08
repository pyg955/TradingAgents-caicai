# 缠论分析师模块设计

## 目标

在 CaiCaiAgents 的股票分析工作流中新增"缠论分析师"，接入开源 [czsc](https://github.com/zengbin93/czsc) 库，执行深度缠论分析（笔、线段、中枢、买卖点、背驰、多级别联分析、走势分类），产出 AI 解读报告与结构化图表数据，前端用 ECharts 渲染缠论图表。

## 架构

缠论分析师作为 LangGraph 工作流中的新节点，与市场分析师、基本面分析师同级，可被 `selected_analysts` 选中。分析师通过 `@tool` 工具调用 czsc，LLM 解读结果生成 Markdown 报告，结构化数据随 state 返回前端渲染图表。缠论报告可被后续研究员辩论和交易决策节点引用。

## czsc 集成方式

czsc 接收 K 线数据（open/high/low/close/vol），输出结构化的笔（bi）、线段（segment）、中枢（zhongshu）、买卖点（BS）列表。项目复用现有 `get_stock_market_data_unified` 获取 K 线，在 Toolkit 工具内转换为 czsc `RawBar` 格式并执行分析。

## 后端改动

### 新增文件

#### `tradingagents/agents/analysts/chanlun_analyst.py`

实现 `create_chanlun_analyst(llm, toolkit)`，结构参考 `market_analyst.py`：

- 工厂函数接收 `(llm, toolkit)`，返回 `chanlun_analyst_node`
- 节点函数从 `state` 读取 `company_of_interest`、`trade_date`、`messages`
- LLM 绑定 `get_chanlun_analysis` 工具
- 使用 `ChatPromptTemplate` 构造系统提示词，引导 LLM 调用工具并解读缠论结果
- 从工具返回的 JSON 中提取 `chart_data`，存入 `state["chanlun_data"]`
- LLM 基于 `summary` 生成 `chanlun_report`（Markdown）
- 返回 `{"messages": [result], "chanlun_report": report, "chanlun_data": chart_data, "chanlun_tool_call_count": count + 1, "sender": "Chanlun Analyst"}`

#### czsc 分析工具（在 `agent_utils.py` 的 Toolkit 类中新增）

新增 `@tool` 方法 `get_chanlun_analysis(self, ticker: str, start_date: str, end_date: str) -> str`：

1. 调用内部方法获取 K 线数据（复用 `get_stock_market_data_unified` 的数据获取逻辑）
2. 转换为 czsc `RawBar` 列表（按时间正序）
3. 创建 `CZSC` 对象，自动完成笔/段/中枢/买卖点分析
4. 执行深度分析：
   - 笔列表（bi_list）：方向、起止点、价格区间
   - 线段列表（segment_list）：方向、构成笔数
   - 中枢列表（zs_list）：价格区间、构成笔数
   - 买卖点列表（bs_list）：一买/二买/三买/一卖/二卖/三卖
   - 背驰检测：趋势背驰、盘整背驰
   - 走势分类：上涨/下跌/盘整
5. 返回 JSON 字符串：

```json
{
  "summary": "## 缠论分析摘要\n\n**走势类型**: 上涨趋势\n**当前中枢**: [10.50, 11.20]\n**最新买卖点**: 三买\n**背驰状态**: 无背驰\n...",
  "chart_data": {
    "klines": [{"date": "2026-07-01", "open": 10.0, "high": 10.5, "low": 9.8, "close": 10.3, "vol": 100000}, ...],
    "bi_list": [{"start_dt": "2026-07-01", "end_dt": "2026-07-05", "direction": "up", "high": 10.5, "low": 9.8}, ...],
    "segment_list": [{"start_dt": "...", "end_dt": "...", "direction": "up", "bi_count": 3}, ...],
    "zs_list": [{"start_dt": "...", "end_dt": "...", "zg": 11.0, "zd": 10.5, "zz": 10.75}, ...],
    "bs_list": [{"dt": "...", "type": "三买", "price": 10.8, "info": "突破中枢上沿"}],
    "divergence": {"detected": false, "type": null, "description": "无背驰信号"},
    "trend_type": "上涨趋势"
  }
}
```

### 修改文件

#### `tradingagents/agents/utils/agent_states.py`

在 `AgentState` 类中添加：

```python
chanlun_report: Annotated[str, "Report from the Chanlun Analyst"]
chanlun_tool_call_count: Annotated[int, "Tool call count for Chanlun Analyst"]
chanlun_data: Annotated[dict, "Structured czsc chart data for frontend rendering"]
```

#### `tradingagents/agents/__init__.py`

在 `_EXPORTS` 字典添加：

```python
"create_chanlun_analyst": ("tradingagents.agents.analysts.chanlun_analyst", "create_chanlun_analyst"),
```

在 `__all__` 列表添加 `"create_chanlun_analyst"`。

#### `tradingagents/graph/trading_graph.py`

在 `_create_tool_nodes()` 方法中添加 `"chanlun"` 映射，绑定 `get_chanlun_analysis` 工具到 ToolNode。

#### `tradingagents/graph/setup.py`

在 `setup_graph()` 中添加 `if "chanlun" in selected_analysts:` 分支，创建 `create_chanlun_analyst` 节点和对应的 `create_msg_delete`、`tool_nodes["chanlun"]`。在文件顶部 import `create_chanlun_analyst`。

#### `tradingagents/graph/conditional_logic.py`

添加 `should_continue_chanlun(self, state: AgentState)` 方法，逻辑与 `should_continue_market` 一致，返回 `"tools_chanlun"` 或 `"Msg Clear Chanlun"`。

#### `app/services/simple_analysis_service.py`

- 在 `report_fields` 列表（约第 1504 行）添加 `'chanlun_report'`
- 在结果提取逻辑中添加 `chanlun_data` 的提取（从 state 获取并存入结果）

#### `app/routers/analysis.py`

在 `get_task_result` 的 `report_fields`（约第 407 行）添加 `'chanlun_report'`，并在返回结构中包含 `chanlun_data`。

#### `requirements.txt` 和 `pyproject.toml`

添加 `czsc>=0.9.0` 依赖。

## 前端改动

### `frontend/src/constants/analysts.ts`

在 `ANALYSTS` 数组添加：

```typescript
{ id: 'chanlun', name: '缠论分析师', description: '基于缠论分析笔、段、中枢和买卖点', icon: 'Histogram' }
```

在 `ANALYST_NAME_TO_ID_MAP` 添加 `'缠论分析师': 'chanlun'`。

### `frontend/src/views/Analysis/SingleAnalysis.vue`

1. 在 `reportMappings` 数组添加：

```typescript
{ key: 'chanlun_report', title: '🌀 缠论分析', category: '分析师团队' }
```

2. 在 `getReportIcon`/`getReportName`/`getReportDescription` 中补充 `chanlun_report` 映射。

3. 新增缠论图表渲染区域：当 `analysisResults.chanlun_data` 存在时，使用 ECharts 渲染 K 线图并叠加笔/段/中枢/买卖点标记：
   - K 线：标准 candlestick series
   - 笔：用直线段连接起止点，上涨红色/下跌绿色
   - 中枢：用矩形标记价格区间
   - 买卖点：用散点标记，标注类型（一买/二买/三买等）

## 数据流

```
用户选择"缠论分析师" → POST /api/analysis/single
→ setup_graph 创建 chanlun 节点
→ chanlun_analyst_node:
    → LLM 调用 get_chanlun_analysis 工具
    → 工具: 获取K线 → czsc深度分析 → 返回 {summary, chart_data}
    → LLM 解读 summary → 生成 chanlun_report (Markdown)
    → 节点提取 chart_data → 存入 state["chanlun_data"]
→ simple_analysis_service 提取 chanlun_report + chanlun_data
→ 前端:
    → chanlun_report 渲染为 Markdown 文本
    → chanlun_data 渲染为 ECharts 缠论图表
```

## 错误处理

- czsc 未安装时，工具返回错误提示字符串，LLM 据此生成"缠论分析暂不可用"的报告
- K 线数据获取失败时（AKShare 等数据源不可用），工具返回错误信息，分析师节点正常结束不阻塞后续流程
- czsc 分析结果为空（如 K 线数量不足）时，工具返回"数据不足以进行缠论分析"提示
- `chanlun_data` 为空或 None 时，前端不渲染图表区域，仅显示文字报告

## 不在范围内

- 不修改其他分析师的现有逻辑
- 不修改 LangGraph 的整体拓扑结构（仅新增节点）
- 不新增独立的 API 端点（复用现有 `/api/analysis/single`）
- 不实现前端图表的交互编辑功能（仅展示）
