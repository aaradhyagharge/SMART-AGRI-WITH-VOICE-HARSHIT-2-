import { defineStore } from 'pinia'
import { api } from '../utils/api'

export const useIrrigationStore = defineStore('irrigation', {
  state: () => ({
    events: [],
    waterRequirements: [],
    irrigationSummary: null,
    loading: false,
    totalCount: 0,
    page: 1,
    pageSize: 20
  }),

  actions: {
    async fetchEvents(params = {}) {
      this.loading = true
      try {
        const queryParams = {
          skip: (this.page - 1) * this.pageSize,
          limit: this.pageSize,
          ...params
        }
        const response = await api.get('/api/irrigation/events', { params: queryParams })
        this.events = response.data
        return response.data
      } catch (error) {
        console.error('Error fetching irrigation events:', error)
        throw error
      } finally {
        this.loading = false
      }
    },

    async fetchEvent(eventId) {
      try {
        const response = await api.get(`/api/irrigation/events/${eventId}`)
        return response.data
      } catch (error) {
        console.error('Error fetching irrigation event:', error)
        throw error
      }
    },

    async createEvent(eventData) {
      try {
        const response = await api.post('/api/irrigation/events', eventData)
        this.events.unshift(response.data)
        return response.data
      } catch (error) {
        console.error('Error creating irrigation event:', error)
        throw error
      }
    },

    async updateEvent(eventId, eventData) {
      try {
        const response = await api.put(`/api/irrigation/events/${eventId}`, eventData)
        const index = this.events.findIndex(e => e.id === eventId)
        if (index !== -1) {
          this.events[index] = response.data
        }
        return response.data
      } catch (error) {
        console.error('Error updating irrigation event:', error)
        throw error
      }
    },

    async deleteEvent(eventId) {
      try {
        await api.delete(`/api/irrigation/events/${eventId}`)
        this.events = this.events.filter(e => e.id !== eventId)
        return true
      } catch (error) {
        console.error('Error deleting irrigation event:', error)
        throw error
      }
    },

    async fetchWaterRequirements(fieldId = null) {
      try {
        const url = fieldId ? `/api/irrigation/water-requirement/${fieldId}` : '/api/irrigation/water-requirements'
        const response = await api.get(url)
        this.waterRequirements = response.data
        return response.data
      } catch (error) {
        console.error('Error fetching water requirements:', error)
        throw error
      }
    },

    async scheduleIrrigation(eventData) {
      try {
        const response = await api.post('/api/irrigation/events', eventData)
        this.events.unshift(response.data)
        return response.data
      } catch (error) {
        console.error('Error scheduling irrigation:', error)
        throw error
      }
    },

    async fetchIrrigationPredictions(fieldId, daysAhead = 7) {
      try {
        const response = await api.get(`/api/irrigation/predictions/${fieldId}`, {
          params: { days_ahead: daysAhead }
        })
        return response.data
      } catch (error) {
        console.error('Error fetching irrigation predictions:', error)
        throw error
      }
    },

    async fetchSchedules(fieldId, startDate, endDate) {
      try {
        const response = await api.get(`/api/irrigation/schedules/${fieldId}`, {
          params: { start_date: startDate, end_date: endDate }
        })
        return response.data
      } catch (error) {
        console.error('Error fetching irrigation schedules:', error)
        throw error
      }
    },

    async fetchIrrigationSummary() {
      try {
        const response = await api.get('/api/irrigation/summary')
        this.irrigationSummary = response.data
        return response.data
      } catch (error) {
        console.error('Error fetching irrigation summary:', error)
        throw error
      }
    },

    async fetchEfficiencyAnalysis(fieldId) {
      try {
        const response = await api.get(`/api/irrigation/efficiency/${fieldId}`)
        return response.data
      } catch (error) {
        console.error('Error fetching efficiency analysis:', error)
        throw error
      }
    },

    setPage(page) {
      this.page = page
    }
  }
})