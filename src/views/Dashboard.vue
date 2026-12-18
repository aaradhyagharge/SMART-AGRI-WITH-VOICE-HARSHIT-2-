<template>
  <div class="dashboard-view">
    <div class="page-header">
      <h2>Dashboard</h2>
      <p class="page-subtitle">Overview of all fields and environmental conditions</p>
    </div>

    <!-- Stats Cards -->
    <div class="stats-grid">
      <div class="stat-card">
        <div class="stat-icon fields">🌾</div>
        <div class="stat-info">
          <span class="stat-value">{{ summary?.total_fields || 0 }}</span>
          <span class="stat-label">Active Fields</span>
        </div>
      </div>
      <div class="stat-card">
        <div class="stat-icon sensors">📡</div>
        <div class="stat-info">
          <span class="stat-value">{{ systemStats?.total_active_sensors || 0 }}</span>
          <span class="stat-label">Active Sensors</span>
        </div>
      </div>
      <div class="stat-card warning">
        <div class="stat-icon alerts">⚠️</div>
        <div class="stat-info">
          <span class="stat-value">{{ summary?.active_alerts || 0 }}</span>
          <span class="stat-label">Active Alerts</span>
        </div>
      </div>
      <div class="stat-card critical" v-if="summary && summary.active_alerts > 0">
        <div class="stat-icon critical-alerts">🔴</div>
        <div class="stat-info">
          <span class="stat-value">{{ systemStats?.critical_alerts || 0 }}</span>
          <span class="stat-label">Critical Alerts</span>
        </div>
      </div>
      <div class="stat-card">
        <div class="stat-icon irrigation">💧</div>
        <div class="stat-info">
          <span class="stat-value">{{ irrigationSummary?.pending_events || 0 }}</span>
          <span class="stat-label">Pending Irrigation</span>
        </div>
      </div>
    </div>

    <!-- Fields Grid -->
    <div class="section">
      <div class="section-header">
        <h3>Field Status</h3>
        <button class="btn btn-primary" @click="refreshDashboard" :disabled="loading">
          <span class="btn-icon" :class="{ spinning: loading }">🔄</span> Refresh
        </button>
      </div>

      <div class="fields-grid" v-if="fieldSummaries && fieldSummaries.length > 0">
        <div class="field-card" v-for="field in fieldSummaries" :key="field.field_id" @click="navigateToField(field.field_id)">
          <div class="field-header">
            <div class="field-name">{{ field.field_name }}</div>
            <div class="field-crop">{{ field.crop_type }}</div>
          </div>

          <div class="field-readings">
            <div class="reading-item" :class="getStatusClass(field.soil_moisture_status)">
              <span class="reading-label">Soil Moisture</span>
              <span class="reading-value">{{ field.latest_soil_moisture !== null ? field.latest_soil_moisture.toFixed(1) + '%' : 'N/A' }}</span>
              <span class="reading-status">{{ formatStatus(field.soil_moisture_status) }}</span>
            </div>
            <div class="reading-item" :class="getStatusClass(field.temperature_status)">
              <span class="reading-label">Temperature</span>
              <span class="reading-value">{{ field.latest_temperature !== null ? field.latest_temperature.toFixed(1) + '°C' : 'N/A' }}</span>
              <span class="reading-status">{{ formatStatus(field.temperature_status) }}</span>
            </div>
            <div class="reading-item" :class="getStatusClass(field.humidity_status)">
              <span class="reading-label">Humidity</span>
              <span class="reading-value">{{ field.latest_humidity !== null ? field.latest_humidity.toFixed(1) + '%' : 'N/A' }}</span>
              <span class="reading-status">{{ formatStatus(field.humidity_status) }}</span>
            </div>
            <div class="reading-item">
              <span class="reading-label">Rainfall</span>
              <span class="reading-value">{{ field.latest_rainfall !== null ? field.latest_rainfall.toFixed(1) + 'mm' : 'N/A' }}</span>
            </div>
          </div>

          <div class="field-footer">
            <span class="alert-badge" v-if="field.active_alerts > 0">
              ⚠️ {{ field.active_alerts }} alert(s)
            </span>
            <span class="last-irrigation" v-if="field.last_irrigation">
              💧 {{ formatDate(field.last_irrigation) }}
            </span>
          </div>
        </div>
      </div>

      <div class="empty-state" v-if="(!fieldSummaries || fieldSummaries.length === 0) && !loading">
        <p>No fields configured yet. <router-link to="/fields">Add your first field</router-link></p>
      </div>

      <div class="loading-state" v-if="loading && (!fieldSummaries || fieldSummaries.length === 0)">
        <div class="spinner"></div>
        <p>Loading field data...</p>
      </div>
    </div>

    <!-- Recent Alerts -->
    <div class="section" v-if="recentAlerts && recentAlerts.length > 0">
      <div class="section-header">
        <h3>Recent Alerts</h3>
        <router-link to="/alerts" class="btn btn-ghost btn-sm">View All</router-link>
      </div>
      <div class="alerts-list">
        <div class="alert-item" v-for="alert in recentAlerts.slice(0, 5)" :key="alert.id" :class="alert.severity">
          <div class="alert-info">
            <span class="alert-title">{{ alert.title }}</span>
            <span class="alert-message">{{ alert.message }}</span>
          </div>
          <div class="alert-meta">
            <span class="alert-severity" :class="alert.severity">{{ alert.severity }}</span>
            <span class="alert-time">{{ formatDateTime(alert.created_at) }}</span>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, computed } from 'vue'
import { useRouter } from 'vue-router'
import { useDashboardStore } from '../stores/dashboard'
import { useAlertStore } from '../stores/alerts'

const router = useRouter()
const dashboardStore = useDashboardStore()
const alertStore = useAlertStore()

const summary = computed(() => dashboardStore.summary)
const fieldSummaries = computed(() => dashboardStore.fieldSummaries)
const systemStats = computed(() => dashboardStore.systemStats)
const irrigationSummary = computed(() => dashboardStore.irrigationSummary)
const recentAlerts = computed(() => alertStore.alerts)

const loading = ref(false)

const navigateToField = (fieldId) => {
  router.push(`/fields/${fieldId}`)
}

const refreshDashboard = async () => {
  loading.value = true
  try {
    await Promise.all([
      dashboardStore.fetchAll(),
      alertStore.fetchAlerts({ limit: 10 })
    ])
  } finally {
    loading.value = false
  }
}

const getStatusClass = (status) => {
  if (!status) return ''
  if (status.includes('critical')) return 'critical'
  if (status.includes('low') || status.includes('high')) return 'warning'
  return 'optimal'
}

const formatStatus = (status) => {
  if (!status) return 'Unknown'
  return status.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase())
}

const formatDate = (dateStr) => {
  if (!dateStr) return ''
  const date = new Date(dateStr)
  return date.toLocaleDateString()
}

const formatDateTime = (dateStr) => {
  if (!dateStr) return ''
  const date = new Date(dateStr)
  return date.toLocaleString()
}

onMounted(async () => {
  await refreshDashboard()
})
</script>

<style scoped>
.dashboard-view {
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

.stats-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
  gap: 16px;
  margin-bottom: 24px;
}

.stat-card {
  background: white;
  border-radius: 12px;
  padding: 20px;
  display: flex;
  align-items: center;
  gap: 16px;
  box-shadow: 0 1px 3px rgba(0,0,0,0.05);
  border: 1px solid #e1e5e9;
  transition: transform 0.2s, box-shadow 0.2s;
}

.stat-card:hover {
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(0,0,0,0.1);
}

.stat-card.warning {
  border-left: 4px solid #f59e0b;
}

.stat-card.critical {
  border-left: 4px solid #ef4444;
}

.stat-icon {
  font-size: 2rem;
  width: 56px;
  height: 56px;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 12px;
  background: #e8f5e9;
}

.stat-card.warning .stat-icon {
  background: #fff3e0;
}

.stat-card.critical .stat-icon {
  background: #fef2f2;
}

.stat-value {
  display: block;
  font-size: 1.75rem;
  font-weight: 700;
  color: #1a1a2e;
  line-height: 1.2;
}

.stat-label {
  display: block;
  font-size: 0.875rem;
  color: #6b7280;
  margin-top: 2px;
}

.section {
  background: white;
  border-radius: 12px;
  padding: 20px;
  margin-bottom: 24px;
  box-shadow: 0 1px 3px rgba(0,0,0,0.05);
  border: 1px solid #e1e5e9;
}

.section-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 16px;
}

.section-header h3 {
  margin: 0;
  font-size: 1.125rem;
  font-weight: 600;
  color: #1a1a2e;
}

.fields-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(320px, 1fr));
  gap: 16px;
}

.field-card {
  border: 1px solid #e1e5e9;
  border-radius: 10px;
  padding: 16px;
  transition: all 0.2s;
  cursor: pointer;
  background: #fafafa;
}

.field-card:hover {
  border-color: #2e7d32;
  background: white;
  box-shadow: 0 4px 12px rgba(46, 125, 50, 0.1);
  transform: translateY(-2px);
}

.field-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 12px;
}

.field-name {
  font-weight: 600;
  font-size: 1rem;
  color: #1a1a2e;
}

.field-crop {
  font-size: 0.75rem;
  color: #6b7280;
  background: #e8f5e9;
  padding: 2px 8px;
  border-radius: 4px;
  text-transform: capitalize;
}

.field-readings {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 8px;
  margin-bottom: 12px;
}

.reading-item {
  padding: 10px;
  border-radius: 8px;
  background: white;
  border: 1px solid #e1e5e9;
}

.reading-item.warning {
  border-left: 3px solid #f59e0b;
}

.reading-item.critical {
  border-left: 3px solid #ef4444;
}

.reading-item.optimal {
  border-left: 3px solid #22c55e;
}

.reading-label {
  display: block;
  font-size: 0.7rem;
  color: #9ca3af;
  text-transform: uppercase;
  letter-spacing: 0.5px;
  margin-bottom: 4px;
}

.reading-value {
  display: block;
  font-size: 1rem;
  font-weight: 600;
  color: #1a1a2e;
}

.reading-status {
  display: block;
  font-size: 0.65rem;
  font-weight: 500;
  margin-top: 2px;
  text-transform: capitalize;
}

.reading-item.warning .reading-status {
  color: #f59e0b;
}

.reading-item.critical .reading-status {
  color: #ef4444;
}

.reading-item.optimal .reading-status {
  color: #22c55e;
}

.field-footer {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding-top: 12px;
  border-top: 1px solid #e1e5e9;
}

.alert-badge {
  font-size: 0.75rem;
  color: #f59e0b;
  font-weight: 500;
}

.last-irrigation {
  font-size: 0.75rem;
  color: #6b7280;
}

.empty-state {
  text-align: center;
  padding: 40px;
  color: #9ca3af;
}

.empty-state a {
  color: #2e7d32;
  font-weight: 500;
}

.loading-state {
  text-align: center;
  padding: 40px;
  color: #9ca3af;
}

.spinner {
  width: 40px;
  height: 40px;
  border: 3px solid #e1e5e9;
  border-top-color: #2e7d32;
  border-radius: 50%;
  animation: spin 1s linear infinite;
  margin: 0 auto 16px;
}

@keyframes spin {
  to { transform: rotate(360deg); }
}

.alerts-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.alert-item {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  padding: 12px;
  border-radius: 8px;
  background: #fafafa;
  border: 1px solid #e1e5e9;
  gap: 12px;
}

.alert-item.warning {
  border-left: 3px solid #f59e0b;
}

.alert-item.critical {
  border-left: 3px solid #ef4444;
}

.alert-item.info {
  border-left: 3px solid #3b82f6;
}

.alert-info {
  flex: 1;
}

.alert-title {
  display: block;
  font-weight: 500;
  color: #1a1a2e;
  margin-bottom: 2px;
}

.alert-message {
  display: block;
  font-size: 0.8rem;
  color: #6b7280;
}

.alert-meta {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 4px;
}

.alert-severity {
  font-size: 0.65rem;
  font-weight: 600;
  padding: 2px 8px;
  border-radius: 4px;
  text-transform: uppercase;
}

.alert-severity.critical {
  background: #fef2f2;
  color: #ef4444;
}

.alert-severity.warning {
  background: #fff3e0;
  color: #f59e0b;
}

.alert-severity.info {
  background: #eff6ff;
  color: #3b82f6;
}

.alert-time {
  font-size: 0.7rem;
  color: #9ca3af;
}

.btn {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 8px 16px;
  border-radius: 8px;
  font-weight: 500;
  font-size: 0.875rem;
  border: none;
  cursor: pointer;
  transition: all 0.2s;
}

.btn-primary {
  background: #2e7d32;
  color: white;
}

.btn-primary:hover:not(:disabled) {
  background: #256528;
}

.btn-primary:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.btn-ghost {
  background: transparent;
  color: #6b7280;
}

.btn-ghost:hover {
  background: #f3f4f6;
  color: #1a1a2e;
}

.btn-sm {
  padding: 6px 12px;
  font-size: 0.8rem;
}

.btn-icon {
  font-size: 0.875rem;
}

.btn-icon.spinning {
  animation: spin 1s linear infinite;
}

@media (max-width: 768px) {
  .stats-grid {
    grid-template-columns: 1fr 1fr;
  }

  .fields-grid {
    grid-template-columns: 1fr;
  }

  .field-readings {
    grid-template-columns: 1fr 1fr;
  }
}
</style>