<!--
  ExperimentDetail - Experiment Detail & Result View

  Core component for viewing and interacting with a single experiment:
  - Tabbed interface: Layers, Events, Result, AA, Triggers
  - Metric charts with ECharts visualization
  - Daily trend simulation and display
  - Step-locked workflow (layers -> events -> result)
  - Report generation with CUPED and multiple testing options
  - Time-slice analysis with trigger scope support
  - Data volume display and large data generation
-->

<template
    <!-- Tab: 趋势图 -->
    <section v-if="activeTab === 'trend'" class="card">
      <DailyTrendChart :experiment-id="experiment.experiment_id" />
    </section>
>
  <div class="detail-page">
    <header class="detail-header">
      <button class="back-btn" @click="$emit('back')">&larr; 返回列表</button>
      <div>
        <h2>{{ experiment.name }}</h2>
        <p class="meta">{{ experiment.experiment_id }} &middot; {{ experiment.experiment_type }} &middot; {{ experiment.hash_algorithm }} &middot; {{ experiment.split_method }} &middot; {{ experiment.status }} &middot; 样本 {{ experiment.sample_size }} &middot; {{ experiment.created_at?.slice(0, 10) }}</p>
      </div>
      <span v-if="experiment.status === 'created'" class="tag muted">未运行</span>
      <span v-else class="tag ok">已完成</span>
      <button v-if="experiment.status === 'finished'" class="primary" style="margin-left:8px;width:auto" @click="handleDelete">删除</button>
      <button v-if="experiment.status === 'finished'" class="ghost-btn" style="margin-left:8px" @click="handleExportReport">导出报告</button>

    </header>

    <p class="desc" v-if="experiment.description">{{ experiment.description }}</p>

    <!-- Tabs -->
    <div class="tabs">
      <button v-for="tab in tabs" :key="tab.key" :class="[{ 'tab-active': activeTab === tab.key }, { 'tab-locked': !canAccessTab(tab.key) }]" @click="canAccessTab(tab.key) ? (activeTab = tab.key) : null">{{ tab.label }}</button>
    </div>

    <!-- Tab: 实验结果 -->
    <section v-if="activeTab === 'result'" class="card">
      <div v-if="!result" class="empty">请先在「分层配置」中配置并应用分流，实验将自动运行。</div>
      <template v-else>
        <div class="result-header">
          <div>
            <h3>实验结果</h3>
            <p class="decision">{{ result.decision }}</p>
          </div>
          <div class="srm" :class="{ danger: result.srm.has_srm }">
            SRM p-value：{{ fmt(result.srm.p_value, 6) }}<br />
            {{ result.srm.has_srm ? "异常" : "通过" }}
          </div>
        </div>

        <div class="summary-grid">
          <div class="summary-box" v-for="(sg, sgKey) in result.group_summary" :key="sgKey">
            <span>{{ sgKey === "control" ? "对照组" : "实验组" }}</span>
            <strong>{{ sg.users }}</strong>
            <div class="mini-stats">
              <div>CTR {{ pct(sg.ctr) }}</div>
              <div>CVR {{ pct(sg.cvr) }}</div>
              <div>停留 {{ fmt(sg.avg_duration, 1) }}s</div>
              <div>ARPU {{ fmt(sg.arpu, 2) }}</div>
            </div>
          </div>
        </div>

        
        <div v-if="result.cuped" class="cuped-box">
          <h4>CUPED 方差缩减</h4>
          <div class="cuped-stats">
            <span>θ = {{ fmt(result.cuped.theta, 4) }}</span>
            <span>方差缩减: {{ pct(result.cuped.variance_reduction) }}</span>
            <span>调整前: Control {{ fmt(result.cuped.control_mean_original, 6) }} / Treatment {{ fmt(result.cuped.treatment_mean_original, 6) }}</span>
            <span>调整后: Control {{ fmt(result.cuped.control_mean_adjusted, 6) }} / Treatment {{ fmt(result.cuped.treatment_mean_adjusted, 6) }}</span>
          </div>
        </div>

<MetricChart :result="result" />

        <h3>核心指标检验</h3>
        <div class="table-wrap">
          <table>
            <thead>
              <tr>
                <th>指标</th><th>对照组</th><th>实验组</th><th>绝对差异</th><th>相对提升</th><th>p-value</th><th>CI (95%)</th><th>结论</th>
                <th>Bonferroni</th><th>BH-FDR</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="row in result.metric_results" :key="row.metric_name">
                <td><strong>{{ metricLabel(row.metric_name) }}</strong></td>
                <td>{{ displayMetric(row.metric_name, row.control_value) }}</td>
                <td>{{ displayMetric(row.metric_name, row.treatment_value) }}</td>
                <td :class="row.absolute_diff > 0 ? 'up' : row.absolute_diff < 0 ? 'down' : ''">{{ displayDiff(row.metric_name, row.absolute_diff) }}</td>
                <td :class="row.relative_lift > 0 ? 'up' : row.relative_lift < 0 ? 'down' : ''">{{ pct(row.relative_lift) }}</td>
                <td>{{ fmt(row.p_value, 6) }}</td>
                <td>[{{ fmt(row.ci_lower, 4) }}, {{ fmt(row.ci_upper, 4) }}]</td>
                <td><span :class="row.is_significant ? 'tag ok' : 'tag muted'">{{ row.is_significant ? "显著" : "不显著" }}</span></td>
                <td><span :class="row.bonferroni_significant ? 'tag ok' : 'tag muted'">{{ row.bonferroni_significant ? '显著' : '不显著' }}</span></td>
                <td><span :class="row.bh_fdr_significant ? 'tag ok' : 'tag muted'">{{ row.bh_fdr_significant ? '显著' : '不显著' }}</span></td>
                <td><span :class="row.bonferroni_significant ? 'tag ok' : 'tag muted'">{{ row.bonferroni_significant ? '显著' : '不显著' }}</span></td>
                <td><span :class="row.bh_fdr_significant ? 'tag ok' : 'tag muted'">{{ row.bh_fdr_significant ? '显著' : '不显著' }}</span></td>
              </tr>
            </tbody>
          </table>
        </div>

        <h3>主指标分层分析（{{ experiment.primary_metric }}）</h3>
        <div class="table-wrap" v-if="result.segment_results.length">
          <table>
            <thead>
              <tr>
                <th>维度</th><th>分层</th><th>对照样本</th><th>实验样本</th><th>对照组</th><th>实验组</th><th>相对提升</th><th>p-value</th>
                <th>Bonferroni</th><th>BH-FDR</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="(row, idx) in result.segment_results" :key="idx">
                <td>{{ segmentLabel(row.segment_key) }}</td>
                <td>{{ row.segment_value }}</td>
                <td>{{ row.control_users }}</td><td>{{ row.treatment_users }}</td>
                <td>{{ displayMetric(row.metric_name, row.control_value) }}</td>
                <td>{{ displayMetric(row.metric_name, row.treatment_value) }}</td>
                <td :class="row.relative_lift > 0 ? 'up' : row.relative_lift < 0 ? 'down' : ''">{{ pct(row.relative_lift) }}</td>
                <td>{{ fmt(row.p_value, 6) }}</td>
              </tr>
            </tbody>
          </table>
        </div>
        <div v-else class="empty">分层分析结果不足（子组样本 &lt; 30 的已被过滤）。</div>

        <h3>模拟样本预览（前 20 条）</h3>
        <div class="table-wrap">
          <table class="compact">
            <thead>
              <tr><th>用户</th><th>性别</th><th>设备</th><th>活跃度</th><th>新用户</th><th>组别</th><th>点击</th><th>下单</th><th>时长</th><th>10s退出</th><th>收入</th></tr>
            </thead>
            <tbody>
              <tr v-for="(r, idx) in (result.sample_records_preview || [])" :key="idx">
                <td>{{ r.user_id }}</td><td>{{ r.gender }}</td><td>{{ r.device }}</td><td>{{ r.active_level }}</td>
                <td>{{ r.is_new_user ? "Y" : "N" }}</td><td>{{ r.group }}</td>
                <td>{{ r.clicked }}</td><td>{{ r.ordered }}</td>
                <td>{{ fmt(r.duration, 1) }}</td><td>{{ r.leave_10s ? "Y" : "N" }}</td>
                <td>{{ fmt(r.revenue, 2) }}</td>
              </tr>
            </tbody>
          </table>
          
        </div>
      </template>
      <!-- 试验周期与时间片播放 -->
      <div class="result-timeslice" style="margin-top:32px;padding-top:24px;border-top:2px solid #e5e7eb">
        <h3 style="margin:0 0 16px;font-size:18px;color:#1f2937">试验周期与时间片播放</h3>
        <div class="ts-controls" style="display:flex;gap:14px;align-items:flex-end;flex-wrap:wrap;margin-bottom:12px">
          <label style="display:flex;flex-direction:column;gap:4px;font-size:12px;color:#6b7280">实验总时长
            <select v-model="totalDuration" style="border:1px solid #d1d5db;border-radius:8px;padding:7px 12px;background:white">
              <option value="3">3 天</option>
              <option value="7">7 天</option>
              <option value="14">14 天</option>
              <option value="21">21 天</option>
              <option value="30">30 天</option>
            </select>
          </label>
          <label style="display:flex;flex-direction:column;gap:4px;font-size:12px;color:#6b7280">时间片数
            <input v-model.number="sliceCount" type="number" min="2" max="20" style="border:1px solid #d1d5db;border-radius:8px;padding:7px 12px;width:80px;background:white" />
          </label>
          <button class="primary" style="width:auto;padding:8px 18px" :disabled="slicing" @click="handleTimeSlice">&#9654; 播放时间片</button>
        </div>
        <p class="hint" v-if="sliceData && sliceCount" style="color:#9ca3af;font-size:13px;margin:0 0 12px">
          每片时长: {{ (totalDuration / sliceCount).toFixed(1) }} 天，共 {{ sliceCount }} 片
        </p>

        <div v-if="sliceData && sliceData.slices" style="margin-top:16px">
          <div style="display:flex;gap:12px;align-items:center;justify-content:center;margin-bottom:16px">
            <button style="border:1px solid #d1d5db;border-radius:8px;padding:6px 14px;background:white;cursor:pointer;font-weight:600" :disabled="currentSlice <= 0" @click="currentSlice--">&#9664; 上一片</button>
            <span style="font-weight:700;font-size:15px">第 {{ currentSlice + 1 }} / {{ sliceData.total_slices }} 片</span>
            <button style="border:1px solid #d1d5db;border-radius:8px;padding:6px 14px;background:white;cursor:pointer;font-weight:600" :disabled="currentSlice >= sliceData.total_slices - 1" @click="currentSlice++">下一片 &#9654;</button>
          </div>
          <div v-if="sliceData.slices[currentSlice]" style="background:#f9fafb;border:1px solid #e5e7eb;border-radius:16px;padding:20px">
            <h4 style="margin:0 0 12px;font-size:15px;color:#374151">时间片 #{{ sliceData.slices[currentSlice].slice }} - {{ sliceData.slices[currentSlice].duration_label }}</h4>
            <div style="display:grid;grid-template-columns:repeat(4,1fr);gap:10px;margin-bottom:12px">
              <div style="text-align:center;padding:10px;background:white;border-radius:10px;border:1px solid #e5e7eb"><span style="display:block;font-size:11px;color:#6b7280">对照用户</span><strong style="display:block;font-size:18px">{{ sliceData.slices[currentSlice].users_per_group.control }}</strong></div>
              <div style="text-align:center;padding:10px;background:white;border-radius:10px;border:1px solid #e5e7eb"><span style="display:block;font-size:11px;color:#6b7280">实验用户</span><strong style="display:block;font-size:18px">{{ sliceData.slices[currentSlice].users_per_group.treatment }}</strong></div>
              <div style="text-align:center;padding:10px;background:white;border-radius:10px;border:1px solid #e5e7eb"><span style="display:block;font-size:11px;color:#6b7280">对照 {{ metricLabel(experiment.primary_metric) }}</span><strong style="display:block;font-size:18px">{{ displayMetric(experiment.primary_metric, sliceData.slices[currentSlice].primary_metric.control_value) }}</strong></div>
              <div style="text-align:center;padding:10px;background:white;border-radius:10px;border:1px solid #e5e7eb"><span style="display:block;font-size:11px;color:#6b7280">实验 {{ metricLabel(experiment.primary_metric) }}</span><strong style="display:block;font-size:18px">{{ displayMetric(experiment.primary_metric, sliceData.slices[currentSlice].primary_metric.treatment_value) }}</strong></div>
              <div style="text-align:center;padding:10px;background:white;border-radius:10px;border:1px solid #e5e7eb"><span style="display:block;font-size:11px;color:#6b7280">相对提升</span><strong style="display:block;font-size:18px" :class="sliceData.slices[currentSlice].primary_metric.relative_lift > 0 ? 'up' : 'down'">{{ pct(sliceData.slices[currentSlice].primary_metric.relative_lift) }}</strong></div>
              <div style="text-align:center;padding:10px;background:white;border-radius:10px;border:1px solid #e5e7eb"><span style="display:block;font-size:11px;color:#6b7280">p-value</span><strong style="display:block;font-size:18px">{{ fmt(sliceData.slices[currentSlice].primary_metric.p_value, 6) }}</strong></div>
            </div>
            <div style="padding:10px;background:#eff6ff;border-radius:10px;font-size:13px;color:#1e40af"><strong>决策建议：</strong>{{ sliceData.slices[currentSlice].decision }}</div>
          </div>
        </div>
      </div>

</section>
<!-- Tab: 分层配置 -->
    <section v-if="activeTab === 'layers'" class="card">
      <h3>分层分流配置</h3>
      <p class="hint">配置实验的分层结构和每层的分桶算法，查看用户在不同层的分配结果。</p>

      <div class="layer-config">
        <div class="config-row">
          <label>分流方式</label>
          <div class="layer-mode-tabs">
            <button :class="layerConfig.splitMethod === 'single_layer' ? 'mode-active' : ''" @click="layerConfig.splitMethod = 'single_layer'">单层分流</button>
            <button :class="layerConfig.splitMethod === 'orthogonal' ? 'mode-active' : ''" @click="layerConfig.splitMethod = 'orthogonal'">正交分层</button>
          </div>
        </div>
      </div>

      <div class="layers-container">
        <div class="layer-card" v-for="(layer, li) in layerConfig.layers" :key="li">
          <div class="layer-header">
            <span class="layer-index">L{{ li + 1 }}</span>
            <input v-model="layer.name" placeholder="层名称（如：推荐层）" class="layer-name-input" />
            <span class="layer-badge">{{ layer.algorithm.toUpperCase() }}</span>
            <button class="mini-btn danger" @click="removeLayer(li)" v-if="layerConfig.layers.length > 1">&times;</button>
          </div>
          <div class="layer-body">
            <div class="layer-detail">
              <label>分桶算法</label>
              <select v-model="layer.algorithm">
                <option value="md5">MD5</option><option value="sha1">SHA-1</option><option value="jdb">JDB</option><option value="murmur">MurmurHash3</option>
              </select>
            </div>
            <div class="layer-detail">
              <label>分桶数</label>
              <input v-model.number="layer.buckets" type="number" min="2" max="100" />
            </div>
            <div class="layer-detail">
              <label>实验占比</label>
              <div class="ratio-bar">
                <div class="ratio-segment control" :style="'width:' + (layer.controlRatio * 100) + '%'">
                  <span>对照 {{ (layer.controlRatio * 100).toFixed(0) }}%</span>
                </div>
                <div class="ratio-segment treatment" :style="'width:' + (layer.treatmentRatio * 100) + '%'">
                  <span>实验 {{ (layer.treatmentRatio * 100).toFixed(0) }}%</span>
                </div>
              </div>
            </div>
          </div>
          <div class="layer-footer">
            <div class="layer-stats">
              <span class="stat-item">分桶: <strong>{{ layer.buckets }}</strong></span>
              <span class="stat-item">算法: <strong>{{ layer.algorithm.toUpperCase() }}</strong></span>
              <span class="stat-item">对照: <strong>{{ (layer.controlRatio * 100).toFixed(0) }}%</strong></span>
              <span class="stat-item">实验: <strong>{{ (layer.treatmentRatio * 100).toFixed(0) }}%</strong></span>
            </div>
          </div>
        </div>
      </div>

      <div class="action-row">
        <button class="ghost-btn" @click="addLayer">+ 添加分层</button>
      </div>

      <div class="action-row" style="margin-top: 12px; justify-content: flex-end;">
        <button class="primary" style="width: auto" @click="applyLayerConfig" :disabled="applyingLayers">
          <span v-if="applyingLayers" class="spinner"></span>
          {{ applyingLayers ? "应用中..." : "应用分流配置到实验" }}
        </button>
      </div>
      <p v-if="layerMessage" :class="layerMessage.includes('成功') ? 'success-text' : 'error-text'">{{ layerMessage }}</p>

      <div class="layer-flow-viz" v-if="layerConfig.layers.length > 1 && layerConfig.splitMethod === 'orthogonal'">
        <h4>正交分层流量流向图</h4>
        <div class="flow-chart">
          <div class="flow-node root">100% 流量</div>
          <div class="flow-arrows">
            <div v-for="(layer, li) in layerConfig.layers" :key="li" class="flow-branch">
              <div class="flow-line"></div>
              <div class="flow-node layer-node">{{ layer.name || ('L' + (li+1)) }}</div>
            </div>
          </div>
        </div>
        <p class="hint">正交分层下，同一用户流量可同时参与所有层，各层独立分桶互不干扰。</p>
      </div>
    </section>
    


    <section v-if="activeTab === 'events'" class="card">
      <h3>实验数据</h3>
      <div class="filter-row">
        <label>分组筛选：<select v-model="eventGroupFilter"><option value="">全部</option><option value="control">对照组</option><option value="treatment">实验组</option></select></label>
        <button class="ghost-btn" @click="loadEvents">刷新</button>
      </div>
      <div class="table-wrap">
        <table class="compact">
          <thead><tr><th>用户</th><th>组别</th><th>性别</th><th>设备</th><th>活跃度</th><th>点击</th><th>下单</th><th>时长</th><th>10s退出</th><th>收入</th></tr></thead>
          <tbody>
            <tr v-for="ev in events" :key="ev.id">
              <td>{{ ev.user_id }}</td><td>{{ ev.group }}</td><td>{{ ev.gender }}</td><td>{{ ev.device }}</td><td>{{ ev.active_level }}</td>
              <td>{{ ev.clicked }}</td><td>{{ ev.ordered }}</td><td>{{ fmt(ev.duration, 1) }}</td><td>{{ ev.leave_10s ? "Y" : "N" }}</td><td>{{ fmt(ev.revenue, 2) }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>

    <!-- Tab: AA 实验 -->
    <section v-if="activeTab === 'aa'" class="card">
      <h3>AA 实验</h3>
      <p class="hint">AA 实验中两组使用相同参数，任意差异都来自随机波动。多次运行可检验平台的假阳性率。</p>
      <div class="action-row">
        <button class="primary" style="width:auto" @click="handleAASingle">单次运行</button>
        <button class="ghost-btn" @click="handleAABatch(10)">批量运行 10 次</button>
        <button class="ghost-btn" @click="handleAABatch(50)">批量运行 50 次</button>
        <button class="ghost-btn" @click="loadAAResults">刷新结果</button>
      </div>

      <div v-if="aaResults.total_runs > 0" class="aa-summary">
        <div class="aa-stats">
          <div class="aa-stat-box">
            <span>总运行次数</span><strong>{{ aaResults.total_runs }}</strong>
          </div>
          <div class="aa-stat-box">
            <span>假阳性次数</span><strong>{{ aaResults.runs.filter(r => r.is_false_positive).length }}</strong>
          </div>
          <div class="aa-stat-box">
            <span>假阳性率</span>
            <strong :class="aaResults.false_positive_rate <= 0.06 ? 'up' : 'down'">{{ (aaResults.false_positive_rate * 100).toFixed(2) }}%</strong>
          </div>
          <div class="aa-stat-box">
            <span>理论值</span><strong style="color:#6b7280">5.00%</strong>
          </div>
        </div>
        <p class="hint" v-if="aaResults.false_positive_rate <= 0.06">假阳性率在合理范围内，实验平台统计方法可靠。</p>
        <p class="hint" v-else style="color:#dc2626">假阳性率偏高，建议检查分流逻辑或增加样本量。</p>
      </div>

      <div class="table-wrap" v-if="aaResults.runs && aaResults.runs.length">
        <table class="compact">
          <thead><tr><th>运行次数</th><th>对照样本</th><th>实验样本</th><th>对照 CTR</th><th>实验 CTR</th><th>对照时长</th><th>实验时长</th><th>p-value</th><th>结果</th></tr></thead>
          <tbody>
            <tr v-for="r in aaResults.runs" :key="r.run_id">
              <td>#{{ r.run_id }}</td><td>{{ r.control_count }}</td><td>{{ r.treatment_count }}</td>
              <td>{{ pct(r.control_ctr) }}</td><td>{{ pct(r.treatment_ctr) }}</td>
              <td>{{ fmt(r.control_avg_duration, 1) }}s</td><td>{{ fmt(r.treatment_avg_duration, 1) }}s</td>
              <td>{{ fmt(r.p_value, 6) }}</td>
              <td><span :class="r.is_false_positive ? 'tag danger' : 'tag ok'">{{ r.is_false_positive ? "假阳性" : "正常" }}</span></td>
            </tr>
          </tbody>
        </table>
      </div>
      <p v-else class="empty">暂无 AA 实验记录。</p>
    </section>

    <!-- Tab: 触发分析 -->
    <section v-if="activeTab === 'trigger'" class="card">
      <h3>触发分析</h3>
      <p class="hint">分析实验结果中哪些指标和分层对整体变化贡献最大，辅助定位关键驱动因素。</p>
      <div class="action-row">
        <button class="primary" style="width:auto" @click="handleTriggerAnalysis">运行触发分析</button>
      </div>

      <div v-if="triggerData && triggerData.triggers" class="trigger-results">
        <div class="trigger-item" v-for="t in triggerData.triggers" :key="t.rank" :class="'trigger-' + t.analysis_type">
          <div class="trigger-rank">#{{ t.rank }}</div>
          <div class="trigger-info">
            <strong>{{ triggerTypeLabel(t.analysis_type) }}</strong>
            <p v-if="t.metric_name">指标：{{ metricLabel(t.metric_name) }}</p>
            <p v-if="t.segment_key">分层：{{ segmentLabel(t.segment_key) }} = {{ t.segment_value }}</p>
            <p v-if="t.detail?.direction">方向：{{ t.detail.direction === "up" ? "上升" : "下降" }}</p>
          </div>
          <div class="trigger-impact">
            <span class="impact-value">{{ (t.impact * 100).toFixed(1) }}%</span>
            <span class="impact-label">影响度</span>
          </div>
        </div>
      </div>
      <div v-else-if="!result" class="empty">请先在「分层配置」中应用分流以运行实验。</div>
    </section>

    
</div>
</template>

<script setup>
import { ref, computed, onMounted } from "vue"
import MetricChart from "./MetricChart.vue"
import { getExperiment, runExperiment, deleteExperiment, assignUser, fetchAssignments, assignMultiUser, fetchEvents, runAASingle, runAABatch, fetchAAResults, runTriggerAnalysis, runTimeSlice, generateLargeData, fetchDataVolume } from "../api/client.js"

const tabs = [
  { key: "layers", label: "分层配置" },
  { key: "events", label: "实验数据" },
  { key: "trigger", label: "触发分析" },
  { key: "aa", label: "AA 实验" },
  { key: "result", label: "实验结果" },
,
  { key: 'trend', label: '趋势图', requiresResult: false },
]


    
const experiment = ref({})
const result = ref(null)
const loading = ref(false)

const props = defineProps({
  experimentId: String
})
const emit = defineEmits(["back", "refresh"])

const activeTab = ref("layers")
const stepsCompleted = ref({
  layers: false,
  events: false,
  result: false
})
function canAccessTab(key) {
  if (key === "layers" || key === "aa" || key === "trigger") return true
  if (key === "events") return stepsCompleted.value.layers
  if (key === "result") return stepsCompleted.value.events
  return true
}
function unlockStep(key) {
  stepsCompleted.value[key] = true
}

// Assign
const assignUserId = ref("")
const assignResult = ref(null)
const assignLogs = ref([])

// Layer config
const applyingLayers = ref(false)
const layerMessage = ref("")

const layerConfig = ref({
  splitMethod: "single_layer",
  layers: [
    { name: "默认层", algorithm: "md5", buckets: 100, controlRatio: 0.5, treatmentRatio: 0.5 }
  ]
})

function addLayer() {
  layerConfig.value.layers.push({ name: "新层 L" + (layerConfig.value.layers.length + 1), algorithm: "md5", buckets: 100, controlRatio: 0.5, treatmentRatio: 0.5 })
}

function removeLayer(idx) {
  layerConfig.value.layers.splice(idx, 1)
}

async function applyLayerConfig() {
  applyingLayers.value = true
  layerMessage.value = ""
  try {
    const { updateExperiment, runExperiment } = await import("../api/client.js")
    const firstLayer = layerConfig.value.layers[0]
    await updateExperiment(props.experimentId, {
      split_method: layerConfig.value.splitMethod,
      hash_algorithm: firstLayer.algorithm
    })
    await runExperiment(props.experimentId)
    emit("refresh")
    unlockStep("layers")
    unlockStep("events")
    layerMessage.value = "配置已应用，实验已重新运行！"
  } catch (e) {
    layerMessage.value = "应用失败: " + (e.response?.data?.detail || e.message)
  } finally {
    applyingLayers.value = false
  }
}

// Multi assign
const multiAssignUserId = ref("")
const multiAssignExpIds = ref("")
const multiAssignAlgo = ref("md5")
const multiAssignResult = ref(null)

// Events
const eventGroupFilter = ref("")
const events = ref([])

// AA experiment
const aaResults = ref({ runs: [], total_runs: 0, false_positive_rate: 0 })

// Trigger analysis
const triggerMethod = ref("feature")
const triggerConfigs = ref([{ logic: "and", conditions: [{ field: "gender", op: "eq", value: "" }] }])
const analyzingTrigger = ref(false)
const sliceScopes = ref(new Array(20).fill(null).map(() => []))
const triggerData = ref(null)

// Large data
const largeDataUsers = ref(50000)
const largeDataBatch = ref(10000)
const largeDataResult = ref(null)
const dataVolume = ref(null)
const generating = ref(false)

// Time slice
const sliceCount = ref(5)
const totalDuration = ref(7)
const sliceDurationPreset = ref("3d")
const sliceData = ref(null)
const currentSlice = ref(0)
const slicing = ref(false)

function fmt(value, digits = 4) {
  return Number(value || 0).toFixed(digits)
}
function pct(value) {
  return `${Number((value || 0) * 100).toFixed(2)}%`
}
function metricLabel(m) {
  const map = { ctr: "CTR", cvr: "CVR", total_cvr: "总转化率", avg_duration: "平均停留", leave_10s_rate: "10s退出率", arpu: "ARPU" }
  return map[m] || m
}
function segmentLabel(k) {
  const map = { gender: "性别", device: "设备", active_level: "活跃度" }
  return map[k] || k
}
function triggerTypeLabel(k) {
  const map = { metric_significant: "指标显著变化", segment_driver: "分层驱动因素", srm_anomaly: "SRM 异常", guardrail_impact: "护栏指标影响" }
  return map[k] || k
}
function displayMetric(metric, value) {
  if (["avg_duration"].includes(metric)) return `${fmt(value, 2)}s`
  if (["arpu"].includes(metric)) return fmt(value, 2)
  return pct(value)
}
function displayDiff(metric, value) {
  if (["avg_duration"].includes(metric)) return `${fmt(value, 2)}s`
  if (["arpu"].includes(metric)) return fmt(value, 2)
  return `${Number((value || 0) * 100).toFixed(2)}pct`
}

async function loadExperiment() {
  experiment.value = await getExperiment(props.experimentId)
  if (experiment.value.result) {
    result.value = experiment.value.result
  }
}

async function handleRun() {
  loading.value = true
  try {
    const runRes = await runExperiment(props.experimentId)
    result.value = runRes.result
    experiment.value.status = "finished"
    experiment.value.result = result.value
    await loadEvents()
    await loadDataVolume()
    unlockStep("result")
    activeTab.value = "layers"
    emit("refresh")
  } finally {
    loading.value = false
  }
}

async function handleDelete() {
  if (!confirm("确认删除实验 " + props.experimentId + " 吗？")) return
  await deleteExperiment(props.experimentId)
  emit("back")
  emit("refresh")
}

// Assign
async function handleAssign() {
  if (!assignUserId.value) return
  assignResult.value = await assignUser(props.experimentId, assignUserId.value)
  await loadAssignments()
}
async function loadAssignments() {
  assignLogs.value = await fetchAssignments(props.experimentId, 50)
}

// Multi Assign
async function handleMultiAssign() {
  if (!multiAssignUserId.value || !multiAssignExpIds.value) return
  const ids = multiAssignExpIds.value.split(",").map(s => s.trim()).filter(Boolean)
  const experiments = ids.map(id => ({ experiment_id: id, split_method: "orthogonal" }))
  multiAssignResult.value = await assignMultiUser(multiAssignUserId.value, experiments, multiAssignAlgo.value)
}

// Events
async function loadEvents() {
  events.value = await fetchEvents(props.experimentId, eventGroupFilter.value || null, 20)
}

// AA Experiment
async function handleAASingle() {
  await runAASingle(props.experimentId)
  await loadAAResults()
}
async function handleAABatch(n) {
  await runAABatch(props.experimentId, n)
  await loadAAResults()
}
async function loadAAResults() {
  aaResults.value = await fetchAAResults(props.experimentId)
  activeTab.value = "aa"
}

// Trigger Analysis
function addTriggerGroup() {
  triggerConfigs.value.push({ logic: "and", conditions: [{ field: "gender", op: "eq", value: "" }] })
}

async function handleTriggerAnalysis() {
  analyzingTrigger.value = true
  try {
    triggerData.value = await runTriggerAnalysis(props.experimentId)
  } finally {
    analyzingTrigger.value = false
  }
}

// Large Data
async function handleGenerateLargeData() {
  generating.value = true
  try {
    largeDataResult.value = await generateLargeData(props.experimentId, largeDataUsers.value, largeDataBatch.value)
    await loadDataVolume()
  } finally {
    generating.value = false
  }
}
async function loadDataVolume() {
  const stats = await fetchDataVolume()
  dataVolume.value = stats.total_events
}

// Time Slice
async function handleTimeSlice() {
  slicing.value = true
  try {
    sliceData.value = await runTimeSlice(props.experimentId, sliceCount.value, totalDuration.value)
    currentSlice.value = 0
  } finally {
    slicing.value = false
  }
}

onMounted(async () => {
  await loadExperiment()
  await loadAssignments()
  await loadEvents()
  await loadDataVolume()
})
</script>

<style scoped>
.detail-page { max-width: 1280px; margin: 0 auto; }
.detail-header { display: flex; align-items: center; gap: 12px; margin-bottom: 16px; flex-wrap: wrap; }
.detail-header h2 { margin: 0; font-size: 18px; }
.meta { color: #6b7280; font-size: 13px; margin: 2px 0 0; }
.desc { color: #4b5563; margin: -8px 0 16px; font-size: 14px; }
.back-btn { background: none; border: 1px solid #d1d5db; border-radius: 10px; padding: 8px 14px; font-weight: 600; white-space: nowrap; cursor: pointer; }
.back-btn:hover { background: #f3f4f6; }
.tabs { display: flex; gap: 4px; margin-bottom: 20px; background: #f3f4f6; border-radius: 14px; padding: 4px; flex-wrap: wrap; }
.tabs button { flex: 1; border: 0; background: transparent; padding: 10px; border-radius: 12px; font-weight: 600; color: #6b7280; transition: 0.15s; cursor: pointer; min-width: 70px; font-size: 13px; }
.tabs button.tab-active { background: white; color: #1f2937; box-shadow: 0 2px 8px rgba(0,0,0,0.06); }
.result-header { display: flex; justify-content: space-between; align-items: flex-start; gap: 20px; }
.decision { font-size: 15px; font-weight: 700; color: #1d4ed8; }
.srm { min-width: 180px; padding: 10px 14px; border-radius: 14px; background: #ecfdf5; color: #047857; font-weight: 700; text-align: right; font-size: 13px; }
.srm.danger { background: #fef2f2; color: #b91c1c; }
.summary-grid { display: grid; grid-template-columns: repeat(2, 1fr); gap: 14px; margin: 18px 0; }
.summary-box { padding: 16px; border: 1px solid #e5e7eb; border-radius: 16px; background: #f9fafb; }
.summary-box span { display: block; color: #6b7280; font-size: 13px; }
.summary-box strong { display: block; margin-top: 6px; font-size: 28px; }
.mini-stats { display: grid; grid-template-columns: 1fr 1fr; gap: 4px 16px; margin-top: 10px; font-size: 13px; color: #4b5563; }
.table-wrap { overflow-x: auto; border: 1px solid #e5e7eb; border-radius: 14px; margin: 12px 0; }
table { width: 100%; border-collapse: collapse; min-width: 600px; }
th, td { padding: 8px 10px; border-bottom: 1px solid #e5e7eb; text-align: left; font-size: 12px; }
th { background: #f9fafb; color: #374151; font-weight: 600; }
tr:last-child td { border-bottom: 0; }
.compact th, .compact td { padding: 6px 8px; font-size: 12px; }
.up { color: #059669; font-weight: 700; }
.down { color: #dc2626; font-weight: 700; }
.tag { display: inline-flex; padding: 2px 8px; border-radius: 999px; font-size: 11px; font-weight: 800; }
.tag.ok { background: #dcfce7; color: #15803d; }
.tag.danger { background: #fef2f2; color: #b91c1c; }
.tag.muted { background: #f3f4f6; color: #6b7280; }
.hint { color: #6b7280; font-size: 13px; margin: 6px 0; }
.assign-form { display: flex; gap: 8px; margin: 12px 0; flex-wrap: wrap; }
.assign-form input, .assign-form select { border: 1px solid #d1d5db; border-radius: 10px; padding: 8px 10px; }
.assign-result { background: #eff6ff; border: 1px solid #bfdbfe; border-radius: 14px; padding: 14px; margin: 12px 0; }
.assign-result p { margin: 4px 0; }
.filter-row { display: flex; gap: 12px; align-items: flex-end; margin: 12px 0; flex-wrap: wrap; }
.filter-row label { flex-direction: row; align-items: center; gap: 8px; }
.filter-row select { width: auto; }
.empty { color: #6b7280; padding: 20px 0; text-align: center; }

.action-row { display: flex; gap: 8px; align-items: center; margin: 12px 0; flex-wrap: wrap; }
.action-row label { flex-direction: row; align-items: center; gap: 6px; font-weight: 500; }
.action-row input { width: auto; }
.ghost-btn { border: 1px solid #d1d5db; border-radius: 10px; padding: 8px 14px; background: white; font-weight: 600; cursor: pointer; font-size: 13px; }
.ghost-btn:hover { background: #f3f4f6; }

.aa-summary { background: #f9fafb; border: 1px solid #e5e7eb; border-radius: 14px; padding: 16px; margin: 12px 0; }
.aa-stats { display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px; }
.aa-stat-box { text-align: center; padding: 12px; background: white; border-radius: 12px; border: 1px solid #e5e7eb; }
.aa-stat-box span { display: block; font-size: 12px; color: #6b7280; margin-bottom: 4px; }
.aa-stat-box strong { font-size: 22px; }

.trigger-results { display: flex; flex-direction: column; gap: 8px; margin-top: 12px; }
.trigger-item { display: flex; gap: 12px; align-items: center; padding: 12px; border: 1px solid #e5e7eb; border-radius: 12px; background: #f9fafb; }
.trigger-rank { font-size: 18px; font-weight: 800; color: #2563eb; min-width: 36px; }
.trigger-info { flex: 1; }
.trigger-info strong { display: block; font-size: 14px; }
.trigger-info p { margin: 2px 0; font-size: 12px; color: #6b7280; }
.trigger-impact { text-align: center; min-width: 80px; }
.impact-value { display: block; font-size: 20px; font-weight: 800; color: #2563eb; }
.impact-label { font-size: 11px; color: #9ca3af; }

.slice-container { margin-top: 16px; }
.slice-controls { display: flex; gap: 12px; align-items: center; justify-content: center; margin-bottom: 16px; }
.slice-label { font-weight: 700; font-size: 15px; }
.slice-card { background: #f9fafb; border: 1px solid #e5e7eb; border-radius: 16px; padding: 20px; }
.slice-card h4 { margin: 0 0 12px; }
.slice-stats { display: grid; grid-template-columns: repeat(4, 1fr); gap: 10px; }
.slice-stat { text-align: center; padding: 10px; background: white; border-radius: 10px; border: 1px solid #e5e7eb; }
.slice-stat span { display: block; font-size: 11px; color: #6b7280; }
.slice-stat strong { display: block; font-size: 18px; }
.slice-decision { margin-top: 12px; padding: 10px; background: #eff6ff; border-radius: 10px; font-size: 13px; color: #1e40af; }
.data-vol { background: #f9fafb; border: 1px solid #e5e7eb; border-radius: 12px; padding: 12px 16px; margin-top: 12px; }
.data-vol p { margin: 0; font-size: 14px; }

.layer-config { margin-bottom: 20px; padding: 16px; background: #f9fafb; border: 1px solid #e5e7eb; border-radius: 12px; }
.config-row { display: flex; align-items: center; gap: 16px; }
.config-row label { font-weight: 700; font-size: 14px; color: #374151; min-width: 80px; margin: 0; flex-direction: row; }
.layer-mode-tabs { display: flex; gap: 3px; background: #e5e7eb; border-radius: 10px; padding: 3px; }
.layer-mode-tabs button { border: 0; padding: 8px 24px; border-radius: 8px; font-weight: 700; font-size: 13px; cursor: pointer; background: transparent; color: #6b7280; transition: all 0.2s; }
.layer-mode-tabs button.mode-active { background: white; color: #0284c7; box-shadow: 0 1px 4px rgba(0,0,0,0.08); }
.layer-mode-tabs button:hover:not(.mode-active) { background: rgba(255,255,255,0.5); }
.layers-container { display: flex; flex-direction: column; gap: 16px; margin: 16px 0; }
.layer-card { border: 1px solid #e5e7eb; border-radius: 14px; background: white; overflow: hidden; }
.layer-header { display: flex; align-items: center; gap: 10px; padding: 12px 16px; background: #f9fafb; border-bottom: 1px solid #e5e7eb; }
.layer-index { display: inline-flex; width: 28px; height: 28px; border-radius: 50%; background: linear-gradient(135deg, #0284c7, #7c3aed); color: white; align-items: center; justify-content: center; font-weight: 800; font-size: 12px; flex-shrink: 0; }
.layer-name-input { border: 1px solid #d1d5db; border-radius: 8px; padding: 6px 10px; font-size: 14px; font-weight: 600; flex: 1; }
.layer-badge { padding: 2px 10px; border-radius: 999px; background: #f0f9ff; color: #0284c7; font-size: 11px; font-weight: 800; letter-spacing: 0.5px; }
.layer-body { padding: 16px; display: grid; grid-template-columns: 1fr 1fr 2fr; gap: 16px; }
.layer-detail label { font-size: 11px; color: #9ca3af; margin-bottom: 4px; font-weight: 600; display: block; }
.layer-detail select, .layer-detail input { width: 100%; }
.ratio-bar { display: flex; height: 28px; border-radius: 8px; overflow: hidden; margin-top: 4px; }
.ratio-segment { display: flex; align-items: center; justify-content: center; font-size: 11px; font-weight: 700; color: white; transition: width 0.3s; }
.ratio-segment.control { background: linear-gradient(135deg, #0284c7, #06b6d4); }
.ratio-segment.treatment { background: linear-gradient(135deg, #7c3aed, #a78bfa); }
.ratio-segment span { text-shadow: 0 1px 2px rgba(0,0,0,0.2); }
.layer-footer { padding: 12px 16px; border-top: 1px solid #e5e7eb; background: #fafafa; }
.layer-stats { display: flex; gap: 20px; }
.stat-item { font-size: 12px; color: #6b7280; }
.stat-item strong { color: #1f2937; }
.success-text { color: #059669; font-weight: 600; font-size: 13px; }
.error-text { color: #dc2626; font-weight: 600; font-size: 13px; }
.layer-flow-viz { margin-top: 20px; padding: 20px; background: #f9fafb; border: 1px solid #e5e7eb; border-radius: 14px; }
.layer-flow-viz h4 { margin: 0 0 16px; font-size: 14px; color: #374151; }
.flow-chart { display: flex; align-items: center; gap: 20px; }
.flow-node { padding: 10px 20px; border-radius: 10px; font-weight: 700; font-size: 13px; text-align: center; }
.flow-node.root { background: linear-gradient(135deg, #0284c7, #06b6d4); color: white; min-width: 100px; }
.flow-arrows { display: flex; gap: 16px; flex: 1; }
.flow-branch { flex: 1; display: flex; flex-direction: column; align-items: center; gap: 6px; }
.flow-line { width: 100%; height: 2px; background: linear-gradient(90deg, #0284c7, #7c3aed); }
.flow-node.layer-node { background: white; border: 2px solid #7c3aed; color: #7c3aed; min-width: 80px; }


.trigger-group { margin-bottom: 16px; padding: 16px; background: #f9fafb; border: 1px solid #e5e7eb; border-radius: 12px; }
.group-header { display: flex; align-items: center; gap: 12px; margin-bottom: 10px; }
.group-logic { display: flex; gap: 8px; align-items: center; }
.group-logic label { font-size: 11px; color: #6b7280; font-weight: 600; }
.group-logic select { padding: 4px 8px; border: 1px solid #d1d5db; border-radius: 8px; font-size: 12px; }
.trigger-condition { display: flex; align-items: center; gap: 8px; margin-bottom: 8px; }
.trigger-condition select, .trigger-condition input { padding: 6px 10px; border: 1px solid #d1d5db; border-radius: 8px; font-size: 12px; background: white; }
.trigger-stats .stat-box { text-align: center; padding: 16px; background: white; border: 1px solid #e5e7eb; border-radius: 12px; }
.trigger-stats .stat-box span { display: block; font-size: 11px; color: #9ca3af; margin-bottom: 4px; }
.trigger-stats .stat-box strong { display: block; font-size: 22px; color: #1f2937; }
.mode-tabs { display: flex; gap: 3px; background: #e5e7eb; border-radius: 10px; padding: 3px; }
.mode-tabs button { border: 0; padding: 8px 24px; border-radius: 8px; font-weight: 700; font-size: 13px; cursor: pointer; background: transparent; color: #6b7280; transition: all 0.2s; }
.mode-tabs button.mode-active { background: white; color: #0284c7; box-shadow: 0 1px 4px rgba(0,0,0,0.08); }
.mode-tabs button:hover:not(.mode-active) { background: rgba(255,255,255,0.5); }
.trigger-config label { font-size: 12px; color: #6b7280; font-weight: 600; }

.tabs button.tab-locked { opacity: 0.4; cursor: not-allowed; pointer-events: none; }
</style>
.cuped-box { margin: 16px 0; padding: 14px 18px; background: #fef3c7; border: 1px solid #fde68a; border-radius: 12px; }
.cuped-box h4 { margin: 0 0 8px; font-size: 14px; color: #92400e; }
.cuped-stats { display: flex; flex-wrap: wrap; gap: 16px; font-size: 12px; color: #92400e; }
.ghost-btn { border: 1px solid #d1d5db; border-radius: 10px; padding: 8px 14px; background: white; font-weight: 600; cursor: pointer; font-size: 13px; color: #374151; }
.ghost-btn:hover { background: #f3f4f6; }
