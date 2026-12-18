import { defineStore } from 'pinia'
import { api } from '../utils/api'

export const useAnalyticsStore = defineStore('analytics', {
  state: () => ({
    comparisonData: [],
    timeSeriesData: [],
    historicalStats: [],
    predictions: [],
    cropRecommendations: [],
    loading: false
  }),

  actions: {
    async fetchComparison(timeRange = '7d', sensorType = 'soil_moisture') {
      this.loading = true
      try {
        const response = await api.get('/api/dashboard/comparison', {
          params: { time_range: timeRange, sensor_type: sensorType }
        })
        this.comparisonData = response.data
        return response.data
      } catch (error) {
        console.error('Error fetching comparison data:', error)
        throw error
      } finally {
        this.loading = false
      }
    },

    async fetchTimeSeries(timeRange = '7d', sensorType = 'soil_moisture') {
      this.loading = true
      try {
        const response = await api.get('/api/dashboard/time-series', {
          params: { time_range: timeRange, sensor_type: sensorType }
        })
        this.timeSeriesData = response.data
        return response.data
      } catch (error) {
        console.error('Error fetching time series data:', error)
        throw error
      } finally {
        this.loading = false
      }
    },

    async fetchHistoricalStats(timeRange = '7d', sensorType = 'soil_moisture') {
      this.loading = true
      try {
        const response = await api.get('/api/dashboard/historical-stats', {
          params: { time_range: timeRange, sensor_type: sensorType }
        })
        this.historicalStats = response.data
        return response.data
      } catch (error) {
        console.error('Error fetching historical stats:', error)
        throw error
      } finally {
        this.loading = false
      }
    },

    async fetchPredictions() {
      this.loading = true
      try {
        const response = await api.get('/api/dashboard/predictions')
        this.predictions = response.data
        return response.data
      } catch (error) {
        console.error('Error fetching predictions:', error)
        throw error
      } finally {
        this.loading = false
      }
    },

    async fetchCropRecommendations() {
      this.loading = true
      try {
        const response = await api.get('/api/dashboard/crop-recommendations')
        this.cropRecommendations = response.data
        return response.data
      } catch (error) {
        console.error('Error fetching crop recommendations:', error)
        throw error
      } finally {
        this.loading = false
      }
    }
  }
})