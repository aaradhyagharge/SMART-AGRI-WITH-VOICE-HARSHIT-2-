import { createRouter, createWebHistory } from 'vue-router'
import Dashboard from '../views/Dashboard.vue'
import Fields from '../views/Fields.vue'
import Irrigation from '../views/Irrigation.vue'
import Alerts from '../views/Alerts.vue'
import Analytics from '../views/Analytics.vue'

const routes = [
  { path: '/', component: Dashboard },
  { path: '/fields', component: Fields },
  { path: '/irrigation', component: Irrigation },
  { path: '/alerts', component: Alerts },
  { path: '/analytics', component: Analytics }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

export default router