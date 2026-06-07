/**
 * ABTestLab API Client
 *
 * Axios-based HTTP client wrapping all backend REST endpoints.
 * Base URL defaults to http://127.0.0.1:8000.
 *
 * Sections:
 * - Experiment CRUD
 * - Assignment & events
 * - AA experiments
 * - Trigger analysis
 * - Time-slice & large data
 * - Dataset import/management
 * - Code execution (Python & SQL)
 * - Sample size estimation
 * - Daily trend & report
 */

﻿import axios from 'axios'

const api = axios.create({
  baseURL: 'http://127.0.0.1:8000',
  timeout: 60000
})

export async function fetchExperiments(page = 1, pageSize = 50) {
  const res = await api.get('/api/experiments', { params: { page, page_size: pageSize } })
  return res.data
}

export async function createExperiment(payload) {
  const res = await api.post('/api/experiments', payload)
  return res.data
}

export async function getExperiment(experimentId) {
  const res = await api.get(`/api/experiments/${experimentId}`)
  return res.data
}

export async function updateExperiment(experimentId, payload) {
  const res = await api.put(`/api/experiments/${experimentId}`, payload)
  return res.data
}

export async function deleteExperiment(experimentId) {
  const res = await api.delete(`/api/experiments/${experimentId}`)
  return res.data
}

export async function runExperiment(experimentId) {
  const res = await api.post(`/api/experiments/${experimentId}/run`)
  return res.data
}

export async function fetchResult(experimentId) {
  const res = await api.get(`/api/experiments/${experimentId}/result`)
  return res.data
}

export async function assignUser(experimentId, userId) {
  const res = await api.post('/api/assign', { experiment_id: experimentId, user_id: userId })
  return res.data
}

export async function assignMultiUser(userId, experiments, algorithm = "md5") {
  const res = await api.post('/api/assign-multi', { user_id: userId, experiments, algorithm })
  return res.data
}

export async function fetchAssignments(experimentId, limit = 200) {
  const res = await api.get(`/api/experiments/${experimentId}/assignments`, { params: { limit } })
  return res.data
}

export async function fetchAssignmentStats(experimentId) {
  const res = await api.get(`/api/experiments/${experimentId}/assignment-stats`)
  return res.data
}

export async function fetchEvents(experimentId, group = null, limit = 200) {
  const params = { limit }
  if (group) params.group = group
  const res = await api.get(`/api/experiments/${experimentId}/events`, { params })
  return res.data
}

export async function fetchEventSummary(experimentId) {
  const res = await api.get(`/api/experiments/${experimentId}/events/summary`)
  return res.data
}

// ── AA Experiment ───────────────────────────────────────────────
export async function runAASingle(experimentId) {
  const res = await api.post(`/api/experiments/${experimentId}/aa-run`)
  return res.data
}

export async function runAABatch(experimentId, numRuns = 10) {
  const res = await api.post(`/api/experiments/${experimentId}/aa-batch?num_runs=${numRuns}`)
  return res.data
}

export async function fetchAAResults(experimentId) {
  const res = await api.get(`/api/experiments/${experimentId}/aa-results`)
  return res.data
}

// ── Trigger Analysis ────────────────────────────────────────────
export async function runTriggerAnalysis(experimentId) {
  const res = await api.post(`/api/experiments/${experimentId}/trigger-analysis`)
  return res.data
}

export async function fetchTriggerAnalysis(experimentId) {
  const res = await api.get(`/api/experiments/${experimentId}/trigger-analysis`)
  return res.data
}

// ── Large Data ──────────────────────────────────────────────────
export async function generateLargeData(experimentId, totalUsers, batchSize = 10000) {
  const res = await api.post(`/api/experiments/${experimentId}/generate-large-data`, {
    experiment_id: experimentId,
    total_users: totalUsers,
    batch_size: batchSize
  })
  return res.data
}

export async function fetchDataVolume() {
  const res = await api.get('/api/stats/data-volume')
  return res.data
}

// ── Time Slice ──────────────────────────────────────────────────
export async function runTimeSlice(experimentId, slices = 5, totalDuration = 7, sliceDurations = [], triggerScopes = []) {
  const res = await api.post(`/api/experiments/${experimentId}/time-slice`, {slices: slices, total_duration: totalDuration, slice_durations: sliceDurations, trigger_scopes: triggerScopes})
  return res.data
}

// ── Trigger Conditions (Corrected) ─────────────────────────────
export async function fetchTriggerFields() {
  const res = await api.get('/api/trigger-fields')
  return res.data
}

export async function applyTriggers(experimentId, triggerGroups) {
  const res = await api.post(`/api/experiments/${experimentId}/apply-triggers`, triggerGroups)
  return res.data
}

// ── Dataset Import ──────────────────────────────────────────────
export async function importDataset(payload) {
  const res = await api.post('/api/datasets/import', payload)
  return res.data
}

export async function fetchDatasets() {
  const res = await api.get('/api/datasets')
  return res.data
}

export async function getDataset(datasetId) {
  const res = await api.get(`/api/datasets/${datasetId}`)
  return res.data
}

export async function deleteDataset(datasetId) {
  const res = await api.delete(`/api/datasets/${datasetId}`)
  return res.data
}

// ── Code Execution ──────────────────────────────────────────────
export async function executeCode(payload) {
  const res = await api.post('/api/code/execute', payload)
  return res.data
}

// SQL Execution
export async function executeSql(sql) {
  const res = await api.post('/api/code/execute-sql', { sql: sql })
  return res.data
}

// Sample size estimation
export async function estimateSampleSize(baselineRate, mde, alpha = 0.05, power = 0.80) {
  return (await api.post('/api/stats/sample-size', { baseline_rate: baselineRate, mde, alpha, power })).data
}

export async function estimateMDE(baselineRate, sampleSize, alpha = 0.05, power = 0.80) {
  return (await api.post('/api/stats/mde', { baseline_rate: baselineRate, sample_size: sampleSize, alpha, power })).data
}

export async function powerAnalysis(baselineRate, sampleSize, mde, alpha = 0.05) {
  return (await api.post('/api/stats/power', { baseline_rate: baselineRate, sample_size: sampleSize, mde, alpha })).data
}

// Daily trend
export async function generateDailyTrend(experimentId, numDays = 7) {
  return (await api.post(`/api/experiments/${experimentId}/daily-trend`, { experiment_id: experimentId, num_days: numDays })).data
}

export async function getDailyTrend(experimentId) {
  return (await api.get(`/api/experiments/${experimentId}/daily-trend`)).data
}

// Report
export async function generateReport(experimentId, options = {}) {
  return (await api.post(`/api/experiments/${experimentId}/report`, options)).data
}
