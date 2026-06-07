<!--
  CustomABTest - Custom Dataset Experiment

  Supports user-uploaded datasets (JSON, CSV, TXT) for custom A/B tests:
  - Dataset import and preview
  - Custom metric definition (Python or SQL)
  - Code editor with syntax support
  - Result visualization
-->

<template>
  <div class="custom-page">
    <div class="page-header">
      <h1>自定义AB实验</h1>
      <p>导入数据集，自定义多个指标（SQL/Python），创建个性化实验</p>
    </div>

    <div class="step-nav">
      <div :class="step >= 1 ? 'step-active' : ''" class="step-item">1. 导入数据集</div>
      <div :class="step >= 2 ? 'step-active' : ''" class="step-item">2. 自定义指标</div>
      <div :class="step >= 3 ? 'step-active' : ''" class="step-item">3. 创建实验</div>
    </div>

    <!-- ===== Step 1: Dataset Import ===== -->
    <section v-if="step === 1" class="card">
      <h2>导入数据集</h2>
      <p class="hint">支持 JSON、CSV、TXT 格式，可导入多个数据集</p>

      <div class="import-area">
        <div class="method-card">
          <h3>粘贴 JSON</h3>
          <textarea v-model="jsonInput" rows="5" placeholder='[{&quot;user_id&quot;:&quot;u1&quot;,&quot;clicked&quot;:1},...]'></textarea>
          <div class="action-row">
            <input v-model="newDsName" placeholder="数据集名称" class="name-input" />
            <button class="primary small" @click="importFromJson">导入JSON</button>
          </div>
        </div>
        <div class="method-card">
          <h3>上传文件</h3>
          <p class="hint">.csv .txt .json</p>
          <input type="file" accept=".csv,.txt,.json" @change="handleFileUpload" multiple />
          <div v-if="pendingFiles.length" class="file-preview">
            <div v-for="(pf, i) in pendingFiles" :key="i" class="file-item">
              <div class="file-info">
                <strong>{{ pf.name }}</strong>
                <span class="file-records">{{ pf.records }} 条记录</span>
                <div class="file-columns" v-if="pf.columns && pf.columns.length">
                  <span class="col-tag" v-for="col in pf.columns" :key="col">{{ col }}</span>
                </div>
              </div>
              <input v-model="pf.dsName" placeholder="数据集名称" class="name-input small" />
            </div>
            <button class="primary small" @click="confirmFileImports">确认导入全部</button>
          </div>
        </div>
      </div>

      <div v-if="datasets.length" class="dataset-section">
        <h3>已导入的数据集 ({{ datasets.length }})</h3>
        <div v-for="ds in datasets" :key="ds.id" class="dataset-item">
          <div class="ds-info">
            <strong>{{ ds.name }}</strong>
            <p>{{ ds.record_count }} 条记录 &middot; {{ ds.created_at?.slice(0, 10) }}</p>
          </div>
          <div class="ds-actions">
            <label class="ds-check">
              <input type="checkbox" :value="ds.id" v-model="selectedDsIds" /> 选用
            </label>
            <button class="mini-btn danger" @click="removeDataset(ds.id)">&times;</button>
          </div>
        </div>
      </div>

      <div class="action-row" style="margin-top:16px">
        <button class="primary" @click="step = 2" :disabled="!selectedDsIds.length">选用 {{ selectedDsIds.length }} 个数据集，下一步</button>
      </div>
    </section>

    <!-- ===== Step 2: Custom Metrics ===== -->
    <section v-if="step === 2" class="card">
      <h2>自定义指标</h2>
      <p class="hint">可定义多个指标，每个指标支持 Python 或 SQL 模式。定义后可在创建实验时选为主指标。</p>

      <div class="selected-ds-hint" v-if="selectedDatasets.length">
        已选数据集：<strong>{{ selectedDatasets.map(d => d.name).join(', ') }}</strong>
      </div>

      <div v-for="(metric, idx) in customMetrics" :key="idx" class="metric-block">
        <div class="metric-header">
          <input v-model="metric.name" placeholder="指标名称（如：自定义转化率）" class="metric-name-input" />
          <div class="metric-mode-tabs">
            <button :class="metric.mode === 'python' ? 'mode-active' : ''" @click="metric.mode = 'python'">Python</button>
            <button :class="metric.mode === 'sql' ? 'mode-active' : ''" @click="metric.mode = 'sql'">SQL</button>
          </div>
          <button class="mini-btn danger" @click="customMetrics.splice(idx, 1)" title="删除此指标">&times;</button>
        </div>

        <div v-if="metric.mode === 'python'" class="code-hint-box">
          <p><strong>说明：</strong> <code>data</code> 为所选数据集的合并数据（数组），编写 Python 代码，结果通过 <code>result</code> 变量输出一个数值。</p>
          <textarea v-model="metric.code" rows="5" class="code-editor" placeholder="# 示例：计算高活跃用户转化率\nactive_users = [r for r in data if r.get(&quot;active_level&quot;) == &quot;high&quot;]\nresult = sum(1 for r in active_users if r.get(&quot;converted&quot;)) / len(active_users) if active_users else 0" spellcheck="false"></textarea>
        </div>

        <div v-if="metric.mode === 'sql'" class="code-hint-box">
          <p><strong>说明：</strong> 直接写 SQL 查询（SELECT 语句），结果第一行第一列的值即为指标值。</p>
          <textarea v-model="metric.code" rows="5" class="code-editor" placeholder="SELECT COUNT(*) / (SELECT COUNT(*) FROM events WHERE clicked=1) AS cvr FROM events" spellcheck="false"></textarea>
          <p class="hint">注意：SQL 查询是对整个数据库执行，不局限于导入的数据集。表名参考 events、experiments 等。</p>
        </div>

        <div class="action-row">
          <button class="primary small" @click="runMetric(idx)" :disabled="!metric.name || !metric.code">计算此指标</button>
          <span v-if="metric.result !== null" class="metric-result">结果：<strong>{{ metric.result }}</strong></span>
          <span v-if="metric.error" class="error-text">{{ metric.error }}</span>
        </div>
      </div>

      <div class="action-row">
        <button class="ghost-btn" @click="addMetric" style="border:2px dashed #c7d2fe;border-radius:14px;padding:14px 24px;background:transparent;color:#7c3aed;font-weight:700;font-size:14px;cursor:pointer;width:100%;transition:all 0.2s">+ 添加指标</button>
      </div>

      <div v-if="customMetrics.length && customMetrics.some(m => m.result !== null)" class="metrics-summary">
        <h3>指标计算结果汇总</h3>
        <table class="mini-table">
          <thead><tr><th>指标名称</th><th>模式</th><th>计算结果</th><th>状态</th></tr></thead>
          <tbody>
            <tr v-for="(m, i) in customMetrics" :key="i">
              <td><strong>{{ m.name || '(未命名)' }}</strong></td>
              <td>{{ m.mode.toUpperCase() }}</td>
              <td>{{ m.result !== null ? m.result : '-' }}</td>
              <td><span :class="m.error ? 'tag danger' : m.result !== null ? 'tag ok' : 'tag muted'">{{ m.error ? '失败' : m.result !== null ? '成功' : '未计算' }}</span></td>
            </tr>
          </tbody>
        </table>
      </div>

      <!-- ML Model Section -->
      <div class="ml-section">
        <div class="ml-header">
          <h3>实验组 / 对照组方案（ML 模型）</h3>
          <span class="ml-badge">可选</span>
        </div>
        <p class="hint">编写 Python 代码构建两个模型作为实验方案。 <code>data</code> 为所选数据集，通过 <code>result</code> 输出字典。</p>
        <ul class="ml-guide">
          <li><strong>对照组方案（旧系统）</strong>：返回 <code>control_predictions</code>（array）</li>
          <li><strong>实验组方案（新系统）</strong>：返回 <code>treatment_predictions</code>（array）</li>
        </ul>

        <div class="code-hint-box">
          <textarea v-model="mlCode" rows="8" class="code-editor" placeholder="# 示例：新旧机器学习模型对比
import numpy as np
# 提取特征
X = np.array([[r.get(&apos;clicks&apos;,0), r.get(&apos;duration&apos;,0)] for r in data])
y = np.array([r.get(&apos;converted&apos;,0) for r in data])
# 对照组 - 旧模型
from sklearn.linear_model import LogisticRegression
old_model = LogisticRegression(C=1.0, max_iter=200).fit(X, y)
# 实验组 - 新模型（调优参数）
new_model = LogisticRegression(C=0.3, max_iter=500).fit(X, y)
result = {
    &quot;control_predictions&quot;: old_model.predict_proba(X)[:, 1].tolist(),
    &quot;treatment_predictions&quot;: new_model.predict_proba(X)[:, 1].tolist(),
    &quot;control_model&quot;: &quot;LR(C=1.0)&quot;,
    &quot;treatment_model&quot;: &quot;LR(C=0.3)&quot;
}" spellcheck="false"></textarea>
        </div>

        <div class="action-row">
          <button class="primary small" @click="runMLCode" :disabled="!mlCode.trim()">执行 ML 方案</button>
          <span v-if="mlResult !== null" :class="mlResult.success ? 'success-text' : 'error-text'">
            {{ mlResult.success ? &apos;执行成功&apos; : &apos;执行失败&apos; }}
          </span>
        </div>

        <div v-if="mlResult && mlResult.result" class="ml-output">
          <h4>预测结果预览</h4>
          <div class="ml-stats">
            <div class="ml-stat-box">
              <span>对照组方案</span>
              <strong>{{ mlResult.result.control_model || &apos;旧模型&apos; }}</strong>
              <p>{{ mlResult.result.control_predictions ? mlResult.result.control_predictions.length + &apos; 条预测&apos; : &apos;-&apos; }}</p>
            </div>
            <div class="ml-stat-box">
              <span>实验组方案</span>
              <strong>{{ mlResult.result.treatment_model || &apos;新模型&apos; }}</strong>
              <p>{{ mlResult.result.treatment_predictions ? mlResult.result.treatment_predictions.length + &apos; 条预测&apos; : &apos;-&apos; }}</p>
            </div>
          </div>
          <pre class="ml-preview">{{ JSON.stringify(mlResult.result, null, 2) }}</pre>
        </div>
        <div v-if="mlResult && mlResult.error" class="error-text">
          <pre>{{ mlResult.error }}</pre>
        </div>
      </div>

      <div class="action-row" style="margin-top:16px">
        <button class="primary" @click="step = 3" :disabled="!customMetrics.some(m => m.result !== null)">下一步：创建实验</button>
        <button class="ghost-btn" @click="step = 1">返回</button>
      </div>
    </section>

    <!-- ===== Step 3: Create Experiment ===== -->
    <section v-if="step === 3" class="card">
      <h2>创建实验</h2>

      <div class="form-grid">
        <label>实验名称 <input v-model="expForm.name" placeholder="自定义实验" /></label>
        <label>样本量 <input v-model.number="expForm.sample_size" type="number" min="1000" /></label>
        <label>实验类型
          <select v-model="expForm.experiment_type"><option value="AB">AB 实验</option><option value="AA">AA 实验</option></select>
        </label>
        <label>分流方式
          <select v-model="expForm.split_method"><option value="single_layer">单层分流</option><option value="orthogonal">正交分层</option></select>
        </label>
        <label>哈希算法
          <select v-model="expForm.hash_algorithm"><option value="md5">MD5</option><option value="sha1">SHA-1</option><option value="jdb">JDB</option><option value="murmur">MurmurHash3</option></select>
        </label>
        <label>主指标
          <select v-model="expForm.primary_metric">
            <optgroup label="系统内置指标">
              <option value="ctr">CTR 点击率</option>
              <option value="cvr">CVR 转化率</option>
              <option value="total_cvr">总转化率</option>
              <option value="avg_duration">人均停留时长</option>
              <option value="arpu">ARPU</option>
            </optgroup>
            <optgroup label="自定义指标">
              <option v-for="m in computedMetrics" :key="m.name" :value="'custom_' + m.name">{{ m.name }} ({{ m.result }})</option>
            </optgroup>
          </select>
        </label>
        <label>对照组比例 <input v-model.number="expForm.control_ratio" type="number" step="0.1" min="0.1" max="0.9" /></label>
        <label>实验组比例 <input v-model.number="expForm.treatment_ratio" type="number" step="0.1" min="0.1" max="0.9" /></label>
      </div>

      <div v-if="selectedDatasets.length" class="card dataset-summary">
        <h3>关联数据集: {{ selectedDatasets.map(d => d.name).join(', ') }}</h3>
      </div>
      <div v-if="computedMetrics.length" class="card metric-summary">
        <h3>自定义指标: {{ computedMetrics.map(m => m.name + '=' + m.result).join(', ') }}</h3>
      </div>

      <div class="action-row">
        <button class="primary" @click="createCustomExp" :disabled="!expForm.name">创建实验</button>
        <button class="ghost-btn" @click="step = 2">返回</button>
      </div>
      <div v-if="message" :class="message.includes('成功') ? 'success-text' : 'error-text'">{{ message }}</div>
    </section>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from "vue"
import { fetchDatasets, importDataset, deleteDataset as apiDeleteDataset, executeCode as apiExecuteCode, executeSql, createExperiment, getDataset } from "../api/client.js"

const mlCode = ref("")
const mlResult = ref(null)

const step = ref(1)
const jsonInput = ref("")
const newDsName = ref("")
const pendingFiles = ref([])
const datasets = ref([])
const selectedDsIds = ref([])
const message = ref("")

const customMetrics = ref([{ name: "", mode: "python", code: "", result: null, error: null }])

const expForm = ref({
  name: "", sample_size: 10000, experiment_type: "AB",
  split_method: "single_layer", hash_algorithm: "md5",
  primary_metric: "ctr", control_ratio: 0.5, treatment_ratio: 0.5
})

const selectedDatasets = computed(() =>
  datasets.value.filter(d => selectedDsIds.value.includes(d.id))
)

const computedMetrics = computed(() =>
  customMetrics.value.filter(m => m.result !== null && !m.error)
)

async function loadDatasets() {
  try { const res = await fetchDatasets(); datasets.value = res.datasets || [] } catch (e) { console.error(e) }
}

// ===== Dataset Import =====
function importFromJson() {
  try {
    const data = JSON.parse(jsonInput.value)
    if (!Array.isArray(data)) throw new Error("需要 JSON 数组")
    if (!newDsName.value.trim()) { message.value = "请输入数据集名称"; return }
    confirmImportData(newDsName.value.trim(), data)
    jsonInput.value = ""; newDsName.value = ""
  } catch (e) { message.value = "JSON 解析失败: " + e.message }
}

async function handleFileUpload(event) {
  const files = Array.from(event.target.files)
  pendingFiles.value = []
  for (const file of files) {
    try {
      const text = await file.text()
      const name = file.name.replace(/\.[^.]+$/, "")
      const records = parseFileContent(text, file.name)
      pendingFiles.value.push({ file, name, records, dsName: name, columns: Object.keys(records[0] || {}) })
    } catch (e) {
      message.value = file.name + " 解析失败: " + e.message
    }
  }
}

function parseFileContent(text, fileName) {
  const lines = text.split(/\r?\n/).filter(l => l.trim())
  if (lines.length < 2) throw new Error("行数不足")
  const sep = fileName.endsWith(".csv") ? "," : /[\t,;|\s]+/
  const headers = lines[0].split(sep).map(h => h.trim().toLowerCase())
  const records = []
  for (let i = 1; i < lines.length; i++) {
    const vals = lines[i].split(sep).map(v => v.trim())
    if (vals.length >= headers.length) {
      const row = {}
      headers.forEach((h, idx) => {
        const num = Number(vals[idx])
        row[h] = isNaN(num) ? vals[idx] : num
      })
      records.push(row)
    }
  }
  return records
}

async function confirmFileImports() {
  for (const pf of pendingFiles.value) {
    const name = pf.dsName || pf.name
    if (!name.trim()) continue
    await confirmImportData(name, pf.records)
  }
  pendingFiles.value = []
  await loadDatasets()
}

async function confirmImportData(name, data) {
  try {
    await importDataset({ name, data, format: "json" })
    message.value = "导入成功: " + name
  } catch (e) {
    message.value = "导入失败 " + name + ": " + (e.response?.data?.detail || e.message)
  }
}

async function removeDataset(id) {
  try { await apiDeleteDataset(id); selectedDsIds.value = selectedDsIds.value.filter(d => d !== id); await loadDatasets() }
  catch (e) { message.value = "删除失败: " + e.message }
}

// ===== Metrics =====
function addMetric() {
  customMetrics.value.push({ name: "", mode: "python", code: "", result: null, error: null })
}

async function runMetric(idx) {
  const metric = customMetrics.value[idx]
  metric.result = null; metric.error = null

  if (metric.mode === "python") {
    try {
      const payload = { code_type: "metric", code: metric.code }
      if (selectedDsIds.value.length) {
        const allData = []
        for (const dsId of selectedDsIds.value) {
          try {
            const ds = await getDataset(dsId)
            if (ds && ds.data) allData.push(...ds.data)
          } catch (e) { /* skip */ }
        }
        payload.dataset_id = selectedDsIds.value[0]
      }
      const res = await apiExecuteCode(payload)
      if (res.success) metric.result = res.result
      else metric.error = res.error
    } catch (e) { metric.error = e.message }
  } else {
    // SQL mode
    try {
      const res = await executeSql(metric.code)
      if (res.success) {
        if (Array.isArray(res.result) && res.result.length > 0) {
          const firstRow = res.result[0]
          const vals = Object.values(firstRow)
          metric.result = vals[0]
        } else {
          metric.error = "查询未返回数据"
        }
      } else {
        metric.error = res.error
      }
    } catch (e) { metric.error = e.message }
  }
}

async function runMLCode() {
  mlResult.value = null
  try {
    const payload = { code_type: "model_train", code: mlCode.value }
    if (selectedDsIds.value.length) payload.dataset_id = selectedDsIds.value[0]
    const res = await apiExecuteCode(payload)
    mlResult.value = res
  } catch (e) {
    mlResult.value = { success: false, error: e.message, result: null, execution_time_ms: 0 }
  }
}

async function createCustomExp() {
  message.value = ""
  try {
    const payload = { ...expForm.value }
    const exp = await createExperiment(payload)
    message.value = "创建成功! ID: " + exp.experiment_id
  } catch (e) {
    message.value = "创建失败: " + (e.response?.data?.detail || JSON.stringify(e.response?.data) || e.message)
  }
}

onMounted(loadDatasets)
</script>

<style scoped>
.custom-page { max-width: 960px; margin: 0 auto; padding: 0 0 40px; }
.page-header { margin-bottom: 24px; }
.page-header h1 { font-size: 26px; font-weight: 800; margin: 0 0 4px; color: #1f2937; background: linear-gradient(135deg, #0284c7, #7c3aed); -webkit-background-clip: text; -webkit-text-fill-color: transparent; background-clip: text; }
.page-header p { color: #6b7280; font-size: 14px; margin: 0; }

.step-nav { display: flex; gap: 4px; margin-bottom: 20px; background: white; border-radius: 14px; padding: 4px; border: 1px solid #e5e7eb; }
.step-item { flex: 1; text-align: center; padding: 10px 16px; border-radius: 12px; font-weight: 700; font-size: 14px; color: #9ca3af; }
.step-item.step-active { background: #f0f9ff; color: #0284c7; }

.card { background: white; border-radius: 20px; padding: 24px; margin-bottom: 20px; border: 1px solid #e5e7eb; box-shadow: 0 1px 4px rgba(0,0,0,0.04); }
.card h2 { margin: 0 0 16px; font-size: 18px; color: #1f2937; }
.card h3 { margin: 16px 0 10px; font-size: 15px; color: #374151; }
.hint { color: #9ca3af; font-size: 13px; margin: 4px 0 12px; }

.import-area { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; margin-bottom: 16px; }
.method-card { padding: 16px; border: 1px solid #e5e7eb; border-radius: 14px; background: #fafafa; }
.method-card h3 { margin: 0 0 8px; font-size: 14px; }
.method-card textarea { width: 100%; border: 1px solid #d1d5db; border-radius: 10px; padding: 8px 10px; font-family: monospace; font-size: 12px; background: white; color: #1f2937; }
.name-input { border: 1px solid #d1d5db; border-radius: 8px; padding: 6px 10px; font-size: 13px; flex: 1; }
.name-input.small { width: auto; max-width: 150px; }
.file-preview { margin-top: 8px; display: flex; flex-direction: column; gap: 8px; }
.file-item { display: flex; gap: 10px; align-items: flex-start; padding: 12px 14px; background: white; border-radius: 10px; border: 1px solid #e5e7eb; }
.file-info { flex: 1; }
.file-info strong { font-size: 14px; color: #1f2937; display: block; }
.file-records { font-size: 12px; color: #9ca3af; }
.file-columns { display: flex; flex-wrap: wrap; gap: 4px; margin-top: 6px; }
.col-tag { display: inline-flex; padding: 2px 8px; background: #f0f9ff; color: #0284c7; border: 1px solid #bae6fd; border-radius: 4px; font-size: 11px; font-weight: 600; }

.file-item span { flex: 1; }

.dataset-section { margin-top: 16px; }
.dataset-item { display: flex; justify-content: space-between; align-items: center; padding: 10px 14px; border: 1px solid #e5e7eb; border-radius: 10px; margin-bottom: 6px; }
.ds-info strong { font-size: 14px; color: #1f2937; }
.ds-info p { margin: 2px 0 0; font-size: 12px; color: #9ca3af; }
.ds-actions { display: flex; align-items: center; gap: 10px; }
.ds-check { display: flex; align-items: center; gap: 4px; font-size: 13px; font-weight: 500; color: #6b7280; cursor: pointer; }
.ds-check input { width: auto; }

.metric-block { margin-bottom: 24px; padding: 20px; border: 1px solid #e5e7eb; border-radius: 16px; background: linear-gradient(135deg, #fafafa, #f5f3ff); box-shadow: 0 2px 8px rgba(0,0,0,0.04); }
.metric-header { display: flex; gap: 10px; align-items: center; margin-bottom: 10px; }
.metric-name-input { flex: 1; border: 1px solid #d1d5db; border-radius: 8px; padding: 7px 10px; font-size: 14px; font-weight: 600; }
.metric-mode-tabs { display: flex; gap: 3px; background: linear-gradient(135deg, #e0e7ff, #f0f0ff); border-radius: 10px; padding: 3px; border: 1px solid #c7d2fe; }
.metric-mode-tabs button { border: 0; padding: 7px 20px; border-radius: 8px; font-weight: 700; font-size: 12px; cursor: pointer; background: transparent; color: #7c3aed; letter-spacing: 0.5px; transition: all 0.2s ease; }
.metric-mode-tabs button.mode-active { background: linear-gradient(135deg, #7c3aed, #0284c7); color: white; box-shadow: 0 2px 8px rgba(124,58,237,0.25); }
.metric-mode-tabs button:hover:not(.mode-active) { background: rgba(124,58,237,0.12); }

.code-hint-box { margin-bottom: 10px; }
.code-hint-box p { font-size: 13px; color: #6b7280; margin: 0 0 8px; }
.code-editor { width: 100%; font-family: "Consolas", "Courier New", monospace; font-size: 13px; background: #1f2937; color: #e5e7eb; border: 1px solid #374151; border-radius: 10px; padding: 12px; line-height: 1.5; resize: vertical; }
.code-editor::placeholder { color: #6b7280; }

.metric-result { font-size: 14px; color: #059669; }
.error-text { color: #dc2626; font-size: 13px; }

.metrics-summary { margin-top: 16px; }
.mini-table { width: 100%; border-collapse: collapse; font-size: 13px; }
.mini-table th { background: #f9fafb; color: #6b7280; padding: 8px 10px; text-align: left; border-bottom: 1px solid #e5e7eb; }
.mini-table td { padding: 8px 10px; border-bottom: 1px solid #e5e7eb; }
.tag { display: inline-flex; padding: 2px 8px; border-radius: 999px; font-size: 11px; font-weight: 800; }
.tag.ok { background: #dcfce7; color: #15803d; }
.tag.danger { background: #fef2f2; color: #b91c1c; }
.tag.muted { background: #f3f4f6; color: #9ca3af; }

.selected-ds-hint { background: #f0f9ff; border: 1px solid #bae6fd; border-radius: 10px; padding: 8px 14px; margin-bottom: 16px; font-size: 13px; color: #0369a1; }

.form-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }
label { display: flex; flex-direction: column; gap: 5px; font-size: 12px; font-weight: 600; color: #6b7280; }
input, select, textarea { width: 100%; border: 1px solid #d1d5db; border-radius: 10px; padding: 8px 10px; background: #f9fafb; color: #1f2937; outline: none; font-size: 13px; }
input:focus, select:focus { border-color: #0284c7; box-shadow: 0 0 0 3px rgba(2,132,199,0.1); background: white; }
select option { background: white; color: #1f2937; }

.action-row { display: flex; gap: 10px; align-items: center; margin: 8px 0; flex-wrap: wrap; }
.primary { border: 0; border-radius: 10px; padding: 10px 18px; background: linear-gradient(135deg, #0284c7, #7c3aed); color: white; font-weight: 700; font-size: 14px; cursor: pointer; }
.primary.small { padding: 7px 14px; font-size: 13px; }
.primary:disabled { opacity: 0.4; cursor: not-allowed; }
.ghost-btn { border: 1px solid #d1d5db; border-radius: 10px; padding: 8px 14px; background: white; font-weight: 600; cursor: pointer; font-size: 13px; color: #374151; }
.ghost-btn:hover { background: #f3f4f6; }
.mini-btn { border: 0; background: #f3f4f6; border-radius: 8px; width: 28px; height: 28px; font-size: 16px; display: flex; align-items: center; justify-content: center; cursor: pointer; }
.mini-btn.danger { color: #dc2626; }
.mini-btn:hover { background: #e5e7eb; }
.success-text { color: #059669; font-weight: 600; font-size: 13px; }
.error-text { color: #dc2626; font-weight: 600; font-size: 13px; }

.dataset-summary, .metric-summary { background: #f0f9ff; border-color: #bae6fd; margin-top: 12px; }
.dataset-summary h3, .metric-summary h3 { margin: 0; font-size: 14px; color: #0369a1; }

.ml-section { margin-top: 32px; padding-top: 24px; border-top: 2px solid #e5e7eb; }
.ml-header { display: flex; align-items: center; gap: 10px; margin-bottom: 8px; }
.ml-header h3 { margin: 0; font-size: 16px; color: #1f2937; }
.ml-badge { display: inline-flex; padding: 2px 10px; border-radius: 999px; font-size: 11px; font-weight: 800; background: #fef3c7; color: #92400e; }
.ml-guide { background: #fffbeb; border: 1px solid #fde68a; border-radius: 10px; padding: 12px 20px; margin: 8px 0 16px; list-style: none; }
.ml-guide li { font-size: 13px; color: #92400e; line-height: 1.8; }
.ml-guide li:before { content: ">"; margin-right: 8px; font-weight: 700; }
.ml-output { background: #f9fafb; border: 1px solid #e5e7eb; border-radius: 12px; padding: 16px; margin-top: 12px; }
.ml-output h4 { margin: 0 0 12px; font-size: 14px; color: #374151; }
.ml-stats { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; margin-bottom: 12px; }
.ml-stat-box { background: white; border: 1px solid #e5e7eb; border-radius: 10px; padding: 14px; text-align: center; }
.ml-stat-box span { display: block; font-size: 11px; color: #9ca3af; margin-bottom: 4px; }
.ml-stat-box strong { display: block; font-size: 15px; color: #1f2937; }
.ml-stat-box p { margin: 4px 0 0; font-size: 12px; color: #6b7280; }
.ml-preview { background: #1f2937; color: #e5e7eb; padding: 12px; border-radius: 8px; font-size: 11px; max-height: 200px; overflow: auto; }

</style>