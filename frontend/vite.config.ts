import { defineConfig, loadEnv } from 'vite'
import react from '@vitejs/plugin-react'
export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, '.', '')
  return { cacheDir: env.SYNAPTIC_VITE_CACHE || 'node_modules/.vite', plugins: [react()], server: { port: 5173, strictPort: true, proxy: { '/api': env.SYNAPTIC_API_TARGET || 'http://127.0.0.1:8000' } } }
})
