<template>
  <div class="alerts-view">
    <div class="page-header">
      <h2>Alerts & Notifications</h2>
      <p class="page-subtitle">Monitor and manage system alerts</p>
    </div>

    <!-- Alert Stats -->
    <div class="stats-grid">
      <div class="stat-card" v-for="stat in alertStats" :key="stat.severity">
        <div class="stat-icon" :class="stat.severity">{{ stat.icon }}</div>
        <div class="stat-info">
          <span class="stat-value">{{ stat.count }}</span>
          <span class="stat-label">{{ stat.label }}</span>
        </div>
      </div>
    </div>

    <!-- Filters -->
    <div class="section filters-section">
      <div class="filters">
        <select v-model="filters.severity" class="filter-select" @change="fetchAlerts">
          <option value="">All Severities</option>
          <option value="critical">Critical</option>
          <option value="warning">Warning</option>
          <option value="info">Info</option>
        </select>
        <select v-model="filters.status" class="filter-select" @change="fetchAlerts">
          <option value="">All Status</option>
          <option value="active">Active (Unresolved)</option>
          <option value="resolved">Resolved</option>
          <option value="acknowledged">Acknowledged</option>
        </select>
        <input type="text" v-model="filters.search" placeholder="Search alerts..." class="filter-search" @input="debouncedSearch" />
        <button class="btn btn-secondary" @click="fetchAlerts">
          <span class="btn-icon">🔄</span> Refresh
        </button>
      </div>
    </div>

    <!-- Alerts Table -->
    <div class="section">
      <div class="table-container">
        <table class="data-table">
          <thead>
            <tr>
              <th>Severity</th>
              <th>Type</th>
              <th>Title</th>
              <th>Message</th>
              <th>Field</th>
              <th>Value</th>
              <th>Threshold</th>
              <th>Status</th>
              <th>Created</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="alert in alerts" :key="alert.id" :class="alert.severity">
              <td>
                <span class="severity-badge" :class="alert.severity">{{ alert.severity }}</span>
              </td>
              <td>{{ formatAlertType(alert.alert_type) }}</td>
              <td>
                <strong>{{ alert.title }}</strong>
              </td>
              <td>{{ alert.message }}</td>
              <td>{{ alert.field_name || `Field ${alert.field_id}` }}</td>
              <td>{{ alert.value !== null ? alert.value.toFixed(2) : 'N/A' }}</td>
              <td>{{ alert.threshold !== null ? alert.threshold.toFixed(2) : 'N/A' }}</td>
              <td>
                <span class="alert-status" :class="getAlertStatusClass(alert)">
                  {{ getAlertStatusText(alert) }}
                </span>
              </td>
              <td>{{ formatDateTime(alert.created_at) }}</td>
              <td>
                <div class="action-buttons">
                  <button class="btn-icon" @click="viewAlert(alert)" title="View Details">👁️</button>
                  <button class="btn-icon" v-if="!alert.is_acknowledged" @click="acknowledgeAlert(alert.id)" title="Acknowledge">✅</button>
                  <button class="btn-icon" v-if="!alert.is_resolved" @click="resolveAlert(alert.id)" title="Resolve">✓</button>
                </div>
              </td>
            </tr>
          </tbody>
        </table>
      </div>

      <div class="empty-state" v-if="alerts.length === 0">
        <p>No alerts found matching your criteria.</p>
      </div>

      <!-- Pagination -->
      <div class="pagination" v-if="totalPages > 1">
        <button class="btn btn-secondary" @click="changePage(page - 1)" :disabled="page <= 1">Previous</button>
        <span class="page-info">Page {{ page }} of {{ totalPages }} ({{ totalCount }} total)</span>
        <button class="btn btn-secondary" @click="changePage(page + 1)" :disabled="page >= totalPages">Next</button>
      </div>
    </div>

    <!-- Alert Detail Modal -->
    <div class="modal-overlay" v-if="showDetailModal" @click.self="closeDetailModal">
      <div class="modal modal-large">
        <div class="modal-header">
          <h3>{{ selectedAlert?.title }}</h3>
          <button class="modal-close" @click="closeDetailModal">✕</button>
        </div>
        <div class="modal-body" v-if="selectedAlert">
          <div class="detail-grid">
            <div class="detail-item">
              <label>Severity</label>
              <span class="severity-badge" :class="selectedAlert.severity">{{ selectedAlert.severity }}</span>
            </div>
            <div class="detail-item">
              <label>Type</label>
              <span>{{ formatAlertType(selectedAlert.alert_type) }}</span>
            </div>
            <div class="detail-item">
              <label>Field</label>
              <span>{{ selectedAlert.field_name || `Field ${selectedAlert.field_id}` }}</span>
            </div>
            <div class="detail-item">
              <label>Sensor</label>
              <span>{{ selectedAlert.sensor_id ? `Sensor ${selectedAlert.sensor_id}` : 'N/A' }}</span>
            </div>
            <div class="detail-item">
              <label>Triggered Value</label>
              <span>{{ selectedAlert.value !== null ? selectedAlert.value.toFixed(2) : 'N/A' }}</span>
            </div>
            <div class="detail-item">
              <label>Threshold</label>
              <span>{{ selectedAlert.threshold !== null ? selectedAlert.threshold.toFixed(2) : 'N/A' }}</span>
            </div>
            <div class="detail-item full-width">
              <label>Message</label>
              <p>{{ selectedAlert.message }}</p>
            </div>
            <div class="detail-item">
              <label>Status</label>
              <span>
                <span v-if="selectedAlert.is_resolved" class="status-badge success">Resolved</span>
                <span v-else-if="selectedAlert.is_acknowledged" class="status-badge warning">Acknowledged</span>
                <span v-else class="status-badge info">Active</span>
              </span>
            </div>
            <div class="detail-item">
              <label>Created</label>
              <span>{{ formatDateTime(selectedAlert.created_at) }}</span>
            </div>
            <div class="detail-item" v-if="selectedAlert.acknowledged_at">
              <label>Acknowledged</label>
              <span>{{ formatDateTime(selectedAlert.acknowledged_at) }} by {{ selectedAlert.acknowledged_by }}</span>
            </div>
            <div class="detail-item" v-if="selectedAlert.resolved_at">
              <label>Resolved</label>
              <span>{{ formatDateTime(selectedAlert.resolved_at) }}</span>
            </div>
          </div>
          <div class="modal-actions">
            <button class="btn btn-secondary" @click="closeDetailModal">Close</button>
            <button class="btn btn-primary" v-if="!selectedAlert.is_acknowledged" @click="acknowledgeAlert(selectedAlert.id); closeDetailModal()">
              Acknowledge
            </button>
            <button class="btn btn-primary" v-if="!selectedAlert.is_resolved" @click="resolveAlert(selectedAlert.id); closeDetailModal()">
              Resolve
            </button>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, computed, watch } from 'vue'
import { useAlertStore } from '../stores/alerts'

const alertStore = useAlertStore()

const alerts = computed(() => alertStore.alerts)
const alertStats = computed(() => alertStore.stats)
const loading = ref(false)
const filters = ref({
  severity: '',
  status: '',
  search: ''
})
const page = ref(1)
const pageSize = 20
const totalCount = ref(0)
const totalPages = computed(() => Math.ceil(totalCount.value / pageSize))
const showDetailModal = ref(false)
const selectedAlert = ref(null)
let searchTimeout = null

const fetchAlerts = async () => {
  loading.value = true
  try {
    const params = {
      severity: filters.value.severity || undefined,
      is_resolved: filters.value.status === 'active' ? false : filters.value.status === 'resolved' ? true : undefined,
      skip: (page.value - 1) * pageSize,
      limit: pageSize
    }
    await alertStore.fetchAlerts(params)
    // Note: In a real app, you'd get total count from the API
    totalCount.value = alertStore.alerts.length
  } catch (error) {
    console.error('Error fetching alerts:', error)
  } finally {
    loading.value = false
  }
}

const debouncedSearch = () => {
  clearTimeout(searchTimeout)
  searchTimeout = setTimeout(() => {
    page.value = 1
    fetchAlerts()
  }, 300)
}

const changePage = (newPage) => {
  if (newPage >= 1 && newPage <= totalPages.value) {
    page.value = newPage
    fetchAlerts()
  }
}

const viewAlert = (alert) => {
  selectedAlert.value = alert
  showDetailModal.value = true
}

const closeDetailModal = () => {
  showDetailModal.value = false
  selectedAlert.value = null
}

const acknowledgeAlert = async (alertId) => {
  try {
    await alertStore.acknowledgeAlert(alertId)
    await fetchAlerts()
  } catch (error) {
    console.error('Error acknowledging alert:', error)
    alert('Failed to acknowledge alert')
  }
}

const resolveAlert = async (alertId) => {
  try {
    await alertStore.resolveAlert(alertId)
    await fetchAlerts()
  } catch (error) {
    console.error('Error resolving alert:', error)
    alert('Failed to resolve alert')
  }
}

const formatAlertType = (type) => {
  return type.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase())
}

const getAlertStatusClass = (alert) => {
  if (alert.is_resolved) return 'success'
  if (alert.is_acknowledged) return 'warning'
  return 'info'
}

const getAlertStatusText = (alert) => {
  if (alert.is_resolved) return 'Resolved'
  if (alert.is_acknowledged) return 'Acknowledged'
  return 'Active'
}

const formatDateTime = (dateStr) => {
  if (!dateStr) return ''
  return new Date(dateStr).toLocaleString()
}

onMounted(async () => {
  await alertStore.fetchStats()
  await fetchAlerts()
})

watch(() => filters.value.severity, () => { page.value = 1; fetchAlerts() })
watch(() => filters.value.status, () => { page.value = 1; fetchAlerts() })
</script>

<style scoped>
.alerts-view {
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
  grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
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
}

.stat-icon {
  font-size: 1.75rem;
  width: 52px;
  height: 52px;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 10px;
}

.stat-icon.critical {
  background: #fef2f2;
}

.stat-icon.warning {
  background: #fff3e0;
}

.stat-icon.info {
  background: #eff6ff;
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

.filters {
  display: flex;
  gap: 12px;
  flex-wrap: wrap;
  align-items: center;
}

.filter-select {
  padding: 10px 12px;
  border: 1px solid #d1d5db;
  border-radius: 8px;
  font-size: 0.875rem;
  min-width: 150px;
}

.filter-search {
  padding: 10px 12px;
  border: 1px solid #d1d5db;
  border-radius: 8px;
  font-size: 0.875rem;
  flex: 1;
  min-width: 200px;
}

.table-container {
  overflow-x: auto;
}

.data-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 0.8rem;
}

.data-table th,
.data-table td {
  padding: 10px 12px;
  text-align: left;
  border-bottom: 1px solid #e1e5e9;
}

.data-table th {
  font-weight: 600;
  color: #6b7280;
  font-size: 0.7rem;
  text-transform: uppercase;
  letter-spacing: 0.5px;
  background: #fafafa;
}

.data-table tr.critical td {
  background: #fef2f2;
}

.data-table tr.warning td {
  background: #fffbf0;
}

.severity-badge {
  display: inline-flex;
  padding: 2px 8px;
  border-radius: 4px;
  font-size: 0.65rem;
  font-weight: 600;
  text-transform: uppercase;
}

.severity-badge.critical {
  background: #fef2f2;
  color: #ef4444;
}

.severity-badge.warning {
  background: #fff3e0;
  color: #f59e0b;
}

.severity-badge.info {
  background: #eff6ff;
  color: #3b82f6;
}

.alert-status {
  display: inline-flex;
  padding: 2px 8px;
  border-radius: 4px;
  font-size: 0.65rem;
  font-weight: 600;
  text-transform: capitalize;
}

.alert-status.success {
  background: #e8f5e9;
  color: #2e7d32;
}

.alert-status.warning {
  background: #fff3e0;
  color: #f59e0b;
}

.alert-status.info {
  background: #e3f2fd;
  color: #1976d2;
}

.action-buttons {
  display: flex;
  gap: 6px;
}

.btn-icon {
  background: none;
  border: none;
  cursor: pointer;
  padding: 6px;
  border-radius: 6px;
  font-size: 1rem;
  transition: background 0.2s;
}

.btn-icon:hover {
  background: #f3f4f6;
}

.empty-state {
  text-align: center;
  padding: 40px;
  color: #9ca3af;
}

.pagination {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 16px;
  margin-top: 16px;
  padding-top: 16px;
  border-top: 1px solid #e1e5e9;
}

.page-info {
  font-size: 0.875rem;
  color: #6b7280;
}

.modal-overlay {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.5);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 1000;
  padding: 20px;
}

.modal {
  background: white;
  border-radius: 12px;
  padding: 24px;
  width: 100%;
  max-width: 600px;
  max-height: 90vh;
  overflow-y: auto;
  box-shadow: 0 20px 60px rgba(0,0,0,0.2);
}

.modal-large {
  max-width: 800px;
}

.modal-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
}

.modal-header h3 {
  margin: 0;
  font-size: 1.25rem;
  font-weight: 600;
}

.modal-close {
  background: none;
  border: none;
  font-size: 1.25rem;
  cursor: pointer;
  color: #9ca3af;
  padding: 4px;
}

.detail-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 16px;
  margin-bottom: 20px;
}

.detail-item {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.detail-item.full-width {
  grid-column: 1 / -1;
}

.detail-item label {
  font-size: 0.7rem;
  font-weight: 600;
  color: #6b7280;
  text-transform: uppercase;
  letter-spacing: 0.5px;
}

.detail-item span {
  font-size: 0.875rem;
  color: #1a1a2e;
}

.detail-item p {
  margin: 0;
  font-size: 0.875rem;
  color: #1a1a2e;
  line-height: 1.5;
}

.modal-actions {
  display: flex;
  justify-content: flex-end;
  gap: 12px;
  padding-top: 16px;
  border-top: 1px solid #e1e5e9;
}

.btn {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 10px 20px;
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

.btn-primary:hover {
  background: #256528;
}

.btn-secondary {
  background: #f3f4f6;
  color: #374151;
}

.btn-secondary:hover {
  background: #e5e7eb;
}

@media (max-width: 768px) {
  .stats-grid {
    grid-template-columns: 1fr 1fr;
  }

  .filters {
    flex-direction: column;
    align-items: stretch;
  }

  .filter-select,
  .filter-search {
    width: 100%;
  }

  .detail-grid {
    grid-template-columns: 1fr;
  }
}
</style>