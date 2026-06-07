<!--
  DailyTrendChart - Cumulative Daily Metric Trend

  ECharts-based chart showing day-by-day cumulative metrics
  for both control and treatment groups. Supports switching
  between different metrics (CTR, CVR, duration, etc).
-->

<template>
  <div class="trend-section card">
    <div class="trend-header">
      <h3>日级指标趋势</h3>
      <div class="trend-controls">
        <label>天数 <input v-model.number="numDays" type="number" min="1" max="90" style="width:70px" /></label>
        <select v-model="selectedMetric" style="width:140px">
          <option value="ctr">CTR 点击率</option>
          <option value="cvr">CVR 转化率</option>
          <option value="total_cvr">总转化率</option>
          <option value="avg_duration">人均停留时长</option>
          <option value="leave_10s_rate">10秒退出率</option>
          <option value="arpu">ARPU</option>
        </select>
        <button class="primary small" @click="loadTrend" :disabled="loading">
          <span v-if="loading" class="spinner" style="margin-right:4px"></span>{{ loading ? '加载中...' : '生成趋势' }}
        </button>
      </div>
    </div>
    <div v-if="trend.length" ref="chartRef" class="chart-area"></div>
    <div v-else class="empty-hint">点击"生成趋势"按天模拟实验并查看累积指标变化</div>
  </div>
</template>

<script setup>
import { ref, watch, onMounted, nextTick } from 'vue'
import { getDailyTrend, generateDailyTrend } from '../api/client.js'

const props = defineProps({ experimentId: String })
const trend = ref([])
const loading = ref(false)
const numDays = ref(7)
const selectedMetric = ref('ctr')
const chartRef = ref(null)
let chartInstance = null

const metricLabels = { ctr: 'CTR', cvr: 'CVR', total_cvr: '总转化率', avg_duration: '人均停留时长(s)', leave_10s_rate: '10s退出率', arpu: 'ARPU(¥)' }

async function loadTrend() {
  loading.value = true
  try {
    // Try getting existing first
    let res = await getDailyTrend(props.experimentId)
    if (!res.trend || !res.trend.length) {
      res = await generateDailyTrend(props.experimentId, numDays.value)
    }
    trend.value = res.trend || []
    await nextTick()
    renderChart()
  } catch (e) {
    console.error('Failed to load daily trend:', e)
  } finally {
    loading.value = false
  }
}

function renderChart() {
  if (!chartRef.value) return
  const echarts = window.echarts || null
  if (!echarts) {
    // Load echarts dynamically
    import('echarts').then(mod => {
      window.echarts = mod
      renderChart()
    })
    return
  }
  if (chartInstance) chartInstance.dispose()
  chartInstance = echarts.init(chartRef.value)
  const metric = selectedMetric.value
  const days = trend.value.map(d => 'Day ' + d.day)
  const controlData = trend.value.map(d => d['control_' + metric] || 0)
  const treatmentData = trend.value.map(d => d['treatment_' + metric] || 0)

  chartInstance.setOption({
    tooltip: { trigger: 'axis' },
    legend: { data: ['Control', 'Treatment'], bottom: 0 },
    grid: { left: 60, right: 30, top: 20, bottom: 40 },
    xAxis: { type: 'category', data: days },
    yAxis: { type: 'value', name: metricLabels[metric] || metric },
    series: [
      { name: 'Control', type: 'line', data: controlData, smooth: true,
        lineStyle: { color: '#0284c7' }, itemStyle: { color: '#0284c7' } },
      { name: 'Treatment', type: 'line', data: treatmentData, smooth: true,
        lineStyle: { color: '#7c3aed' }, itemStyle: { color: '#7c3aed' } },
    ],
  })
}

watch(selectedMetric, () => { if (trend.value.length) renderChart() })

onMounted(() => {
  if (props.experimentId) loadTrend()
})
</script>

<style scoped>
.trend-section { margin-top: 16px; }
.trend-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px; flex-wrap: wrap; gap: 10px; }
.trend-header h3 { margin: 0; font-size: 16px; color: #1f2937; }
.trend-controls { display: flex; gap: 8px; align-items: center; }
.trend-controls label { font-size: 12px; color: #6b7280; display: flex; align-items: center; gap: 4px; }
.trend-controls select, .trend-controls input { padding: 6px 8px; border: 1px solid #d1d5db; border-radius: 8px; font-size: 12px; background: white; }
.chart-area { width: 100%; height: 320px; }
.empty-hint { color: #9ca3af; text-align: center; padding: 40px 0; font-size: 13px; }
.primary.small { padding: 7px 14px; font-size: 13px; border: 0; border-radius: 10px; background: linear-gradient(135deg, #0284c7, #7c3aed); color: white; font-weight: 700; cursor: pointer; }
.primary.small:disabled { opacity: 0.4; cursor: not-allowed; }
.spinner { display: inline-block; width: 14px; height: 14px; border: 2px solid rgba(255,255,255,0.3); border-top-color: white; border-radius: 50%; animation: spin 0.6s linear infinite; }
@keyframes spin { to { transform: rotate(360deg); } }
</style>
