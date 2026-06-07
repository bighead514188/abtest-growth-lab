<!--
  SampleSizeCalculator - Sample Size & Power Analysis

  Provides three calculation modes:
  - Estimate required sample size from MDE
  - Calculate MDE from available sample size
  - Compute achieved statistical power
  All using standard two-sided proportion test formulas.
-->

<template>
  <div class="sample-calc card">
    <h3>样本量估算</h3>
    <div class="mode-tabs">
      <button :class="mode === 'sample' ? 'mode-active' : ''" @click="mode = 'sample'">估算所需样本量</button>
      <button :class="mode === 'mde' ? 'mode-active' : ''" @click="mode = 'mde'">反推MDE</button>
      <button :class="mode === 'power' ? 'mode-active' : ''" @click="mode = 'power'">计算Power</button>
    </div>

    <div class="form-grid">
      <label>基线比率 <input v-model.number="params.baseline_rate" type="number" step="0.01" min="0.001" max="1" /></label>
      <label v-if="mode === 'sample'">MDE (绝对) <input v-model.number="params.mde" type="number" step="0.001" min="0.001" /></label>
      <label v-if="mode === 'mde' || mode === 'power'">样本量 <input v-model.number="params.sample_size" type="number" min="100" /></label>
      <label v-if="mode === 'power'">MDE <input v-model.number="params.mde" type="number" step="0.001" min="0.001" /></label>
      <label>α <input v-model.number="params.alpha" type="number" step="0.01" min="0.01" max="0.1" /></label>
      <label>Power <input v-model.number="params.power" type="number" step="0.05" min="0.5" max="0.99" /></label>
    </div>

    <button class="primary" @click="calculate" :disabled="loading" style="margin-top:12px">
      {{ loading ? '计算中...' : '计算' }}
    </button>

    <div v-if="result" class="result-box">
      <template v-if="mode === 'sample'">
        <div class="result-grid">
          <div class="stat-box"><span>对照组</span><strong>{{ result.required_control?.toLocaleString() }}</strong></div>
          <div class="stat-box"><span>实验组</span><strong>{{ result.required_treatment?.toLocaleString() }}</strong></div>
          <div class="stat-box"><span>总计</span><strong>{{ result.required_total?.toLocaleString() }}</strong></div>
          <div class="stat-box"><span>MDE (相对)</span><strong>{{ pct(result.mde_relative) }}</strong></div>
        </div>
      </template>
      <template v-if="mode === 'mde'">
        <div class="result-grid">
          <div class="stat-box"><span>MDE (绝对)</span><strong>{{ result.mde_absolute?.toFixed(6) }}</strong></div>
          <div class="stat-box"><span>MDE (相对)</span><strong>{{ pct(result.mde_relative) }}</strong></div>
          <div class="stat-box"><span>每组样本</span><strong>{{ result.per_group?.toLocaleString() }}</strong></div>
        </div>
      </template>
      <template v-if="mode === 'power'">
        <div class="result-grid">
          <div class="stat-box"><span>Achieved Power</span><strong>{{ pct(result.achieved_power) }}</strong></div>
          <div class="stat-box"><span>每组样本</span><strong>{{ result.per_group?.toLocaleString() }}</strong></div>
        </div>
      </template>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive } from 'vue'
import { estimateSampleSize, estimateMDE, powerAnalysis } from '../api/client.js'

const mode = ref('sample')
const loading = ref(false)
const result = ref(null)

const params = reactive({
  baseline_rate: 0.10,
  mde: 0.01,
  sample_size: 10000,
  alpha: 0.05,
  power: 0.80,
})

function pct(v) { return v != null ? (v * 100).toFixed(2) + '%' : 'N/A' }

async function calculate() {
  loading.value = true
  try {
    if (mode.value === 'sample') {
      result.value = await estimateSampleSize(params.baseline_rate, params.mde, params.alpha, params.power)
    } else if (mode.value === 'mde') {
      result.value = await estimateMDE(params.baseline_rate, params.sample_size, params.alpha, params.power)
    } else {
      result.value = await powerAnalysis(params.baseline_rate, params.sample_size, params.mde, params.alpha)
    }
  } catch (e) {
    console.error(e)
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.sample-calc { margin-bottom: 16px; }
.sample-calc h3 { margin: 0 0 12px; font-size: 16px; color: #1f2937; }
.mode-tabs { display: flex; gap: 3px; background: #e5e7eb; border-radius: 10px; padding: 3px; margin-bottom: 12px; }
.mode-tabs button { border: 0; padding: 7px 14px; border-radius: 8px; font-weight: 700; font-size: 12px; cursor: pointer; background: transparent; color: #6b7280; transition: all 0.2s; }
.mode-tabs button.mode-active { background: white; color: #0284c7; box-shadow: 0 1px 4px rgba(0,0,0,0.08); }
.form-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }
label { font-size: 12px; font-weight: 600; color: #6b7280; display: flex; flex-direction: column; gap: 4px; }
input { padding: 7px 10px; border: 1px solid #d1d5db; border-radius: 8px; font-size: 13px; background: #f9fafb; }
.primary { border: 0; border-radius: 10px; padding: 10px 16px; background: linear-gradient(135deg, #0284c7, #7c3aed); color: white; font-weight: 700; font-size: 14px; cursor: pointer; width: 100%; }
.primary:disabled { opacity: 0.4; cursor: not-allowed; }
.result-box { margin-top: 14px; padding: 14px; background: #f0f9ff; border: 1px solid #bae6fd; border-radius: 12px; }
.result-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }
.stat-box { text-align: center; }
.stat-box span { display: block; font-size: 11px; color: #6b7280; margin-bottom: 4px; }
.stat-box strong { font-size: 20px; color: #0284c7; }
</style>
