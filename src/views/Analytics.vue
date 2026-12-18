<template>
  <div class="analytics-view">
    <div class="page-header">
      <h2>Analytics & Insights</h2>
      <p class="page-subtitle">Historical trends, predictions, and field comparisons</p>
    </div>

    <!-- Time Range Selector -->
    <div class="section">
      <div class="time-range-selector">
        <label>Time Range:</label>
        <select v-model="timeRange" @change="fetchData" class="range-select">
          <option value="24h">Last 24 Hours</option>
          <option value="7d">Last 7 Days</option>
          <option value="30d">Last 30 Days</option>
          <option value="90d">Last 90 Days</option>
        </select>
      </div>
    </div>

    <!-- Sensor Type Selector -->
    <div class="section">
      <div class="sensor-type-selector">
        <label>Parameter:</label>
        <div class="sensor-type-buttons">
          <button
            v-for="type in sensorTypes"
            :key="type"
            :class="['type-btn', { active: selectedSensorType === type }]"
            @click="selectedSensorType = type; fetchData()"
          >
            {{ formatSensorType(type) }}
          </button>
        </div>
      </div>
    </div>

    <!-- Field Comparison Charts -->
    <div class="section" v-if="comparisonData && comparisonData.length > 0">
      <h3>Field Comparison - {{ formatSensorType(selectedSensorType) }}</h3>
      <div class="charts-grid">
        <div class="chart-container">
          <canvas ref="comparisonChart" :id="'comparison-' + selectedSensorType"></canvas>
        </div>
      </div>
    </div>

    <!-- Time Series Charts per Field -->
    <div class="section" v-if="timeSeriesData && timeSeriesData.length > 0">
      <h3>Time Series - {{ formatSensorType(selectedSensorType) }}</h3>
      <div class="charts-grid">
        <div class="chart-container" v-for="fieldData in timeSeriesData" :key="fieldData.field_id">
          <h4>{{ fieldData.field_name || `Field ${fieldData.field_id}` }}</h4>
          <canvas :ref="el => { if (el) fieldCharts[fieldData.field_id] = el }" :id="'timeseries-' + fieldData.field_id"></canvas>
        </div>
      </div>
    </div>

    <!-- Historical Statistics -->
    <div class="section" v-if="historicalStats && historicalStats.length > 0">
      <h3>Historical Statistics</h3>
      <div class="stats-table-container">
        <table class="stats-table">
          <thead>
            <tr>
              <th>Field</th>
              <th>Count</th>
              <th>Mean</th>
              <th>Min</th>
              <th>Max</th>
              <th>Std Dev</th>
              <th>Trend</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="stat in historicalStats" :key="stat.field_id">
              <td>{{ stat.field_name || `Field ${stat.field_id}` }}</td>
              <td>{{ stat.count }}</td>
              <td>{{ stat.mean?.toFixed(2) }}</td>
              <td>{{ stat.min?.toFixed(2) }}</td>
              <td>{{ stat.max?.toFixed(2) }}</td>
              <td>{{ stat.std?.toFixed(2) }}</td>
              <td>
                <span class="trend-badge" :class="stat.trend > 0 ? 'positive' : stat.trend < 0 ? 'negative' : 'neutral'">
                  {{ stat.trend > 0 ? '↑' : stat.trend < 0 ? '↓' : '→' }} {{ Math.abs(stat.trend || 0).toFixed(2) }}
                </span>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <!-- Predictions -->
    <div class="section" v-if="predictions && predictions.length > 0">
      <h3>Soil Moisture Predictions (Next 24 Hours)</h3>
      <div class="predictions-grid">
        <div class="prediction-card" v-for="pred in predictions" :key="pred.field_id">
          <div class="prediction-header">
            <h4>{{ pred.field_name || `Field ${pred.field_id}` }}</h4>
            <span class="model-badge">{{ pred.model_type }}</span>
          </div>
          <div class="prediction-current">
            <span class="label">Current:</span>
            <span class="value">{{ pred.current_moisture?.toFixed(1) }}%</span>
          </div>
          <div class="prediction-chart">
            <canvas :ref="el => { if (el) predictionCharts[pred.field_id] = el }" :id="'prediction-' + pred.field_id"></canvas>
          </div>
          <div class="prediction-summary" v-if="pred.predictions && pred.predictions.length > 0">
            <div class="summary-item">
              <span class="label">Next 1h:</span>
              <span class="value">{{ pred.predictions[0]?.predicted_value?.toFixed(1) }}%</span>
            </div>
            <div class="summary-item">
              <span class="label">Next 6h:</span>
              <span class="value">{{ pred.predictions[5]?.predicted_value?.toFixed(1) }}%</span>
            </div>
            <div class="summary-item">
              <span class="label">Next 24h:</span>
              <span class="value">{{ pred.predictions[23]?.predicted_value?.toFixed(1) }}%</span>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- Crop Recommendations -->
    <div class="section" v-if="cropRecommendations && cropRecommendations.length > 0">
      <h3>Crop-Specific Recommendations</h3>
      <div class="recommendations-grid">
        <div class="recommendation-card" v-for="rec in cropRecommendations" :key="rec.id">
          <div class="rec-header">
            <h4>{{ rec.crop_name }}</h4>
            <span class="status-badge" :class="rec.is_active ? 'active' : 'inactive'">
              {{ rec.is_active ? 'Active' : 'Inactive' }}
            </span>
          </div>
          <div class="rec-details">
            <div class="detail-row">
              <span class="label">Growth Stage:</span>
              <span>{{ rec.growth_stage }}</span>
            </div>
            <div class="detail-row">
              <span class="label">Water Need:</span>
              <span>{{ rec.water_requirement_mm?.toFixed(1) }} mm</span>
            </div>
            <div class="detail-row">
              <span class="label">Irrigation Frequency:</span>
              <span>{{ rec.irrigation_frequency_days }} days</span>
            </div>
            <div class="detail-row">
              <span class="label">Optimal Moisture:</span>
              <span>{{ rec.optimal_soil_moisture_min }}% - {{ rec.optimal_soil_moisture_max }}%</span>
            </div>
            <div class="detail-row">
              <span class="label">Optimal Temp:</span>
              <span>{{ rec.optimal_temp_min }}°C - {{ rec.optimal_temp_max }}°C</span>
            </div>
            <div class="detail-row" v-if="rec.notes">
              <span class="label">Notes:</span>
              <span>{{ rec.notes }}</span>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- Loading State -->
    <div class="loading-overlay" v-if="loading">
      <div class="spinner"></div>
      <p>Loading analytics data...</p>
    </div>

    <!-- Empty State -->
    <div class="empty-state" v-if="!loading && (!comparisonData || comparisonData.length === 0)">
      <p>No analytics data available for the selected time range and sensor type.</p>
      <p class="hint">Ensure fields have sensors and readings to see analytics.</p>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, computed, watch, nextTick } from 'vue'
import { useAnalyticsStore } from '../stores/analytics'

const analyticsStore = useAnalyticsStore()

const loading = ref(false)
const timeRange = ref('7d')
const selectedSensorType = ref('soil_moisture')
const sensorTypes = ['soil_moisture', 'temperature', 'humidity', 'rainfall', 'ph', 'ec']
const comparisonData = ref([])
const timeSeriesData = ref([])
const historicalStats = ref([])
const predictions = ref([])
const cropRecommendations = ref([])
const fieldCharts = ref({})
const predictionCharts = ref({})
let comparisonChartInstance = null

const fetchData = async () => {
  loading.value = true
  try {
    await Promise.all([
      analyticsStore.fetchComparison(timeRange.value, selectedSensorType.value),
      analyticsStore.fetchTimeSeries(timeRange.value, selectedSensorType.value),
      analyticsStore.fetchHistoricalStats(timeRange.value, selectedSensorType.value),
      analyticsStore.fetchPredictions(),
      analyticsStore.fetchCropRecommendations()
    ])

    comparisonData.value = analyticsStore.comparisonData
    timeSeriesData.value = analyticsStore.timeSeriesData
    historicalStats.value = analyticsStore.historicalStats
    predictions.value = analyticsStore.predictions
    cropRecommendations.value = analyticsStore.cropRecommendations

    await nextTick()
    renderCharts()
  } catch (error) {
    console.error('Error fetching analytics data:', error)
  } finally {
    loading.value = false
  }
}

const renderCharts = () => {
  // Render comparison chart
  if (comparisonData.value.length > 0) {
    const ctx = document.getElementById(`comparison-${selectedSensorType.value}`)
    if (ctx) {
      renderComparisonChart(ctx)
    }
  }

  // Render time series charts
  timeSeriesData.value.forEach(fieldData => {
    const ctx = document.getElementById(`timeseries-${fieldData.field_id}`)
    if (ctx) {
      renderTimeSeriesChart(ctx, fieldData)
    }
  })

  // Render prediction charts
  predictions.value.forEach(pred => {
    const ctx = document.getElementById(`prediction-${pred.field_id}`)
    if (ctx) {
      renderPredictionChart(ctx, pred)
    }
  })
}

const renderComparisonChart = (ctx) => {
  if (comparisonChartInstance) {
    comparisonChartInstance.destroy()
  }

  const datasets = comparisonData.value.map((field, index) => ({
    label: field.field_name || `Field ${field.field_id}`,
    data: field.data.map(d => ({ x: d.timestamp, y: d.value })),
    borderColor: getColor(index),
    backgroundColor: getColor(index, 0.1),
    borderWidth: 2,
    fill: false,
    tension: 0.3,
    pointRadius: 0
  }))

  comparisonChartInstance = new Chart(ctx, {
    type: 'line',
    data: { datasets },
    options: getChartOptions('Time', getUnitLabel(selectedSensorType.value))
  })
}

const renderTimeSeriesChart = (ctx, fieldData) => {
  new Chart(ctx, {
    type: 'line',
    data: {
      datasets: [{
        label: fieldData.field_name || `Field ${fieldData.field_id}`,
        data: fieldData.data.map(d => ({ x: d.timestamp, y: d.value })),
        borderColor: '#2e7d32',
        backgroundColor: 'rgba(46, 125, 50, 0.1)',
        borderWidth: 2,
        fill: true,
        tension: 0.3,
        pointRadius: 0
      }]
    },
    options: getChartOptions('Time', getUnitLabel(selectedSensorType.value))
  })
}

const renderPredictionChart = (ctx, pred) => {
  if (!pred.predictions || pred.predictions.length === 0) return

  const historicalData = pred.predictions.slice(0, 5).map((p, i) => ({
    x: new Date(Date.now() - (5 - i) * 3600000),
    y: p.predicted_value
  }))

  const futureData = pred.predictions.map(p => ({
    x: new Date(p.timestamp),
    y: p.predicted_value
  }))

  new Chart(ctx, {
    type: 'line',
    data: {
      datasets: [
        {
          label: 'Predicted',
          data: futureData,
          borderColor: '#2e7d32',
          backgroundColor: 'rgba(46, 125, 50, 0.1)',
          borderWidth: 2,
          fill: true,
          tension: 0.3,
          pointRadius: 0
        }
      ]
    },
    options: getChartOptions('Time', 'Soil Moisture (%)')
  })
}

const getChartOptions = (xLabel, yLabel) => ({
  responsive: true,
  maintainAspectRatio: false,
  interaction: {
    mode: 'index',
    intersect: false
  },
  plugins: {
    legend: {
      display: true,
      position: 'top'
    },
    tooltip: {
      backgroundColor: 'rgba(0,0,0,0.8)',
      padding: 12,
      titleFont: { size: 13 },
      bodyFont: { size: 12 }
    }
  },
  scales: {
    x: {
      type: 'time',
      time: {
        tooltipFormat: 'MMM dd, HH:mm'
      },
      title: {
        display: true,
        text: xLabel
      },
      grid: {
        display: false
      }
    },
    y: {
      title: {
        display: true,
        text: yLabel
      },
      grid: {
        color: 'rgba(0,0,0,0.05)'
      }
    }
  }
})

const getColor = (index, alpha = 1) => {
  const colors = [
    [46, 125, 50],   // green
    [25, 118, 210],  // blue
    [211, 47, 47],   // red
    [245, 124, 0],   // orange
    [123, 31, 162],  // purple
    [0, 131, 143]    // teal
  ]
  const [r, g, b] = colors[index % colors.length]
  return `rgba(${r}, ${g}, ${b}, ${alpha})`
}

const getUnitLabel = (sensorType) => {
  const units = {
    soil_moisture: 'Soil Moisture (%)',
    temperature: 'Temperature (°C)',
    humidity: 'Humidity (%)',
    rainfall: 'Rainfall (mm)',
    ph: 'pH',
    ec: 'EC (dS/m)'
  }
  return units[sensorType] || sensorType
}

const formatSensorType = (type) => {
  return type.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase())
}

onMounted(async () => {
  // Wait for Chart.js to be available
  if (typeof Chart === 'undefined') {
    await import('chart.js/auto')
  }
  await fetchData()
})

watch(() => timeRange.value, () => {
  page.value = 1
  fetchData()
})
</script>

<style scoped>
.analytics-view {
  max-width: 1400px;
  margin: 0 auto;
}

.page-header {
  margin-bottom: 24px;
}

.page-header h2 {
  margin: 0 0 4px;
  font-size: 1.75rem;
  font-weight: 600;
  color: #1a1a2e;
}

.page-subtitle {
  margin: 0;
  color: #6b7280;
  font-size: 0.95rem;
}

.section {
  background: white;
  border-radius: 12px;
  padding: 20px;
  margin-bottom: 24px;
  box-shadow: 0 1px 3px rgba(0,0,0,0.05);
  border: 1px solid #e1e5e9;
}

.section h3 {
  margin: 0 0 16px;
  font-size: 1.1rem;
  font-weight: 600;
  color: #1a1a2e;
}

.section h4 {
  margin: 0 0 12px;
  font-size: 0.95rem;
  font-weight: 600;
  color: #374151;
}

.time-range-selector,
.sensor-type-selector {
  display: flex;
  align-items: center;
  gap: 12px;
}

.time-range-selector label,
.sensor-type-selector label {
  font-weight: 500;
  color: #374151;
  white-space: nowrap;
}

.range-select {
  padding: 10px 12px;
  border: 1px solid #d1d5db;
  border-radius: 8px;
  font-size: 0.875rem;
  min-width: 180px;
}

.sensor-type-buttons {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.type-btn {
  padding: 8px 16px;
  border: 1px solid #d1d5db;
  border-radius: 8px;
  background: white;
  font-size: 0.8rem;
  font-weight: 500;
  cursor: pointer;
  transition: all 0.2s;
  text-transform: capitalize;
}

.type-btn:hover {
  border-color: #2e7d32;
  color: #2e7d32;
}

.type-btn.active {
  background: #2e7d32;
  border-color: #2e7d32;
  color: white;
}

.charts-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(400px, 1fr));
  gap: 20px;
}

.chart-container {
  background: #fafafa;
  border-radius: 8px;
  padding: 16px;
  min-height: 300px;
}

.chart-container canvas {
  width: 100% !important;
  height: 280px !important;
}

.stats-table-container {
  overflow-x: auto;
}

.stats-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 0.8rem;
}

.stats-table th,
.stats-table td {
  padding: 10px 12px;
  text-align: left;
  border-bottom: 1px solid #e1e5e9;
}

.stats-table th {
  font-weight: 600;
  color: #6b7280;
  font-size: 0.7rem;
  text-transform: uppercase;
  letter-spacing: 0.5px;
  background: #fafafa;
}

.trend-badge {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 2px 8px;
  border-radius: 4px;
  font-size: 0.7rem;
  font-weight: 600;
}

.trend-badge.positive {
  background: #e8f5e9;
  color: #2e7d32;
}

.trend-badge.negative {
  background: #fef2f2;
  color: #ef4444;
}

.trend-badge.neutral {
  background: #f3f4f6;
  color: #6b7280;
}

.predictions-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
  gap: 16px;
}

.prediction-card {
  background: #fafafa;
  border-radius: 8px;
  padding: 16px;
  border: 1px solid #e1e5e9;
}

.prediction-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
}

.prediction-header h4 {
  margin: 0;
  font-size: 0.95rem;
}

.model-badge {
  background: #e3f2fd;
  color: #1976d2;
  padding: 2px 8px;
  border-radius: 4px;
  font-size: 0.65rem;
  font-weight: 600;
}

.prediction-current {
  display: flex;
  justify-content: space-between;
  padding: 8px 0;
  border-bottom: 1px solid #e1e5e9;
  margin-bottom: 12px;
}

.prediction-current .label {
  color: #6b7280;
  font-size: 0.8rem;
}

.prediction-current .value {
  font-weight: 600;
  font-size: 0.95rem;
}

.prediction-chart {
  height: 150px;
  margin-bottom: 12px;
}

.prediction-summary {
  display: flex;
  justify-content: space-between;
  gap: 12px;
}

.summary-item {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.summary-item .label {
  font-size: 0.65rem;
  color: #6b7280;
  text-transform: uppercase;
  letter-spacing: 0.5px;
}

.summary-item .value {
  font-weight: 600;
  font-size: 0.85rem;
}

.recommendations-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
  gap: 16px;
}

.recommendation-card {
  background: #fafafa;
  border-radius: 8px;
  padding: 16px;
  border: 1px solid #e1e5e9;
}

.rec-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
}

.rec-header h4 {
  margin: 0;
  font-size: 0.95rem;
}

.status-badge {
  padding: 2px 8px;
  border-radius: 4px;
  font-size: 0.65rem;
  font-weight: 600;
  text-transform: capitalize;
}

.status-badge.active {
  background: #e8f5e9;
  color: #2e7d32;
}

.status-badge.inactive {
  background: #f3f4f6;
  color: #6b7280;
}

.rec-details {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.detail-row {
  display: flex;
  justify-content: space-between;
  font-size: 0.8rem;
}

.detail-row .label {
  color: #6b7280;
}

.detail-row span:last-child {
  font-weight: 500;
  color: #1a1a2e;
}

.loading-overlay {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 60px 20px;
  color: #6b7280;
}

.spinner {
  width: 40px;
  height: 40px;
  border: 3px solid #e1e5e9;
  border-top-color: #2e7d32;
  border-radius: 50%;
  animation: spin 1s linear infinite;
  margin-bottom: 16px;
}

@keyframes spin {
  to { transform: rotate(360deg); }
}

.empty-state {
  text-align: center;
  padding: 60px 20px;
  color: #9ca3af;
}

.empty-state .hint {
  font-size: 0.875rem;
  margin-top: 8px;
  color: #bdc1c6;
}

@media (max-width: 768px) {
  .charts-grid {
    grid-template-columns: 1fr;
  }

  .sensor-type-buttons {
    justify-content: center;
  }

  .predictions-grid {
    grid-template-columns: 1fr;
  }
}
</style>