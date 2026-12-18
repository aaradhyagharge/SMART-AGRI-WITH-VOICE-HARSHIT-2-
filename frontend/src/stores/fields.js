import { defineStore } from 'pinia'
import { api } from '../utils/api'

export const useFieldStore = defineStore('fields', {
  state: () => ({
    fields: [],
    selectedField: null,
    fieldDetails: null,
    loading: false,
    totalCount: 0,
    page: 1,
    pageSize: 20
  }),

  actions: {
    async fetchFields(params = {}) {
      this.loading = true
      try {
        const queryParams = {
          skip: (this.page - 1) * this.pageSize,
          limit: this.pageSize,
          ...params
        }
        const response = await api.get('/api/fields/', { params: queryParams })
        this.fields = response.data
        return response.data
      } catch (error) {
        console.error('Error fetching fields:', error)
        throw error
      } finally {
        this.loading = false
      }
    },

    async fetchField(fieldId) {
      this.loading = true
      try {
        const response = await api.get(`/api/fields/${fieldId}`)
        this.selectedField = response.data
        return response.data
      } catch (error) {
        console.error('Error fetching field:', error)
        throw error
      } finally {
        this.loading = false
      }
    },

    async fetchFieldDetails(fieldId) {
      this.loading = true
      try {
        const response = await api.get(`/api/fields/${fieldId}/details`)
        this.fieldDetails = response.data
        return response.data
      } catch (error) {
        console.error('Error fetching field details:', error)
        throw error
      } finally {
        this.loading = false
      }
    },

    async createField(fieldData) {
      try {
        const response = await api.post('/api/fields/', fieldData)
        this.fields.unshift(response.data)
        return response.data
      } catch (error) {
        console.error('Error creating field:', error)
        throw error
      }
    },

    async updateField(fieldId, fieldData) {
      try {
        const response = await api.put(`/api/fields/${fieldId}`, fieldData)
        const index = this.fields.findIndex(f => f.id === fieldId)
        if (index !== -1) {
          this.fields[index] = response.data
        }
        if (this.selectedField?.id === fieldId) {
          this.selectedField = response.data
        }
        return response.data
      } catch (error) {
        console.error('Error updating field:', error)
        throw error
      }
    },

    async deleteField(fieldId) {
      try {
        await api.delete(`/api/fields/${fieldId}`)
        this.fields = this.fields.filter(f => f.id !== fieldId)
        return true
      } catch (error) {
        console.error('Error deleting field:', error)
        throw error
      }
    },

    async simulateReading(fieldId) {
      try {
        const response = await api.post(`/api/fields/${fieldId}/simulate-reading`)
        return response.data
      } catch (error) {
        console.error('Error simulating reading:', error)
        throw error
      }
    },

    setPage(page) {
      this.page = page
    }
  }
})