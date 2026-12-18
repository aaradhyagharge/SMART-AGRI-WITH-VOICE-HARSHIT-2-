<template>
  <div class="fields-view">
    <div class="page-header">
      <div>
        <h2>Fields</h2>
        <p class="page-subtitle">Manage and monitor your agricultural fields</p>
      </div>
      <button class="btn btn-primary" @click="showCreateModal = true">
        <span class="btn-icon">➕</span> Add Field
      </button>
    </div>

    <!-- Fields Table -->
    <div class="section">
      <div class="table-container">
        <table class="data-table">
          <thead>
            <tr>
              <th>Name</th>
              <th>Location</th>
              <th>Crop</th>
              <th>Area (ha)</th>
              <th>Soil Type</th>
              <th>Sensors</th>
              <th>Status</th>
              <th>Last Reading</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="field in fields" :key="field.id">
              <td>
                <div class="field-name-cell">
                  <strong>{{ field.name }}</strong>
                </div>
              </td>
              <td>{{ field.location }}</td>
              <td>
                <span class="crop-badge">{{ field.crop_type }}</span>
              </td>
              <td>{{ field.area_hectares ? field.area_hectares.toFixed(2) : 'N/A' }}</td>
              <td>{{ field.soil_type || 'Unknown' }}</td>
              <td>
                <span class="sensor-count">{{ field.sensors?.length || 0 }} sensors</span>
              </td>
              <td>
                <span class="status-badge" :class="field.is_active ? 'active' : 'inactive'">
                  {{ field.is_active ? 'Active' : 'Inactive' }}
                </span>
              </td>
              <td>{{ getLastReadingTime(field.id) }}</td>
              <td>
                <div class="action-buttons">
                  <button class="btn-icon" @click="viewField(field.id)" title="View Details">
                    👁️
                  </button>
                  <button class="btn-icon" @click="editField(field)" title="Edit">
                    ✏️
                  </button>
                  <button class="btn-icon danger" @click="deleteField(field.id)" title="Delete">
                    🗑️
                  </button>
                </div>
              </td>
            </tr>
          </tbody>
        </table>
      </div>

      <div class="empty-state" v-if="fields.length === 0 && !loading">
        <p>No fields configured yet. Click "Add Field" to get started.</p>
      </div>

      <div class="loading-state" v-if="loading && fields.length === 0">
        <div class="spinner"></div>
        <p>Loading fields...</p>
      </div>
    </div>

    <!-- Create/Edit Modal -->
    <div class="modal-overlay" v-if="showCreateModal" @click.self="closeModal">
      <div class="modal">
        <div class="modal-header">
          <h3>{{ editingField ? 'Edit Field' : 'Create New Field' }}</h3>
          <button class="modal-close" @click="closeModal">✕</button>
        </div>
        <form @submit.prevent="saveField">
          <div class="form-grid">
            <div class="form-group">
              <label>Field Name *</label>
              <input type="text" v-model="formData.name" required />
            </div>
            <div class="form-group">
              <label>Location *</label>
              <input type="text" v-model="formData.location" required />
            </div>
            <div class="form-group">
              <label>Crop Type</label>
              <select v-model="formData.crop_type">
                <option value="wheat">Wheat</option>
                <option value="rice">Rice</option>
                <option value="maize">Maize</option>
                <option value="soybean">Soybean</option>
                <option value="cotton">Cotton</option>
                <option value="tomato">Tomato</option>
                <option value="potato">Potato</option>
                <option value="onion">Onion</option>
                <option value="carrot">Carrot</option>
                <option value="lettuce">Lettuce</option>
              </select>
            </div>
            <div class="form-group">
              <label>Area (hectares)</label>
              <input type="number" v-model.number="formData.area_hectares" step="0.01" min="0" />
            </div>
            <div class="form-group">
              <label>Soil Type</label>
              <input type="text" v-model="formData.soil_type" />
            </div>
            <div class="form-group">
              <label>Latitude</label>
              <input type="number" v-model.number="formData.latitude" step="0.000001" />
            </div>
            <div class="form-group">
              <label>Longitude</label>
              <input type="number" v-model.number="formData.longitude" step="0.000001" />
            </div>
            <div class="form-group">
              <label>Planting Date</label>
              <input type="date" v-model="formData.planting_date" />
            </div>
            <div class="form-group">
              <label>Harvest Date</label>
              <input type="date" v-model="formData.harvest_date" />
            </div>
          </div>
          <div class="modal-actions">
            <button type="button" class="btn btn-secondary" @click="closeModal">Cancel</button>
            <button type="submit" class="btn btn-primary" :disabled="saving">
              {{ saving ? 'Saving...' : (editingField ? 'Update' : 'Create') }}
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

const router = useRouter()
const fieldStore = useFieldStore()

const fields = computed(() => fieldStore.fields)
const loading = ref(false)
const showCreateModal = ref(false)
const editingField = ref(null)
const saving = ref(false)

const formData = ref({
  name: '',
  location: '',
  crop_type: 'wheat',
  area_hectares: null,
  soil_type: '',
  latitude: null,
  longitude: null,
  planting_date: '',
  harvest_date: ''
})

const fetchFields = async () => {
  loading.value = true
  try {
    await fieldStore.fetchFields()
  } finally {
    loading.value = false
  }
}

const viewField = (fieldId) => {
  router.push(`/fields/${fieldId}`)
}

const editField = (field) => {
  editingField.value = field
  formData.value = {
    name: field.name,
    location: field.location,
    crop_type: field.crop_type,
    area_hectares: field.area_hectares,
    soil_type: field.soil_type || '',
    latitude: field.latitude,
    longitude: field.longitude,
    planting_date: field.planting_date ? field.planting_date.split('T')[0] : '',
    harvest_date: field.harvest_date ? field.harvest_date.split('T')[0] : ''
  }
  showCreateModal.value = true
}

const closeModal = () => {
  showCreateModal.value = false
  editingField.value = null
  resetForm()
}

const resetForm = () => {
  formData.value = {
    name: '',
    location: '',
    crop_type: 'wheat',
    area_hectares: null,
    soil_type: '',
    latitude: null,
    longitude: null,
    planting_date: '',
    harvest_date: ''
  }
}

const saveField = async () => {
  if (!formData.value.name || !formData.value.location) {
    alert('Please fill in required fields')
    return
  }

  saving.value = true
  try {
    if (editingField.value) {
      await fieldStore.updateField(editingField.value.id, formData.value)
    } else {
      await fieldStore.createField(formData.value)
    }
    closeModal()
    await fetchFields()
  } catch (error) {
    console.error('Error saving field:', error)
    alert('Failed to save field')
  } finally {
    saving.value = false
  }
}

const deleteField = async (fieldId) => {
  if (!confirm('Are you sure you want to delete this field? This will also delete all associated sensors and readings.')) {
    return
  }

  try {
    await fieldStore.deleteField(fieldId)
    await fetchFields()
  } catch (error) {
    console.error('Error deleting field:', error)
    alert('Failed to delete field')
  }
}

const getLastReadingTime = (fieldId) => {
  // This would come from the field summary or latest readings
  return 'N/A'
}

onMounted(async () => {
  await fetchFields()
})
</script>

<style scoped>
.fields-view {
  max-width: 1400px;
  margin: 0 auto;
}

.page-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 24px;
  gap: 16px;
  flex-wrap: wrap;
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
  box-shadow: 0 1px 3px rgba(0,0,0,0.05);
  border: 1px solid #e1e5e9;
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

.field-name-cell strong {
  color: #1a1a2e;
}

.crop-badge {
  background: #e8f5e9;
  color: #2e7d32;
  padding: 2px 8px;
  border-radius: 4px;
  font-size: 0.75rem;
  font-weight: 500;
  text-transform: capitalize;
}

.sensor-count {
  color: #6b7280;
  font-size: 0.8rem;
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

.status-badge.active {
  background: #e8f5e9;
  color: #2e7d32;
}

.status-badge.inactive {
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

.btn-icon.danger:hover {
  background: #fef2f2;
}

.empty-state {
  text-align: center;
  padding: 40px;
  color: #9ca3af;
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

.modal-close:hover {
  color: #1a1a2e;
}

.form-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 16px;
  margin-bottom: 20px;
}

.form-group {
  display: flex;
  flex-direction: column;
  gap: 6px;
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
  .form-grid {
    grid-template-columns: 1fr;
  }

  .data-table th,
  .data-table td {
    padding: 8px 12px;
  }
}
</style>