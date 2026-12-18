import { defineStore } from 'pinia'
import { api } from '../utils/api'

export const useAlertStore = defineStore('alerts', {
  state: () => ({
    alerts: [],
    stats: {
      critical: 0,
      warning: 0,
      info: 0,
      total: 0
    },
    loading: false
  }),

  actions: {
    async fetchAlerts(params = {}) {
      this.loading = true
      try {
        const response = await api.get('/api/alerts/', { params })
        this.alerts = response.data
        return response.data
      } catch (error) {
        console.error('Error fetching alerts:', error)
        throw error
      } finally {
        this.loading = false
      }
    },

    async fetchStats() {
      try {
        const response = await api.get('/api/alerts/stats/summary')
        this.stats = response.data
        return response.data
      } catch (error) {
        console.error('Error fetching alert stats:', error)
      }
    },

    async acknowledgeAlert(alertId) {
      try {
        const response = await api.post(`/api/alerts/${alertId}/acknowledge`)
        const index = this.alerts.findIndex(a => a.id === alertId)
        if (index !== -1) {
          this.alerts[index] = response.data
        }
        await this.fetchStats()
        return response.data
      } catch (error) {
        console.error('Error acknowledging alert:', error)
        throw error
      }
    },

    async resolveAlert(alertId) {
      try {
        const response = await api.post(`/api/alerts/${alertId}/resolve`)
        const index = this.alerts.findIndex(a => a.id === alertId)
        if (index !== -1) {
          this.alerts[index] = response.data
        }
        await this.fetchStats()
        return response.data
      } catch (error) {
        console.error('Error resolving alert:', error)
        throw error
      }
    },

    async bulkAcknowledge(alertIds) {
      try {
        const response = await api.post('/api/alerts/bulk/acknowledge', { alert_ids: alertIds })
        await this.fetchAlerts()
        await this.fetchStats()
        return response.data
      } catch (error) {
        console.error('Error bulk acknowledging alerts:', error)
        throw error
      }
    },

    async bulkResolve(alertIds) {
      try {
        const response = await api.post('/api/alerts/bulk/resolve', { alert_ids: alertIds })
        await this.fetchAlerts()
        await this.fetchStats()
        return response.data
      } catch (error) {
        console.error('Error bulk resolving alerts:', error)
        throw error
      }
    },

    async checkOfflineSensors() {
      try {
        const response = await api.post('/api/alerts/check/offline-sensors')
        await this.fetchAlerts()
        await this.fetchStats()
        return response.data
      } catch (error) {
        console.error('Error checking offline sensors:', error)
        throw error
      }
    }
  }
})