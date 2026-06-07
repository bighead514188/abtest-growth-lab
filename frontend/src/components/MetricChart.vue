<!--
  MetricChart - Experiment Metric Comparison Chart

  ECharts-based bar/confidence-interval chart comparing
  control vs treatment for experiment metrics. Displays
  significance indicators and confidence intervals.
-->

﻿<template>
  <div ref="chartRef" class="chart"></div>
</template>

<script setup>
import { onMounted, ref, watch } from "vue"
import * as echarts from "echarts"

const props = defineProps({
  result: { type: Object, default: null }
})

const chartRef = ref(null)
let chart = null

function pct(x) {
  return Number((x * 100).toFixed(2))
}

function renderChart() {
  if (!chartRef.value || !props.result) return
  if (!chart) chart = echarts.init(chartRef.value)

  const rows = props.result.metric_results || []

  // Separate proportion metrics from continuous metrics
  const proportionMetrics = rows.filter(r => !["avg_duration", "arpu"].includes(r.metric_name))
  const continuousMetrics = rows.filter(r => ["avg_duration", "arpu"].includes(r.metric_name))

  const categories = rows.map(r => r.metric_name)
  const controlData = rows.map(r =>
    ["avg_duration", "arpu"].includes(r.metric_name)
      ? Number(r.control_value.toFixed(3))
      : pct(r.control_value)
  )
  const treatmentData = rows.map(r =>
    ["avg_duration", "arpu"].includes(r.metric_name)
      ? Number(r.treatment_value.toFixed(3))
      : pct(r.treatment_value)
  )

  // Lift data for the line overlay
  const liftData = rows.map(r => Number((r.relative_lift * 100).toFixed(2)))

  chart.setOption({
    tooltip: {
      trigger: "axis",
      formatter: function (params) {
        let html = `<strong>${params[0].axisValue}</strong><br/>`
        params.forEach(p => {
          html += `${p.marker} ${p.seriesName}: ${p.value}`
          if (p.seriesName === "相对提升 (%)") {
            html += "%"
          }
          html += "<br/>"
        })
        return html
      }
    },
    legend: {
      data: ["对照组", "实验组", "相对提升 (%)"],
      top: 5
    },
    grid: [
      { left: 60, right: 60, top: 55, bottom: 60 }
    ],
    xAxis: {
      type: "category",
      data: categories.map(m => {
        const labels = { ctr: "CTR", cvr: "CVR", total_cvr: "总转化率", avg_duration: "平均停留", leave_10s_rate: "10s退出率", arpu: "ARPU" }
        return labels[m] || m
      }),
      axisLabel: { rotate: 25, fontWeight: "600" }
    },
    yAxis: [
      {
        type: "value",
        name: "指标值",
        nameTextStyle: { fontSize: 12 }
      },
      {
        type: "value",
        name: "相对提升 (%)",
        min: -10,
        max: 20,
        splitLine: { show: false },
        axisLabel: { formatter: "{value}%" },
        nameTextStyle: { fontSize: 12 }
      }
    ],
    series: [
      {
        name: "对照组",
        type: "bar",
        barGap: "10%",
        data: controlData,
        itemStyle: {
          color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: "#6366f1" },
            { offset: 1, color: "#818cf8" }
          ]),
          borderRadius: [4, 4, 0, 0]
        },
        label: {
          show: true,
          position: "top",
          formatter: (p) => p.value,
          fontSize: 11,
          fontWeight: "bold"
        }
      },
      {
        name: "实验组",
        type: "bar",
        data: treatmentData,
        itemStyle: {
          color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: "#f59e0b" },
            { offset: 1, color: "#fbbf24" }
          ]),
          borderRadius: [4, 4, 0, 0]
        },
        label: {
          show: true,
          position: "top",
          formatter: (p) => p.value,
          fontSize: 11,
          fontWeight: "bold"
        }
      },
      {
        name: "相对提升 (%)",
        type: "line",
        yAxisIndex: 1,
        data: liftData,
        smooth: true,
        symbol: "diamond",
        symbolSize: 10,
        lineStyle: { width: 2, color: "#10b981" },
        itemStyle: { color: "#10b981" },
        label: {
          show: true,
          formatter: (p) => p.value + "%",
          fontSize: 11,
          fontWeight: "bold",
          color: "#059669"
        },
        markLine: {
          silent: true,
          data: [{ yAxis: 0 }],
          lineStyle: { color: "#ef4444", type: "dashed" },
          label: { formatter: "基线" }
        }
      }
    ]
  })
}

onMounted(renderChart)
watch(() => props.result, renderChart, { deep: true })
</script>

<style scoped>
.chart { width: 100%; height: 380px; margin: 16px 0 26px; }
</style>
