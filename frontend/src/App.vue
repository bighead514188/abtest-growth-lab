<!--
  ABTestLab - Main Application Shell

  Root component managing app-level state:
  - Splash screen toggle
  - Particle background animation
  - Experiment list, create, and detail views
  - Sample size calculator
  - Knowledge base
  - Auth state
-->

<template>
  <div>
    <SplashScreen v-if="showSplash" @enter="showSplash = false" />
    <div v-else class="app-root">
      <div class="ambient-bg">
        <canvas ref="particleCanvas" class="particle-canvas"></canvas>
        <div class="orb orb-1"></div>
        <div class="orb orb-2"></div>
        <div class="grid-overlay"></div>
      </div>
      <div class="page">
        <header class="topbar">
          <div class="topbar-left">
            <h1 class="logo">ABTestLab</h1>
            <span class="version">v0.4</span>
          </div>
          <p class="tagline">AB 实验模拟平台</p>
          <button class="ghost-btn" :disabled="refreshing" @click="handleRefresh"><span v-if="refreshing" class="spinner" style="margin-right:4px"></span>&#8635; {{ refreshing ? "刷新中..." : "刷新" }}</button>
        </header>
        <nav class="nav-bar">
          <button :class="currentPage === 'experiments' ? 'nav-active' : ''" @click="currentPage = 'experiments'"><span class="nav-icon">&#9632;</span> 实验管理</button>
          <button :class="currentPage === 'knowledge' ? 'nav-active' : ''" @click="currentPage = 'knowledge'"><span class="nav-icon">&#9881;</span> AB实验知识</button>
          <button :class="currentPage === 'custom' ? 'nav-active' : ''" @click="currentPage = 'custom'"><span class="nav-icon">&#9998;</span> 自定义AB实验</button>
        </nav>
        <template v-if="currentPage === 'experiments'">
        <main class="layout">
          <aside class="sidebar">
            <section class="card">
              <div class="sidebar-header">
                <h2><span class="accent-dot"></span> 实验列表</h2>
                <span class="badge">{{ totalExperiments }}</span>
              </div>
              <div v-if="experiments.length === 0" class="empty">暂无实验，先创建一个。</div>
              <div v-for="exp in experiments" :key="exp.experiment_id" class="experiment-item" :class="{ active: selectedId === exp.experiment_id }" @click="selectExperiment(exp)">
                <div class="exp-info">
                  <strong>{{ exp.name }}</strong>
                  <p>{{ exp.experiment_id }} <span class="sep">&middot;</span> <span :class="'status-dot ' + exp.status"></span>{{ getStatusLabel(exp.status) }} <span class="sep">&middot;</span> {{ exp.experiment_type }}</p>
                </div>
                <button v-if="exp.status === 'created'" class="mini-btn" @click.stop="handleQuickRun(exp.experiment_id)" title="运行模拟">&#9654;</button>
                <span v-else class="check-mark">&#10003;</span>
              </div>
            </section>
            <section class="card">
              <h2><span class="accent-dot"></span> 创建新实验</h2>
              <div class="form-grid">
                <label>实验名称<input v-model="form.name" placeholder="例如：首页按钮颜色改版实验" /></label>
                <label>样本量<input v-model.number="form.sample_size" type="number" min="1000" /></label>
                <label>实验类型<select v-model="form.experiment_type"><option value="AB">AB 实验</option><option value="AA">AA 实验</option></select></label>
                <label>主指标<select v-model="form.primary_metric"><option value="ctr">CTR 点击率</option><option value="cvr">CVR 点击后转化率</option><option value="total_cvr">总转化率</option><option value="avg_duration">人均停留时长</option><option value="leave_10s_rate">10秒退出率</option><option value="arpu">ARPU</option></select></label>
                <label>护栏指标<select v-model="form.guardrail_metric"><option value="leave_10s_rate">10秒退出率</option><option value="ctr">CTR 点击率</option><option value="cvr">CVR 点击后转化率</option><option value="avg_duration">人均停留时长</option><option value="arpu">ARPU</option></select></label>
                <label>对照组 CTR<input v-model.number="form.baseline_ctr" type="number" step="0.01" /></label>
                <label>实验组 CTR 提升比例<input v-model.number="form.treatment_ctr_lift" type="number" step="0.01" /></label>
                <label>对照组 CVR<input v-model.number="form.baseline_cvr" type="number" step="0.01" /></label>
                <label>实验组 CVR 提升比例<input v-model.number="form.treatment_cvr_lift" type="number" step="0.01" /></label>
                <label>对照组人均时长（秒）<input v-model.number="form.baseline_duration" type="number" /></label>
                <label>实验组时长提升比例<input v-model.number="form.treatment_duration_lift" type="number" step="0.01" /></label>
              </div>
              <label class="full">描述<textarea v-model="form.description" rows="2" placeholder="实验目的..."></textarea></label>
              <div class="checks">
                <label><input type="checkbox" v-model="form.enable_srm_bug" /> 模拟 SRM 异常</label>
                <label><input type="checkbox" v-model="form.enable_segment_effect" /> 启用分层效应</label>
              </div>
              <p class="hint">control_ratio + treatment_ratio 必须等于 1.0</p>
              <button class="primary" :disabled="loading" @click="createAndRun">
                <span v-if="loading" class="spinner"></span>
                {{ loading ? "加载中..." : "创建并运行实验" }}
              </button>

              <div class="data-volume-section">
                <h3><span class="accent-dot"></span> 大数据模拟</h3>
                <div class="data-vol-row">
                  <label>模拟用户量
                    <input v-model.number="largeDataUsers" type="number" min="10000" max="1000000" style="width:140px" />
                  </label>
                  <label>每批大小
                    <input v-model.number="largeDataBatch" type="number" min="1000" max="50000" style="width:120px" />
                  </label>
                  <button class="primary" style="width:auto;padding:8px 16px" :disabled="generatingLargeData" @click="handleGenerateLargeData">
                    <span v-if="generatingLargeData" class="spinner"></span>
                    {{ generatingLargeData ? "生成中..." : "生成大数据" }}
                  </button>
                </div>
                <div v-if="dataVolume" class="data-vol-info">
                  <p>当前数据总量: <strong>{{ dataVolume.total_events }}</strong> 条事件</p>
                </div>
              </div>

              <p v-if="message" class="message">{{ message }}</p>
            </section>
            <SampleSizeCalculator />

          </aside>
          <div class="content">
            <div v-if="loading && !experiment" class="loading-container">
              <div class="loading-spinner"><div class="spinner-large"></div></div>
              <p class="loading-text">加载中...</p>
            </div>
            <ExperimentDetail v-else-if="experiment" :experimentId="experiment.experiment_id" @back="handleBack" @refresh="loadExperiments" />
            <div v-else class="placeholder">
              <div class="empty-state">
                <div class="icon">&#9670;</div>
                <h2>选择一个实验</h2>
                <p>从左栏选择一个实验查看详情，或创建新实验开始分析。</p>
              </div>
            </div>
          </div>
        </main>
        </template>
        <template v-else-if="currentPage === 'knowledge'"><ABTestKnowledge /></template>
        <template v-else-if="currentPage === 'custom'"><CustomABTest /></template>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, onBeforeUnmount } from "vue"
import ExperimentDetail from "./components/ExperimentDetail.vue"
import ABTestKnowledge from "./components/ABTestKnowledge.vue"
import CustomABTest from "./components/CustomABTest.vue"
import SplashScreen from "./components/SplashScreen.vue"
import { fetchExperiments, createExperiment, runExperiment, getExperiment, generateLargeData, fetchDataVolume } from "./api/client.js"

const showSplash = ref(true)

// Particle animation
const particleCanvas = ref(null)
let particleAF = null
let particlePts = []
function initParticles() {
  var c = particleCanvas.value; if (!c) return
  var ctx = c.getContext("2d")
  c.width = window.innerWidth; c.height = window.innerHeight
  for (var i = 0; i < 40; i++) particlePts.push({x:Math.random()*c.width,y:Math.random()*c.height,vx:(Math.random()-0.5)*0.3,vy:(Math.random()-0.5)*0.3,r:Math.random()*2+0.5,a:Math.random()*0.25+0.05})
  function draw() {
    ctx.clearRect(0,0,c.width,c.height)
    for (var i = 0; i < particlePts.length; i++) {
      var p = particlePts[i]; ctx.beginPath(); ctx.arc(p.x,p.y,p.r,0,Math.PI*2)
      ctx.fillStyle = "rgba(6,182,212," + p.a + ")"; ctx.fill()
      p.x += p.vx; p.y += p.vy
      if (p.x < 0) p.x = c.width; if (p.x > c.width) p.x = 0
      if (p.y < 0) p.y = c.height; if (p.y > c.height) p.y = 0
    }
    for (var i = 0; i < particlePts.length; i++) {
      for (var j = i+1; j < particlePts.length; j++) {
        var dx = particlePts[i].x - particlePts[j].x, dy = particlePts[i].y - particlePts[j].y, dist = Math.sqrt(dx*dx+dy*dy)
        if (dist < 80) { ctx.beginPath(); ctx.moveTo(particlePts[i].x,particlePts[i].y); ctx.lineTo(particlePts[j].x,particlePts[j].y); ctx.strokeStyle = "rgba(6,182,212," + (0.04*(1-dist/80)) + ")"; ctx.lineWidth = 0.5; ctx.stroke() }
      }
    }
    particleAF = requestAnimationFrame(draw)
  }
  draw()
}
const currentPage = ref("experiments")
const experiments = ref([])
const totalExperiments = ref(0)
const selectedId = ref(null)
const experiment = ref(null)
const loading = ref(false)
const message = ref("")
const refreshing = ref(false)
const largeDataUsers = ref(50000)
const largeDataBatch = ref(10000)
const generatingLargeData = ref(false)
const dataVolume = ref(null)

const form = ref({
  name: "", description: "", sample_size: 10000, control_ratio: 0.5, treatment_ratio: 0.5,
  primary_metric: "ctr", guardrail_metric: "leave_10s_rate",
  baseline_ctr: 0.10, treatment_ctr_lift: 0.10,
  baseline_cvr: 0.06, treatment_cvr_lift: 0.05,
  baseline_duration: 35.0, treatment_duration_lift: 0.05,
  enable_srm_bug: false, enable_segment_effect: true,
  experiment_type: "AB",
})

function getStatusLabel(s) {
  if (s === "finished") return "已完成"
  if (s === "running") return "运行中"
  return "已创建"
}

function handleBack() {
  selectedId.value = null
  experiment.value = null
}

async function handleRefresh() {
  refreshing.value = true
  try { await loadExperiments() } catch(e) {}
  refreshing.value = false
}

async function loadExperiments() {
  try {
    const data = await fetchExperiments()
    experiments.value = data.items || []
    totalExperiments.value = data.total || experiments.value.length
  } catch (e) { console.error("loadExperiments error:", e) }
}

async function selectExperiment(exp) {
  loading.value = true
  selectedId.value = exp.experiment_id
  experiment.value = null
  try {
    experiment.value = await getExperiment(exp.experiment_id)
  } catch (e) {
    console.error("getExperiment error:", e)
    experiment.value = exp
  } finally {
    loading.value = false
  }
}

async function createAndRun() {
  loading.value = true
  message.value = ""
  try {
    const payload = { ...form.value }
    const exp = await createExperiment(payload)
    selectedId.value = exp.experiment_id
    message.value = "已创建：" + exp.experiment_id
    await loadExperiments()
    try {
      experiment.value = await getExperiment(exp.experiment_id)
    } catch (e) {
      experiment.value = exp
    }
  } catch (err) {
    message.value = err?.response?.data?.detail || err.message || "请求失败"
  } finally {
    loading.value = false
  }
}

async function handleGenerateLargeData() {
  if (!selectedId.value) { message.value = "请先选择实验"; return }
  generatingLargeData.value = true
  try {
    const res = await generateLargeData(selectedId.value, largeDataUsers.value, largeDataBatch.value)
    dataVolume.value = res
    message.value = "已生成 " + res.events_created + " 条事件数据"
  } catch (e) {
    message.value = "大数据生成失败: " + e.message
  } finally {
    generatingLargeData.value = false
  }
}

async function handleQuickRun(experimentId) {
  loading.value = true
  try {
    await runExperiment(experimentId)
    selectedId.value = experimentId
    await loadExperiments()
    try {
      experiment.value = await getExperiment(experimentId)
    } catch (e) {}
  } finally {
    loading.value = false
  }
}

onMounted(() => {
  loadExperiments()
  setTimeout(initParticles, 300)
})

onBeforeUnmount(() => {
  if (particleAF) cancelAnimationFrame(particleAF)
})
</script>

<style>
* { box-sizing: border-box; }
html, body { margin: 0; padding: 0; background: #f8f9fc; color: #1f2937; font-family: "Inter", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; }
::-webkit-scrollbar { width: 6px; }
::-webkit-scrollbar-thumb { background: #d1d5db; border-radius: 3px; }
::-webkit-scrollbar-track { background: transparent; }
::selection { background: rgba(2,132,199,0.15); color: #1f2937; }
</style>

<style scoped>
.app-root { position: relative; min-height: 100vh; background: #f8f9fc; }
.ambient-bg { position: fixed; top: 0; left: 0; width: 100%; height: 100%; pointer-events: none; z-index: 0; overflow: hidden; }
.particle-canvas { position:absolute; top:0; left:0; width:100%; height:100%; pointer-events:none; }
.orb { position: absolute; border-radius: 50%; filter: blur(80px); }
.orb-1 { width: 400px; height: 400px; background: rgba(2,132,199,0.04); top: -100px; right: -100px; animation: orb-drift 20s ease-in-out infinite; }
.orb-2 { width: 500px; height: 500px; background: rgba(124,58,237,0.03); bottom: -200px; left: -100px; animation: orb-drift 25s ease-in-out infinite reverse; }
@keyframes orb-drift { 0%,100%{transform:translate(0,0) scale(1)} 33%{transform:translate(30px,-40px) scale(1.1)} 66%{transform:translate(-20px,30px) scale(0.9)} }
.grid-overlay { position: absolute; top:0; left:0; width:100%; height:100%; background-image: linear-gradient(rgba(2,132,199,0.03) 1px, transparent 1px), linear-gradient(90deg, rgba(2,132,199,0.03) 1px, transparent 1px); background-size: 60px 60px; }
.page { max-width: 1440px; margin: 0 auto; padding: 20px 28px; position: relative; z-index: 1; }
.topbar { display: flex; justify-content: space-between; align-items: center; gap: 20px; margin-bottom: 20px; padding: 16px 24px; border-radius: 16px; background: white; border: 1px solid #e5e7eb; box-shadow: 0 1px 4px rgba(0,0,0,0.04); }
.topbar-left { display: flex; align-items: center; gap: 12px; }
.logo { margin: 0; font-size: 24px; font-weight: 800; background: linear-gradient(135deg, #0284c7, #7c3aed); -webkit-background-clip: text; -webkit-text-fill-color: transparent; background-clip: text; letter-spacing: -0.5px; }
.version { color: #9ca3af; font-size: 12px; font-weight: 600; }
.tagline { color: #9ca3af; font-size: 14px; font-weight: 400; letter-spacing: 0.5px; }
.ghost-btn { background: #f3f4f6; border: 1px solid #d1d5db; color: #6b7280; border-radius: 10px; padding: 8px 16px; font-size: 13px; font-weight: 600; cursor: pointer; transition: 0.2s; }
.ghost-btn:hover { background: #e5e7eb; color: #374151; }
.nav-bar { display: flex; gap: 4px; margin-bottom: 24px; background: white; border-radius: 14px; padding: 4px; border: 1px solid #e5e7eb; box-shadow: 0 1px 4px rgba(0,0,0,0.04); }
.nav-bar button { flex: 1; border: 0; background: transparent; padding: 12px 16px; border-radius: 12px; font-weight: 700; font-size: 14px; color: #9ca3af; transition: 0.2s; cursor: pointer; letter-spacing: 1px; }
.nav-bar button.nav-active { background: #f0f9ff; color: #0284c7; }
.nav-bar button:hover:not(.nav-active) { color: #6b7280; background: #f9fafb; }
.nav-icon { margin-right: 6px; font-size: 11px; }
.layout { display: grid; grid-template-columns: 420px minmax(0, 1fr); gap: 24px; align-items: start; }
.sidebar { display: flex; flex-direction: column; gap: 24px; }
.sidebar-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px; }
.sidebar-header h2 { margin: 0; font-size: 15px; display: flex; align-items: center; gap: 8px; }
.accent-dot { display: inline-block; width: 8px; height: 8px; border-radius: 50%; background: #0284c7; box-shadow: 0 0 8px rgba(2,132,199,0.3); }
.card { background: white; border-radius: 20px; padding: 24px; border: 1px solid #e5e7eb; box-shadow: 0 1px 4px rgba(0,0,0,0.04); }
.card h2 { margin-top: 0; font-size: 15px; color: #6b7280; font-weight: 600; letter-spacing: 0.5px; }
.badge { background: #f0f9ff; color: #0284c7; border-radius: 999px; padding: 2px 10px; font-size: 12px; font-weight: 800; }
.experiment-item { display: flex; justify-content: space-between; align-items: center; gap: 8px; border: 1px solid #e5e7eb; border-radius: 14px; padding: 14px; margin-bottom: 8px; cursor: pointer; transition: 0.2s; background: white; }
.experiment-item:hover, .experiment-item.active { border-color: #0284c7; background: #f0f9ff; }
.experiment-item p { margin: 4px 0 0; color: #9ca3af; font-size: 12px; }
.sep { color: #d1d5db; margin: 0 3px; }
.exp-info { overflow: hidden; }
.exp-info strong { font-size: 14px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; display: block; color: #1f2937; }
.mini-btn { border: 0; background: #f0f9ff; color: #0284c7; border-radius: 8px; width: 30px; height: 30px; font-size: 14px; display: flex; align-items: center; justify-content: center; flex-shrink: 0; cursor: pointer; transition: 0.2s; }
.mini-btn:hover { background: #dbeafe; }
.check-mark { color: #059669; font-weight: 800; font-size: 16px; }
.status-dot { display: inline-block; width: 8px; height: 8px; border-radius: 50%; margin-right: 4px; }
.status-dot.finished { background: #059669; box-shadow: 0 0 6px rgba(5,150,105,0.4); }
.status-dot.running { background: #7c3aed; box-shadow: 0 0 6px rgba(124,58,237,0.4); }
.status-dot.created { background: #f59e0b; box-shadow: 0 0 6px rgba(245,158,11,0.4); }
.form-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }
label { display: flex; flex-direction: column; gap: 5px; font-size: 12px; font-weight: 600; color: #6b7280; letter-spacing: 0.5px; }
input, select, textarea { width: 100%; border: 1px solid #d1d5db; border-radius: 10px; padding: 8px 10px; background: #f9fafb; color: #1f2937; outline: none; font-size: 13px; transition: 0.2s; }
input:focus, select:focus, textarea:focus { border-color: #0284c7; box-shadow: 0 0 0 3px rgba(2,132,199,0.1); background: white; }
select option { background: white; color: #1f2937; }
.full { margin-top: 12px; }
.checks { display: flex; gap: 14px; margin: 14px 0; flex-wrap: wrap; }
.checks label { flex-direction: row; align-items: center; font-weight: 500; }
.checks input { width: auto; }
.primary { border: 0; border-radius: 12px; padding: 12px 16px; font-weight: 700; font-size: 14px; background: linear-gradient(135deg, #0284c7, #7c3aed); color: white; width: 100%; cursor: pointer; transition: 0.2s; letter-spacing: 0.5px; box-shadow: 0 2px 8px rgba(2,132,199,0.2); display: flex; align-items: center; justify-content: center; gap: 8px; }
.primary:hover { box-shadow: 0 4px 16px rgba(2,132,199,0.3); transform: translateY(-1px); }
.primary:disabled { opacity: 0.4; cursor: not-allowed; transform: none; box-shadow: none; }
.message { color: #0284c7; font-weight: 600; font-size: 13px; margin-top: 10px; }
.hint { color: #9ca3af; font-size: 11px; margin: 6px 0; }
.empty { color: #9ca3af; padding: 20px 0; text-align: center; font-size: 14px; }
.content { min-height: 600px; }
.placeholder { display: flex; align-items: center; justify-content: center; min-height: 600px; }
.empty-state { text-align: center; }
.empty-state .icon { font-size: 48px; margin-bottom: 12px; color: #d1d5db; }
.empty-state h2 { color: #9ca3af; margin: 0 0 8px; font-size: 20px; font-weight: 500; }
.empty-state p { color: #d1d5db; font-size: 14px; }
.loading-container { display: flex; flex-direction: column; align-items: center; justify-content: center; min-height: 600px; gap: 16px; }
.loading-text { color: #9ca3af; font-size: 14px; }
.spinner { display: inline-block; width: 14px; height: 14px; border: 2px solid rgba(255,255,255,0.3); border-top-color: white; border-radius: 50%; animation: spin 0.6s linear infinite; }
.spinner-large { display: inline-block; width: 40px; height: 40px; border: 3px solid #e5e7eb; border-top-color: #0284c7; border-radius: 50%; animation: spin 0.8s linear infinite; }
@keyframes spin { to { transform: rotate(360deg); } }
.data-volume-section { margin-top: 16px; padding-top: 16px; border-top: 1px solid #e5e7eb; }
.data-volume-section h3 { font-size: 14px; margin: 0 0 12px; display: flex; align-items: center; gap: 8px; color: #374151; }
.data-vol-row { display: flex; gap: 12px; align-items: flex-end; flex-wrap: wrap; }
.data-vol-row label { flex-direction: row; align-items: center; gap: 8px; font-size: 12px; }
.data-vol-row input { width: auto; }
.data-vol-info { margin-top: 8px; padding: 8px 12px; background: #f0f9ff; border-radius: 8px; font-size: 13px; color: #0369a1; }
</style>