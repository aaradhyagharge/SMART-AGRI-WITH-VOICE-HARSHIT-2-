import { defineStore } from 'pinia'
import { api } from '../utils/api'

export const useDashboardStore = defineStore('dashboard', {
  state: () => ({
    summary: null,
    fieldSummaries: [],
    recentAlerts: [],
    systemStats: null,
    irrigationSummary: null,
    loading: false
  }),

  actions: {
    async fetchSummary() {
      this.loading = true
      try {
        const response = await api.get('/api/dashboard/summary')
        this.summary = response.data
        return response.data
      } catch (error) {
        console.error('Error fetching dashboard summary:', error)
        throw error
      } finally {
        this.loading = false
      }
    },

    async fetchFieldSummaries() {
      try {
        const response = await api.get('/api/dashboard/fields/summary')
        this.fieldSummaries = response.data
        return response.data
      } catch (error) {
        console.error('Error fetching field summaries:', error)
        throw error
      }
    },

    async fetchRecentAlerts(limit = 10) {
      try {
        const response = await api.get('/api/dashboard/alerts/recent', { params: { limit } })
        this.recentAlerts = response.data
        return response.data
      } catch (error) {
        console.error('Error fetching recent alerts:', error)
        throw error
      }
    },

    async fetchSystemStats() {
      try {
        const response = await api.get('/api/dashboard/stats/system')
        this.systemStats = response.data
        return response.data
      } catch (error) {
        console.error('Error fetching system stats:', error)
        throw error
      }
    },

    async fetchIrrigationSummary() {
      try {
        const response = await api.get('/api/dashboard/irrigation/summary')
        this.irrigationSummary = response.data
        return response.data
      } catch (error) {
        console.error('Error fetching irrigation summary:', error)
        throw error
      }
    },

    async fetchAll() {
      await Promise.all([
        this.fetchSummary(),
        this.fetchFieldSummaries(),
        this.fetchRecentAlerts(),
        this.fetchSystemStats(),
        this.fetchIrrigationSummary()
      ])
    }
  }
})