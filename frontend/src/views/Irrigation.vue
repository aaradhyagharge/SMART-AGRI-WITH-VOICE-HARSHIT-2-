<template>
  <div class="irrigation-view">
    <div class="page-header">
      <h2>Irrigation Management</h2>
      <p class="page-subtitle">Monitor and schedule irrigation across all fields</p>
    </div>

    <!-- Water Requirement Cards -->
    <div class="section" v-if="waterRequirements.length > 0">
      <h3>Current Water Requirements</h3>
      <div class="requirements-grid">
        <div class="requirement-card" v-for="req in waterRequirements" :key="req.field_id">
          <div class="req-header">
            <div class="req-field">{{ req.field_name }}</div>
            <div class="req-crop">{{ req.crop_type }} • {{ req.growth_stage || 'Unknown stage' }}</div>
          </div>

          <div class="req-metrics">
            <div class="metric">
              <span class="metric-label">ETc (Crop ET)</span>
              <span class="metric-value">{{ req.etc.toFixed(2) }} mm/day</span>
            </div>
            <div class="metric">
              <span class="metric-label">Soil Moisture</span>
              <span class="metric-value" :class="getMoistureClass(req.current_soil_moisture)">
                {{ req.current_soil_moisture.toFixed(1) }}%
              </span>
            </div>
            <div class="metric">
              <span class="metric-label">Irrigation Needed</span>
              <span class="metric-value" :class="req.irrigation_requirement_mm > 0 ? 'warning' : 'optimal'">
                {{ req.irrigation_requirement_mm.toFixed(1) }} mm
              </span>
            </div>
            <div class="metric">
              <span class="metric-label">Interval</span>
              <span class="metric-value">{{ req.irrigation_interval_days }} days</span>
            </div>
          </div>

          <div class="req-recommendation">
            {{ req.recommendation }}
          </div>

          <div class="req-actions">
            <button class="btn btn-primary" @click="scheduleIrrigation(req.field_id, req.irrigation_requirement_mm)">
              <span class="btn-icon">💧</span> Schedule Irrigation
            </button>
            <button class="btn btn-secondary" @click="viewPrediction(req.field_id)">
              <span class="btn-icon">📈</span> View Prediction
            </button>
          </div>
        </div>
      </div>
    </div>

    <!-- Irrigation Events -->
    <div class="section">
      <div class="section-header">
        <h3>Recent Irrigation Events</h3>
        <button class="btn btn-secondary" @click="fetchEvents">
          <span class="btn-icon">🔄</span> Refresh
        </button>
      </div>

      <div class="table-container">
        <table class="data-table">
          <thead>
            <tr>
              <th>Field</th>
              <th>Type</th>
              <th>Water (mm)</th>
              <th>Duration (min)</th>
              <th>Trigger</th>
              <th>Status</th>
              <th>Started</th>
              <th>Completed</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="event in events" :key="event.id">
              <td>{{ event.field_name || `Field ${event.field_id}` }}</td>
              <td><span class="event-type">{{ event.event_type }}</span></td>
              <td>{{ event.water_amount_mm.toFixed(1) }}</td>
              <td>{{ event.duration_minutes || 'N/A' }}</td>
              <td>{{ event.trigger_reason || 'Manual' }}</td>
              <td>
                <span class="status-badge" :class="getStatusClass(event.status)">
                  {{ formatStatus(event.status) }}
                </span>
              </td>
              <td>{{ event.started_at ? formatDateTime(event.started_at) : 'N/A' }}</td>
              <td>{{ event.completed_at ? formatDateTime(event.completed_at) : 'N/A' }}</td>
              <td>
                <div class="action-buttons">
                  <button class="btn-icon" @click="viewEvent(event.id)" title="View">👁️</button>
                  <button class="btn-icon" v-if="event.status === 'pending' || event.status === 'in_progress'" @click="updateEventStatus(event.id, 'completed')" title="Mark Complete">✅</button>
                </div>
              </td>
            </tr>
          </tbody>
        </table>
      </div>

      <div class="empty-state" v-if="events.length === 0">
        <p>No irrigation events recorded yet.</p>
      </div>
    </div>

    <!-- Schedule Irrigation Modal -->
    <div class="modal-overlay" v-if="showScheduleModal" @click.self="closeScheduleModal">
      <div class="modal">
        <div class="modal-header">
          <h3>Schedule Irrigation</h3>
          <button class="modal-close" @click="closeScheduleModal">✕</button>
        </div>
        <form @submit.prevent="submitSchedule">
          <div class="form-group">
            <label>Field *</label>
            <select v-model="scheduleForm.field_id" required>
              <option value="" disabled>Select a field</option>
              <option v-for="field in fields" :key="field.id" :value="field.id">
                {{ field.name }} ({{ field.crop_type }})
              </option>
            </select>
          </div>

          <div class="form-grid">
            <div class="form-group">
              <label>Water Amount (mm) *</label>
              <input type="number" v-model.number="scheduleForm.water_amount_mm" step="0.1" min="0.1" required />
            </div>
            <div class="form-group">
              <label>Duration (minutes)</label>
              <input type="number" v-model.number="scheduleForm.duration_minutes" min="1" />
            </div>
          </div>

          <div class="form-group">
            <label>Trigger Reason</label>
            <select v-model="scheduleForm.trigger_reason">
              <option value="scheduled">Scheduled</option>
              <option value="manual">Manual</option>
              <option value="automatic">Automatic</option>
              <option value="prediction_based">Prediction Based</option>
            </select>
          </div>

          <div class="modal-actions">
            <button type="button" class="btn btn-secondary" @click="closeScheduleModal">Cancel</button>
            <button type="submit" class="btn btn-primary" :disabled="scheduling">
              {{ scheduling ? 'Scheduling...' : 'Schedule' }}
            </button>
          </div>
        </form>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, computed } from 'vue'
import { useRouter } from 'vue-router'
import { useFieldStore } from '../stores/fields'
import { useIrrigationStore } from '../stores/irrigation'

const router = useRouter()
const fieldStore = useFieldStore()
const irrigationStore = useIrrigationStore()

const fields = computed(() => fieldStore.fields)
const waterRequirements = computed(() => irrigationStore.waterRequirements)
const events = computed(() => irrigationStore.events)
const loading = ref(false)
const showScheduleModal = ref(false)
const scheduling = ref(false)

const scheduleForm = ref({
  field_id: null,
  water_amount_mm: 0,
  duration_minutes: null,
  trigger_reason: 'manual'
})

const fetchData = async () => {
  loading.value = true
  try {
    await Promise.all([
      fieldStore.fetchFields(),
      irrigationStore.fetchWaterRequirements(),
      irrigationStore.fetchEvents(),
      irrigationStore.fetchIrrigationSummary()
    ])
  } finally {
    loading.value = false
  }
}

const scheduleIrrigation = (fieldId, suggestedAmount) => {
  scheduleForm.value = {
    field_id: fieldId,
    water_amount_mm: suggestedAmount || 20,
    duration_minutes: null,
    trigger_reason: 'manual'
  }
  showScheduleModal.value = true
}

const closeScheduleModal = () => {
  showScheduleModal.value = false
  scheduleForm.value = {
    field_id: null,
    water_amount_mm: 0,
    duration_minutes: null,
    trigger_reason: 'scheduled'
  }
}

const submitSchedule = async () => {
  if (!scheduleForm.value.field_id || !scheduleForm.value.water_amount_mm) {
    alert('Please fill in required fields')
    return
  }

  scheduling.value = true
  try {
    await irrigationStore.scheduleIrrigation(scheduleForm.value)
    closeScheduleModal()
    await fetchData()
  } catch (error) {
    console.error('Error scheduling irrigation:', error)
    alert('Failed to schedule irrigation')
  } finally {
    scheduling.value = false
  }
}

const viewPrediction = (fieldId) => {
  router.push(`/fields/${fieldId}`)
}

const viewEvent = (eventId) => {
  // Could open a detail modal
}

const updateEventStatus = async (eventId, status) => {
  try {
    await irrigationStore.updateEvent(eventId, { status })
    await fetchData()
  } catch (error) {
    console.error('Error updating event:', error)
    alert('Failed to update event')
  }
}

const fetchEvents = async () => {
  await irrigationStore.fetchEvents()
}

const getStatusClass = (status) => {
  const classes = {
    'pending': 'warning',
    'in_progress': 'info',
    'completed': 'success',
    'failed': 'danger',
    'cancelled': 'default'
  }
  return classes[status] || 'default'
}

const formatStatus = (status) => {
  return status.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase())
}

const formatDateTime = (dateStr) => {
  if (!dateStr) return ''
  return new Date(dateStr).toLocaleString()
}

const getMoistureClass = (moisture) => {
  if (moisture < 20) return 'critical'
  if (moisture < 40) return 'warning'
  if (moisture > 80) return 'warning'
  return 'optimal'
}

onMounted(async () => {
  await fetchData()
})
</script>

<style scoped>
.irrigation-view {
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

.section-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
}

.section-header h3 {
  margin: 0;
  font-size: 1.125rem;
  font-weight: 600;
  color: #1a1a2e;
}

.requirements-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(350px, 1fr));
  gap: 16px;
}

.requirement-card {
  border: 1px solid #e1e5e9;
  border-radius: 10px;
  padding: 20px;
  background: #fafafa;
  transition: all 0.2s;
}

.requirement-card:hover {
  border-color: #2e7d32;
  background: white;
  box-shadow: 0 4px 12px rgba(46, 125, 50, 0.1);
}

.req-header {
  margin-bottom: 16px;
}

.req-field {
  font-weight: 600;
  font-size: 1rem;
  color: #1a1a2e;
}

.req-crop {
  font-size: 0.8rem;
  color: #6b7280;
}

.req-metrics {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 12px;
  margin-bottom: 16px;
}

.metric {
  padding: 10px;
  background: white;
  border-radius: 8px;
  border: 1px solid #e1e5e9;
}

.metric-label {
  display: block;
  font-size: 0.7rem;
  color: #9ca3af;
  text-transform: uppercase;
  letter-spacing: 0.5px;
  margin-bottom: 4px;
}

.metric-value {
  display: block;
  font-size: 1rem;
  font-weight: 600;
  color: #1a1a2e;
}

.metric-value.warning {
  color: #f59e0b;
}

.metric-value.critical {
  color: #ef4444;
}

.metric-value.optimal {
  color: #22c55e;
}

.req-recommendation {
  padding: 12px;
  background: #f0f9ff;
  border: 1px solid #bae6fd;
  border-radius: 8px;
  font-size: 0.85rem;
  color: #0369a1;
  margin-bottom: 16px;
}

.req-actions {
  display: flex;
  gap: 8px;
}

.table-container {
  overflow-x: auto;
}

.data-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 0.875rem;
}

.data-table th,
.data-table td {
  padding: 12px 16px;
  text-align: left;
  border-bottom: 1px solid #e1e5e9;
}

.data-table th {
  font-weight: 600;
  color: #6b7280;
  font-size: 0.75rem;
  text-transform: uppercase;
  letter-spacing: 0.5px;
  background: #fafafa;
}

.data-table tr:hover td {
  background: #fafafa;
}

.event-type {
  font-size: 0.75rem;
  padding: 2px 8px;
  border-radius: 4px;
  background: #e8f5e9;
  color: #2e7d32;
  font-weight: 500;
}

.status-badge {
  display: inline-flex;
  align-items: center;
  padding: 4px 10px;
  border-radius: 20px;
  font-size: 0.7rem;
  font-weight: 600;
  text-transform: uppercase;
}

.status-badge.success {
  background: #e8f5e9;
  color: #2e7d32;
}

.status-badge.warning {
  background: #fff3e0;
  color: #f59e0b;
}

.status-badge.info {
  background: #e3f2fd;
  color: #1976d2;
}

.status-badge.danger {
  background: #fef2f2;
  color: #ef4444;
}

.status-badge.default {
  background: #f5f5f5;
  color: #9ca3af;
}

.action-buttons {
  display: flex;
  gap: 8px;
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
  max-width: 500px;
  box-shadow: 0 20px 60px rgba(0,0,0,0.2);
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

.form-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 16px;
  margin-bottom: 16px;
}

.form-group {
  display: flex;
  flex-direction: column;
  gap: 6px;
  margin-bottom: 16px;
}

.form-group label {
  font-size: 0.8rem;
  font-weight: 500;
  color: #374151;
}

.form-group input,
.form-group select {
  padding: 10px 12px;
  border: 1px solid #d1d5db;
  border-radius: 8px;
  font-size: 0.875rem;
  transition: border-color 0.2s, box-shadow 0.2s;
}

.form-group input:focus,
.form-group select:focus {
  outline: none;
  border-color: #2e7d32;
  box-shadow: 0 0 0 3px rgba(46, 125, 50, 0.1);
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

.btn:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.btn-primary {
  background: #2e7d32;
  color: white;
}

.btn-primary:hover:not(:disabled) {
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
  .requirements-grid {
    grid-template-columns: 1fr;
  }

  .req-metrics {
    grid-template-columns: 1fr 1fr;
  }

  .form-grid {
    grid-template-columns: 1fr;
  }
}
</style>