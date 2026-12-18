<template>
  <div class="app-layout">
    <header class="app-header">
      <div class="header-left">
        <a href="/" class="logo">
          <span class="logo-icon">🌱</span>
          Smart Agriculture
        </a>
      </div>

      <div class="header-center">
        <nav class="nav-tabs" role="tablist" aria-label="Main navigation">
          <router-link
            v-for="tab in tabs"
            :key="tab.path"
            :to="tab.path"
            class="nav-tab"
            :class="{ active: $route.path.startsWith(tab.path) }"
            role="tab"
            :aria-selected="$route.path.startsWith(tab.path)"
          >
            <span class="nav-tab-icon">{{ tab.icon }}</span>
            <span class="nav-tab-label">{{ tab.label }}</span>
          </router-link>
        </nav>
      </div>

      <div class="header-right">
        <div class="connection-status" :class="{ connected: isConnected }" role="status" aria-live="polite">
          <span class="status-dot" aria-hidden="true"></span>
          <span>{{ isConnected ? 'Connected' : 'Disconnected' }}</span>
        </div>
        <div class="last-update" v-if="lastUpdate" aria-label="Last update time">
          Updated: {{ formatTime(lastUpdate) }}
        </div>
      </div>
    </header>

    <main class="app-main" role="main">
      <router-view />
    </main>
  </div>
</template>

<script setup>
import { ref, onMounted, onUnmounted } from 'vue'
import { useRoute } from 'vue-router'

const route = useRoute()
const isConnected = ref(false)
const lastUpdate = ref(null)
let ws = null

const tabs = [
  { path: '/', label: 'Dashboard', icon: '📊' },
  { path: '/fields', label: 'Fields', icon: '🌾' },
  { path: '/irrigation', label: 'Irrigation', icon: '💧' },
  { path: '/alerts', label: 'Alerts', icon: '⚠️' },
  { path: '/analytics', label: 'Analytics', icon: '📈' }
]

const formatTime = (date) => {
  return new Date(date).toLocaleTimeString()
}

const connectWebSocket = () => {
  const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:'
  const wsUrl = `${protocol}//${window.location.host}/ws`

  ws = new WebSocket(wsUrl)

  ws.onopen = () => {
    isConnected.value = true
    console.log('WebSocket connected')
  }

  ws.onmessage = (event) => {
    const data = JSON.parse(event.data)
    lastUpdate.value = new Date()

    // Handle different message types
    if (data.type === 'sensor_update') {
      console.log('Sensor update:', data)
    } else if (data.type === 'alert') {
      console.log('New alert:', data)
    } else if (data.type === 'irrigation_event') {
      console.log('Irrigation event:', data)
    }
  }

  ws.onclose = () => {
    isConnected.value = false
    console.log('WebSocket disconnected, reconnecting...')
    setTimeout(connectWebSocket, 5000)
  }

  ws.onerror = (error) => {
    console.error('WebSocket error:', error)
  }
}

onMounted(() => {
  connectWebSocket()
})

onUnmounted(() => {
  if (ws) {
    ws.close()
  }
})
</script>

<style scoped>
/* Component-specific overrides only */
.app-layout {
  min-height: 100vh;
}

/* Ensure header has proper z-index for sticky positioning */
.app-header {
  z-index: 100;
}

/* Responsive adjustments */
@media (max-width: 768px) {
  .header-center {
    order: 3;
    flex: 1 1 100%;
    justify-content: flex-start;
    margin-top: var(--space-sm);
  }

  .nav-tabs {
    overflow-x: auto;
    flex-wrap: nowrap;
    -webkit-overflow-scrolling: touch;
    padding-bottom: var(--space-xs);
    width: 100%;
  }

  .nav-tab {
    white-space: nowrap;
    flex-shrink: 0;
  }
}
</style>