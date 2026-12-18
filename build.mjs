import { cpSync, copyFileSync, mkdirSync, writeFileSync } from 'node:fs'

const origin = process.env.VITE_API_BASE_URL || 'https://intelligent-simplicity-production-030d2835.up.railway.app'
const url = new URL(origin.trim())
if (url.protocol !== 'https:' && !['localhost', '127.0.0.1'].includes(url.hostname)) {
  throw new Error('Use an HTTPS backend for SmartFarm')
}
mkdirSync('dist', { recursive: true })
copyFileSync('index.html', 'dist/index.html')
cpSync('static', 'dist/static', { recursive: true })
copyFileSync('node_modules/chart.js/dist/chart.umd.js', 'dist/chart.umd.js')
writeFileSync('dist/config.js', 'window.apiOrigin = ' + JSON.stringify(url.origin) + ';')
