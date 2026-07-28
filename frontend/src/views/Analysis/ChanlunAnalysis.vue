<template>
  <div class="chanlun-analysis">
    <div class="page-header">
      <h1 class="page-title">
        <el-icon><Histogram /></el-icon>
        缠论分析
      </h1>
    </div>

    <el-card class="input-card" shadow="never">
      <el-form :inline="true" @submit.prevent>
        <el-form-item label="股票代码">
          <el-input v-model="ticker" placeholder="如 000001、603083" style="width: 160px" @keyup.enter="runAnalysis" />
        </el-form-item>
        <el-form-item label="日期范围">
          <el-date-picker
            v-model="dateRange"
            type="daterange"
            format="YYYY-MM-DD"
            value-format="YYYY-MM-DD"
            start-placeholder="开始日期"
            end-placeholder="结束日期"
            style="width: 280px"
          />
        </el-form-item>
        <el-form-item label="快速选择">
          <el-button-group>
            <el-button size="small" @click="setQuickRange(1)">1月</el-button>
            <el-button size="small" @click="setQuickRange(3)">3月</el-button>
            <el-button size="small" @click="setQuickRange(6)">半年</el-button>
            <el-button size="small" @click="setQuickRange(12)">1年</el-button>
            <el-button size="small" @click="setQuickRange(24)">2年</el-button>
          </el-button-group>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="runAnalysis" :loading="loading">分析</el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <div v-if="loading" class="loading-area">
      <el-skeleton :rows="6" animated />
    </div>

    <div v-if="error" class="error-area">
      <el-alert :title="error" type="error" show-icon :closable="false" />
    </div>

    <div v-if="result && !loading" class="result-area">
      <!-- 摘要 -->
      <el-card class="summary-card" shadow="never">
        <template #header>
          <span>📋 分析摘要</span>
          <el-tag v-if="result.chart_data?.freq_label" size="small" style="margin-left: 8px">{{ result.chart_data.freq_label }}</el-tag>
        </template>
        <div class="summary-content" v-html="renderMarkdown(result.summary)" />
      </el-card>

      <!-- 关键指标 -->
      <el-row v-if="result.chart_data" :gutter="16" style="margin-top: 16px">
        <el-col :span="4">
          <el-card shadow="never">
            <div class="metric">
              <div class="metric-value">{{ result.chart_data.trend_type || '-' }}</div>
              <div class="metric-label">走势类型</div>
            </div>
          </el-card>
        </el-col>
        <el-col :span="4">
          <el-card shadow="never">
            <div class="metric">
              <div class="metric-value">{{ result.chart_data.bi_list?.length || 0 }}</div>
              <div class="metric-label">笔数量</div>
            </div>
          </el-card>
        </el-col>
        <el-col :span="4">
          <el-card shadow="never">
            <div class="metric">
              <div class="metric-value">{{ result.chart_data.fx_list?.length || 0 }}</div>
              <div class="metric-label">分型数量</div>
            </div>
          </el-card>
        </el-col>
        <el-col :span="4">
          <el-card shadow="never">
            <div class="metric">
              <div class="metric-value">{{ result.chart_data.zs_list?.length || 0 }}</div>
              <div class="metric-label">中枢数量</div>
            </div>
          </el-card>
        </el-col>
        <el-col :span="4">
          <el-card shadow="never">
            <div class="metric">
              <div class="metric-value" :style="{ color: result.chart_data.active_signals?.length ? '#e6a23c' : '#909399' }">
                {{ result.chart_data.active_signals?.length || 0 }}
              </div>
              <div class="metric-label">活跃信号</div>
            </div>
          </el-card>
        </el-col>
        <el-col :span="4">
          <el-card shadow="never">
            <div class="metric">
              <div class="metric-value" :style="{ color: result.chart_data.divergence?.detected ? '#f56c6c' : '#67c23a' }">
                {{ result.chart_data.divergence?.detected ? '有背驰' : '无背驰' }}
              </div>
              <div class="metric-label">背驰状态</div>
            </div>
          </el-card>
        </el-col>
      </el-row>

      <!-- 图表（K线 + 成交量 + MACD） -->
      <el-card v-if="result.chart_data && result.chart_data.klines" class="chart-card" shadow="never" style="margin-top: 16px">
        <template #header>
          <div class="chart-header">
            <div class="chart-title">
              <span>📊 缠论结构图</span>
              <el-tag v-if="result.chart_data?.freq_label" size="small" type="info" style="margin-left: 8px">{{ result.chart_data.freq_label }}</el-tag>
              <el-tooltip v-if="dataRangeHint" :content="dataRangeHint" placement="top">
                <el-tag size="small" type="warning" style="margin-left: 8px">数据范围: {{ result.chart_data.actual_start_date }} ~ {{ result.chart_data.actual_end_date }}</el-tag>
              </el-tooltip>
              <el-popover placement="bottom" :width="280" trigger="click">
                <template #reference>
                  <el-button size="small" :type="selectedSignalCategories.length > 0 ? 'primary' : 'default'" style="margin-left: 8px">
                    信号标记{{ selectedSignalCategories.length > 0 ? `（${selectedSignalCategories.length}类）` : '' }}
                  </el-button>
                </template>
                <div style="display: flex; flex-direction: column; gap: 8px">
                  <div style="font-weight: 600; font-size: 13px">选择要显示的信号类别</div>
                  <el-checkbox-group v-model="selectedSignalCategories" @change="onSignalCategoryChange">
                    <div v-for="cat in signalCategoryOptions" :key="cat.value" style="margin: 4px 0">
                      <el-checkbox :label="cat.value">{{ cat.label }}</el-checkbox>
                    </div>
                  </el-checkbox-group>
                  <div style="display: flex; justify-content: space-between; margin-top: 4px">
                    <el-button size="small" link @click="selectedSignalCategories = signalCategoryOptions.map(c => c.value); onSignalCategoryChange()">全选</el-button>
                    <el-button size="small" link @click="selectedSignalCategories = []; onSignalCategoryChange()">全不选</el-button>
                  </div>
                  <div style="font-size: 11px; color: var(--el-text-color-secondary); margin-top: 4px">
                    同一点位多个信号将合并显示，悬停查看详情
                  </div>
                </div>
              </el-popover>
            </div>
            <el-tabs v-model="freq" class="freq-tabs" @tab-change="onFreqChange">
              <el-tab-pane v-for="opt in freqOptions" :key="opt.value" :label="opt.label" :name="opt.value" />
            </el-tabs>
          </div>
        </template>
        <div ref="chartRef" style="width: 100%; height: 780px;" />
      </el-card>

      <!-- 信号分析 -->
      <el-card v-if="result.chart_data?.signals?.length" class="signal-card" shadow="never" style="margin-top: 16px">
        <template #header><span>🔔 信号分析（{{ result.chart_data.signals.length }} 个，扫描最近 20 根 K 线）</span></template>
        <el-table :data="result.chart_data.signals" size="small" :row-class-name="signalRowClass">
          <el-table-column prop="name" width="140">
            <template #header>
              <span>信号名称</span>
              <el-tooltip content="基于 CZSC 信号函数库的缠论买卖点、笔形态、背驰等信号类别名称" placement="top">
                <el-icon style="margin-left: 4px; cursor: help; font-size: 14px; vertical-align: middle;"><QuestionFilled /></el-icon>
              </el-tooltip>
            </template>
          </el-table-column>
          <el-table-column prop="value" show-overflow-tooltip min-width="200">
            <template #header>
              <span>当前信号值</span>
              <el-tooltip content="最新一根 K 线上该信号的原始状态值；值为「其他」或以 _0 结尾表示当前未触发" placement="top">
                <el-icon style="margin-left: 4px; cursor: help; font-size: 14px; vertical-align: middle;"><QuestionFilled /></el-icon>
              </el-tooltip>
            </template>
          </el-table-column>
          <el-table-column label="当前状态" width="90">
            <template #default="{ row }">
              <el-tag :type="row.active ? 'danger' : 'info'" size="small">{{ row.active ? '活跃' : '默认' }}</el-tag>
            </template>
          </el-table-column>
          <el-table-column label="最近触发" min-width="220">
            <template #default="{ row }">
              <span v-if="row.recent_active_di">
                <el-tag type="warning" size="small">{{ row.recent_active_di }}日前</el-tag>
                <span style="margin-left: 6px; color: var(--el-text-color-secondary); font-size: 12px">{{ row.recent_active_value }}</span>
              </span>
              <span v-else style="color: var(--el-text-color-placeholder); font-size: 12px">20日内未触发</span>
            </template>
          </el-table-column>
        </el-table>
      </el-card>

      <!-- 笔详情 -->
      <el-card v-if="result.chart_data?.bi_list?.length" class="bi-card" shadow="never" style="margin-top: 16px">
        <template #header><span>📝 笔详情（{{ result.chart_data.bi_list.length }} 笔）</span></template>
        <el-table :data="result.chart_data.bi_list" size="small" stripe>
          <el-table-column label="方向" width="60">
            <template #default="{ row }">
              <span :style="{ color: row.direction === 'up' ? '#f56c6c' : '#67c23a' }">{{ row.direction === 'up' ? '↑' : '↓' }}</span>
            </template>
          </el-table-column>
          <el-table-column prop="start_dt" label="起点" width="110">
            <template #default="{ row }">{{ row.start_dt.split(' ')[0] }}</template>
          </el-table-column>
          <el-table-column prop="end_dt" label="终点" width="110">
            <template #default="{ row }">{{ row.end_dt.split(' ')[0] }}</template>
          </el-table-column>
          <el-table-column prop="high" label="最高" width="80">
            <template #default="{ row }">{{ row.high.toFixed(2) }}</template>
          </el-table-column>
          <el-table-column prop="low" label="最低" width="80">
            <template #default="{ row }">{{ row.low.toFixed(2) }}</template>
          </el-table-column>
          <el-table-column prop="power" label="力度" width="70">
            <template #default="{ row }">{{ row.power.toFixed(2) }}</template>
          </el-table-column>
          <el-table-column prop="change" label="涨跌幅" width="80">
            <template #default="{ row }">
              <span :style="{ color: row.change >= 0 ? '#f56c6c' : '#67c23a' }">{{ (row.change * 100).toFixed(2) }}%</span>
            </template>
          </el-table-column>
          <el-table-column prop="angle" label="角度" width="70">
            <template #default="{ row }">{{ row.angle.toFixed(1) }}°</template>
          </el-table-column>
          <el-table-column prop="slope" label="斜率" width="80">
            <template #default="{ row }">{{ row.slope.toFixed(4) }}</template>
          </el-table-column>
          <el-table-column prop="length" label="K线数" width="70" />
        </el-table>
      </el-card>

      <!-- 中枢详情 -->
      <el-card v-if="result.chart_data?.zs_list?.length" class="zs-card" shadow="never" style="margin-top: 16px">
        <template #header><span>🎯 中枢详情（{{ result.chart_data.zs_list.length }} 个）</span></template>
        <el-table :data="result.chart_data.zs_list" size="small" stripe>
          <el-table-column prop="start_dt" label="起始" width="110">
            <template #default="{ row }">{{ row.start_dt.split(' ')[0] }}</template>
          </el-table-column>
          <el-table-column prop="end_dt" label="结束" width="110">
            <template #default="{ row }">{{ row.end_dt.split(' ')[0] }}</template>
          </el-table-column>
          <el-table-column prop="zd" label="下沿(ZD)" width="90">
            <template #default="{ row }">{{ row.zd.toFixed(2) }}</template>
          </el-table-column>
          <el-table-column prop="zg" label="上沿(ZG)" width="90">
            <template #default="{ row }">{{ row.zg.toFixed(2) }}</template>
          </el-table-column>
          <el-table-column prop="zz" label="中轴(ZZ)" width="90">
            <template #default="{ row }">{{ row.zz.toFixed(2) }}</template>
          </el-table-column>
          <el-table-column prop="dd" label="最低(DD)" width="90">
            <template #default="{ row }">{{ row.dd.toFixed(2) }}</template>
          </el-table-column>
          <el-table-column prop="gg" label="最高(GG)" width="90">
            <template #default="{ row }">{{ row.gg.toFixed(2) }}</template>
          </el-table-column>
          <el-table-column prop="sdir" label="起始方向" width="90" />
          <el-table-column prop="edir" label="结束方向" width="90" />
          <el-table-column label="有效" width="60">
            <template #default="{ row }">
              <el-tag :type="row.is_valid ? 'success' : 'warning'" size="small">{{ row.is_valid ? '是' : '否' }}</el-tag>
            </template>
          </el-table-column>
        </el-table>
      </el-card>
    </div>

    <div v-if="!result && !loading && !error" class="empty-area">
      <el-empty description="输入股票代码开始缠论分析" />
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, nextTick, onUnmounted } from 'vue'
import { ElMessage } from 'element-plus'
import { Histogram, QuestionFilled } from '@element-plus/icons-vue'
import * as echarts from 'echarts'
import { analysisApi } from '@/api/analysis'
import { marked } from 'marked'

const ticker = ref('')
const freq = ref('D')
const dateRange = ref<[string, string] | null>(null)
const loading = ref(false)
const error = ref('')
const result = ref<{ summary: string; chart_data: any } | null>(null)
const chartRef = ref<HTMLElement | null>(null)

// 多周期数据缓存：freq -> 完整 body（含 summary + chart_data），避免切 Tab 时重新请求
const freqCache = ref<Map<string, any>>(new Map())
// 预加载的周期列表（日/周/月），分钟级 K 线不预加载（数据源不可用）
const preloadFreqs = ['D', 'W', 'M']

// 信号分类定义：value 与后端 signals[].name 的关键字匹配
const signalCategoryOptions = [
  { value: 'buy_sell', label: '买卖点（一买/一卖/二买卖/三买）' },
  { value: 'bi_status', label: '笔与走势状态（笔结束/状态/基础/趋势）' },
  { value: 'bi_pattern', label: '笔形态（三笔/五笔/七笔/九笔）' },
  { value: 'divergence', label: '背驰（力度/MACD/BOLL）' },
]
// 默认显示买卖点和背驰
const selectedSignalCategories = ref<string[]>(['buy_sell', 'divergence'])

// 判断信号属于哪个类别
const getSignalCategory = (sigName: string): string | null => {
  if (sigName.includes('买') || sigName.includes('卖')) return 'buy_sell'
  if (sigName.includes('背驰')) return 'divergence'
  if (sigName.includes('三笔') || sigName.includes('五笔') || sigName.includes('七笔') || sigName.includes('九笔')) return 'bi_pattern'
  if (sigName.includes('笔')) return 'bi_status'
  return null
}

// 类别颜色优先级（数字越小优先级越高，决定聚合标记颜色）
const categoryPriority: Record<string, number> = {
  divergence: 0,
  buy_sell: 1,
  bi_pattern: 2,
  bi_status: 3,
}
const categoryColor: Record<string, string> = {
  divergence: '#9c27b0',   // 紫色
  buy_sell: '#f56c6c',     // 红色
  bi_pattern: '#e6a23c',   // 橙色
  bi_status: '#409eff',    // 蓝色
}

// 信号选择变化时重新渲染
const onSignalCategoryChange = () => {
  if (result.value?.chart_data) {
    renderChart(result.value.chart_data)
  }
}

const freqOptions = [
  { label: '日K', value: 'D' },
  { label: '周K', value: 'W' },
  { label: '月K', value: 'M' },
  { label: '60分钟', value: 'F60' },
  { label: '30分钟', value: 'F30' },
  { label: '15分钟', value: 'F15' },
  { label: '5分钟', value: 'F5' },
]

const renderMarkdown = (md: string) => marked.parse(md || '')

const signalRowClass = ({ row }: { row: any }) => row.active ? 'signal-active-row' : ''

// 实际数据范围与用户选择范围不一致时的提示
const dataRangeHint = computed(() => {
  const cd = result.value?.chart_data
  if (!cd || !cd.actual_start_date || !dateRange.value) return ''
  const userStart = dateRange.value[0]
  const userEnd = dateRange.value[1]
  if (cd.actual_start_date > userStart || cd.actual_end_date < userEnd) {
    return `用户选择范围: ${userStart} ~ ${userEnd}\n实际数据范围: ${cd.actual_start_date} ~ ${cd.actual_end_date}\n（数据源仅能提供上述范围内的数据，已尝试用 BaoStock 补全）`
  }
  return ''
})

const runAnalysis = async () => {
  if (!ticker.value.trim()) {
    ElMessage.warning('请输入股票代码')
    return
  }
  if (!dateRange.value) {
    ElMessage.warning('请选择分析日期范围')
    return
  }
  // 清空缓存，开始新的分析
  freqCache.value.clear()
  await fetchAnalysis(true)
}

// 切换 K 线周期：命中缓存直接渲染，否则按需加载
const onFreqChange = async (newFreq: string) => {
  if (!ticker.value.trim() || !dateRange.value) return
  // 命中缓存：直接渲染，不重新请求（保留摘要）
  const cached = freqCache.value.get(newFreq)
  if (cached) {
    freq.value = newFreq
    result.value = cached  // cached 是完整 body（含 summary + chart_data）
    await nextTick()
    renderChart(cached.chart_data)
    return
  }
  // 未命中缓存（如分钟级 K 线）：按需加载
  freq.value = newFreq
  await fetchAnalysis(false)
}

// 快速选择时间范围（months 月前至今日）
const setQuickRange = (months: number) => {
  const end = new Date()
  const start = new Date()
  start.setMonth(start.getMonth() - months)
  const fmt = (d: Date) => {
    const y = d.getFullYear()
    const m = String(d.getMonth() + 1).padStart(2, '0')
    const day = String(d.getDate()).padStart(2, '0')
    return `${y}-${m}-${day}`
  }
  dateRange.value = [fmt(start), fmt(end)]
}

const fetchAnalysis = async (preloadAll: boolean) => {
  loading.value = true
  error.value = ''
  result.value = null

  try {
    if (preloadAll) {
      // 并行预加载 日/周/月 三个周期
      ElMessage.info('正在并行加载日/周/月数据...')
      const results = await Promise.allSettled(
        preloadFreqs.map(f =>
          analysisApi.chanlunAnalysis(ticker.value.trim(), dateRange.value![0], dateRange.value![1], f)
        )
      )
      let firstSuccess: any = null
      results.forEach((r, i) => {
        if (r.status === 'fulfilled') {
          const body = (r.value as any)?.data?.data || (r.value as any)?.data || {}
          if (body.chart_data) {
            // 缓存完整 body（含 summary + chart_data），修复切 Tab 后摘要消失
            freqCache.value.set(preloadFreqs[i], body)
            if (!firstSuccess) firstSuccess = body
          }
        }
      })
      if (firstSuccess) {
        result.value = firstSuccess
        loading.value = false
        await nextTick()
        renderChart(firstSuccess.chart_data)
      } else {
        error.value = '所有周期分析结果均为空'
      }
    } else {
      // 单周期按需加载（用于分钟级 K 线）
      const res = await analysisApi.chanlunAnalysis(ticker.value.trim(), dateRange.value![0], dateRange.value![1], freq.value)
      const body = (res as any)?.data?.data || (res as any)?.data || {}
      if (body.summary || body.chart_data) {
        result.value = body
        if (body.chart_data) freqCache.value.set(freq.value, body)
        loading.value = false
        await nextTick()
        renderChart(body.chart_data)
      } else {
        error.value = '分析结果为空'
      }
    }
  } catch (e: any) {
    error.value = e?.message || '分析失败，请检查股票代码或网络连接'
  } finally {
    loading.value = false
  }
}

let chartInstance: echarts.ECharts | null = null

onUnmounted(() => {
  chartInstance?.dispose()
  chartInstance = null
})

const renderChart = (chartData: any) => {
  if (!chartRef.value || !chartData || !chartData.klines) return

  chartInstance?.dispose()
  chartInstance = echarts.init(chartRef.value)
  const klines = chartData.klines || []
  const biList = chartData.bi_list || []
  const zsList = chartData.zs_list || []
  const fxList = chartData.fx_list || []
  const macdData = chartData.macd || []

  const dates = klines.map((k: any) => String(k.date).split(' ')[0])
  const ohlc = klines.map((k: any) => [k.open, k.close, k.low, k.high])
  const volumes = klines.map((k: any, i: number) => ({
    value: k.vol,
    itemStyle: { color: k.close >= k.open ? '#ef232a' : '#14b143' }
  }))

  // 笔的标记线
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

  // 中枢区域（用 markArea 绘制半透明矩形）
  const zsAreas: any[] = zsList.map((zs: any) => {
    const startIdx = dates.indexOf(zs.start_dt.split(' ')[0])
    const endIdx = dates.indexOf(zs.end_dt.split(' ')[0])
    if (startIdx >= 0 && endIdx >= 0) {
      return [
        { xAxis: startIdx, yAxis: zs.zd },
        { xAxis: endIdx, yAxis: zs.zg }
      ]
    }
    return null
  }).filter(Boolean)

  // 分型标记点
  const fxPoints: any[] = []
  fxList.forEach((fx: any) => {
    const idx = dates.indexOf(fx.dt.split(' ')[0])
    if (idx >= 0) {
      fxPoints.push({
        value: [idx, fx.mark === 'top' ? fx.high : fx.low],
        itemStyle: { color: fx.mark === 'top' ? '#ff4d4f' : '#52c41a' },
        symbol: fx.mark === 'top' ? 'triangle' : 'pin',
        symbolSize: 8,
      })
    }
  })

  // MACD 数据
  const difData = macdData.map((m: any) => m.dif)
  const deaData = macdData.map((m: any) => m.dea)
  const macdBars = macdData.map((m: any) => ({
    value: m.macd,
    itemStyle: { color: m.macd >= 0 ? '#ef232a' : '#14b143' }
  }))

  // 信号触发点标记：按所选类别筛选 + 同点聚合
  const signalMarkPoints: any[] = []
  const divergenceMarkLines: any[] = []
  if (selectedSignalCategories.value.length > 0) {
    // 1) 按日期聚合所选类别的信号
    const signals = chartData.signals || []
    const byDate: Map<string, any[]> = new Map()  // date -> signals[]
    signals.forEach((sig: any) => {
      const triggerDate = sig.trigger_date
      if (!triggerDate) return
      const dateKey = triggerDate.split(' ')[0]
      const cat = getSignalCategory(sig.name)
      if (!cat || !selectedSignalCategories.value.includes(cat)) return
      if (!byDate.has(dateKey)) byDate.set(dateKey, [])
      byDate.get(dateKey)!.push(sig)
    })

    // 2) 每个日期生成一个聚合标记
    byDate.forEach((sigs: any[], dateKey: string) => {
      const idx = dates.indexOf(dateKey)
      if (idx < 0) return
      const k = klines[idx]
      // 决定颜色：按优先级最高的类别
      const cats = sigs.map(s => getSignalCategory(s.name)).filter(Boolean) as string[]
      const topCat = cats.sort((a, b) => (categoryPriority[a] ?? 99) - (categoryPriority[b] ?? 99))[0]
      const color = categoryColor[topCat] || '#909399'
      // 决定位置：若包含买卖点且不含背驰，按方向放置；否则放在高点上方
      const hasSell = sigs.some(s => s.name.includes('卖'))
      const hasBuy = sigs.some(s => s.name.includes('买'))
      const hasDiv = sigs.some(s => s.name.includes('背驰'))
      // 同时有买和卖 → 中性紫色（避免错误暗示方向）
      const finalColor = (hasBuy && hasSell && !hasDiv) ? '#9c27b0' : color
      const placeAbove = hasDiv || hasSell || !hasBuy
      const y = placeAbove ? k.high * 1.02 : k.low * 0.98
      const labelText = sigs.length === 1 ? sigs[0].name : `信号 ×${sigs.length}`
      // tooltip 详情
      const tooltipLines = sigs.map(s => `${s.name}: ${s.recent_active_value || s.value}`).join('\n')
      signalMarkPoints.push({
        name: labelText,
        coord: [idx, y],
        value: labelText,
        itemStyle: { color: finalColor },
        symbol: 'circle',
        symbolSize: sigs.length === 1 ? 10 : 14,
        label: {
          show: true,
          formatter: labelText,
          position: placeAbove ? 'top' : 'bottom',
          fontSize: 10,
          color: finalColor,
          fontWeight: 'bold',
        },
        // ECharts markPoint 不直接支持自定义 tooltip，但可以通过 formatter 触发
        // 这里通过 name 携带详情，配合 tooltip formatter 显示
        _detail: tooltipLines,
        _date: dateKey,
      })
    })

    // 3) 背驰段连线（力度背驰的两笔用红色虚线连接）
    const divergence = chartData.divergence
    if (selectedSignalCategories.value.includes('divergence')
        && divergence?.detected && divergence.bi_indices?.length === 2) {
      const [prevIdx, lastIdx] = divergence.bi_indices
      const prevBi = biList[prevIdx]
      const lastBi = biList[lastIdx]
      if (prevBi && lastBi) {
        const prevStartIdx = dates.indexOf(prevBi.start_dt.split(' ')[0])
        const lastEndIdx = dates.indexOf(lastBi.end_dt.split(' ')[0])
        if (prevStartIdx >= 0 && lastEndIdx >= 0) {
          divergenceMarkLines.push([
            { coord: [prevStartIdx, prevBi.direction === 'up' ? prevBi.low : prevBi.high], symbol: 'none' },
            {
              coord: [lastEndIdx, lastBi.direction === 'up' ? lastBi.high : lastBi.low],
              symbol: 'arrow',
              label: {
                show: true,
                formatter: '背驰',
                position: 'insideEndTop',
                color: '#f56c6c',
                fontSize: 11,
                fontWeight: 'bold'
              },
              lineStyle: { color: '#f56c6c', width: 2, type: 'dashed' }
            }
          ])
        }
      }
    }
  }

  // 用于 tooltip formatter 访问的标记详情索引：dateKey -> detail text
  const markerDetailByDate: Record<string, string> = {}
  signalMarkPoints.forEach(p => {
    if (p._date && p._detail) markerDetailByDate[p._date] = p._detail
  })

  chartInstance.setOption({
    tooltip: {
      trigger: 'axis',
      axisPointer: { type: 'cross' },
      formatter: (params: any) => {
        // params 是数组（axis trigger）
        if (!Array.isArray(params) || params.length === 0) return ''
        const idx = params[0].dataIndex
        const dateKey = dates[idx]
        let html = `<div style="font-weight:600">${dateKey}</div>`
        params.forEach(p => {
          if (p.seriesType === 'candlestick') {
            const k = klines[p.dataIndex]
            html += `<div style="color:${p.color}">K线: 开${k.open} 高${k.high} 低${k.low} 收${k.close}</div>`
          } else if (p.seriesName === 'MACD' && p.value != null) {
            html += `<div style="color:${p.color}">MACD: ${p.value.toFixed(3)}</div>`
          } else if (p.seriesName === 'DIF' && p.value != null) {
            html += `<div style="color:${p.color}">DIF: ${p.value.toFixed(3)}</div>`
          } else if (p.seriesName === 'DEA' && p.value != null) {
            html += `<div style="color:${p.color}">DEA: ${p.value.toFixed(3)}</div>`
          } else if (p.seriesName === '成交量' && p.value != null) {
            html += `<div style="color:${p.color}">成交量: ${p.value}</div>`
          }
        })
        // 附加该日期的信号标记详情
        if (markerDetailByDate[dateKey]) {
          html += '<div style="margin-top:4px;padding-top:4px;border-top:1px solid #eee;color:#9c27b0;font-weight:600">📌 信号触发</div>'
          html += `<pre style="margin:4px 0 0 0;font-size:11px;white-space:pre-wrap;color:#606266">${markerDetailByDate[dateKey]}</pre>`
        }
        return html
      }
    },
    legend: { data: ['K线', '成交量', 'DIF', 'DEA', 'MACD'] },
    axisPointer: { link: [{ xAxisIndex: 'all' }] },
    // 同花顺式缩放：inside 支持滚轮缩放和拖拽，slider 提供视觉滚动条
    dataZoom: [
      {
        type: 'inside',
        xAxisIndex: [0, 1, 2],
        start: 60,
        end: 100,
        zoomOnMouseWheel: true,
        moveOnMouseWheel: false,
        moveOnMouseMove: true,
        preventDefaultMouseMove: false,
      },
      {
        type: 'slider',
        xAxisIndex: [0, 1, 2],
        start: 60,
        end: 100,
        height: 20,
        bottom: 8,
        borderColor: '#dcdfe6',
        fillerColor: 'rgba(64, 158, 255, 0.15)',
        handleStyle: { color: '#409eff' },
        textStyle: { fontSize: 10 },
        showDetail: true,
        labelFormatter: (val: number) => {
          const d = dates[val] || ''
          return String(d).substring(5)  // 只显示 MM-DD
        },
      },
    ],
    grid: [
      { left: '8%', right: '4%', top: '4%', height: '50%' },
      { left: '8%', right: '4%', top: '58%', height: '11%' },
      { left: '8%', right: '4%', top: '72%', height: '17%' }
    ],
    xAxis: [
      { type: 'category', data: dates, scale: true, boundaryGap: false, axisLine: { onZero: false }, axisLabel: { show: false } },
      { type: 'category', gridIndex: 1, data: dates, scale: true, boundaryGap: false, axisLabel: { show: false } },
      { type: 'category', gridIndex: 2, data: dates, scale: true, boundaryGap: false, axisLabel: { show: false } }
    ],
    yAxis: [
      { scale: true, splitArea: { show: true } },
      { gridIndex: 1, splitNumber: 2 },
      { gridIndex: 2, scale: true, splitNumber: 3 }
    ],
    series: [
      {
        name: 'K线',
        type: 'candlestick',
        data: ohlc,
        itemStyle: { color: '#ef232a', color0: '#14b143', borderColor: '#ef232a', borderColor0: '#14b143' },
        markLine: {
          data: [...biLines, ...divergenceMarkLines],
          symbol: ['none', 'none'],
          lineStyle: { color: '#999', width: 1 },
          animation: false,
        },
        markArea: {
          data: zsAreas.map(area => [area[0], area[1]]),
          itemStyle: { color: 'rgba(64, 158, 255, 0.12)', borderColor: 'rgba(64, 158, 255, 0.4)', borderWidth: 1 },
          label: { show: false },
          animation: false,
        },
        markPoint: {
          data: [...fxPoints, ...signalMarkPoints],
          animation: false,
        },
      },
      {
        name: '成交量',
        type: 'bar',
        xAxisIndex: 1,
        yAxisIndex: 1,
        data: volumes
      },
      {
        name: 'MACD',
        type: 'bar',
        xAxisIndex: 2,
        yAxisIndex: 2,
        data: macdBars
      },
      {
        name: 'DIF',
        type: 'line',
        xAxisIndex: 2,
        yAxisIndex: 2,
        data: difData,
        smooth: true,
        symbol: 'none',
        lineStyle: { color: '#ffa940', width: 1 }
      },
      {
        name: 'DEA',
        type: 'line',
        xAxisIndex: 2,
        yAxisIndex: 2,
        data: deaData,
        smooth: true,
        symbol: 'none',
        lineStyle: { color: '#1890ff', width: 1 }
      }
    ]
  })
}
</script>

<style scoped lang="scss">
.chanlun-analysis {
  .page-header { margin-bottom: 24px; }
  .page-title { display: flex; align-items: center; gap: 8px; font-size: 24px; font-weight: 600; margin: 0 0 8px 0; }
  .input-card { margin-bottom: 16px; }
  .summary-content { line-height: 1.8; }
  .metric { text-align: center; }
  .metric-value { font-size: 18px; font-weight: 600; color: var(--el-text-color-primary); }
  .metric-label { font-size: 13px; color: var(--el-text-color-secondary); margin-top: 4px; }
  .chart-header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 16px;
    flex-wrap: wrap;
  }
  .chart-title { display: flex; align-items: center; gap: 4px; flex-shrink: 0; }
  .freq-tabs {
    flex: 1;
    min-width: 0;
    :deep(.el-tabs__header) { margin: 0; border-bottom: none; }
    :deep(.el-tabs__nav-wrap)::after { display: none; }
    :deep(.el-tabs__item) { height: 32px; line-height: 32px; padding: 0 12px; font-size: 13px; }
  }
}
:deep(.signal-active-row) {
  background-color: var(--el-color-warning-light-9) !important;
}
</style>
