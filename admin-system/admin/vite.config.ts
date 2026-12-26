import vue from '@vitejs/plugin-vue2'
import { defineConfig, loadEnv } from 'vite'
import tailwindcss from 'tailwindcss'

export default defineConfig(({ mode }) => {
  const target = loadEnv(mode, process.cwd(), 'ADMIN_').ADMIN_API_TARGET || 'http://127.0.0.1:8001'
  const proxy = { '/api': { target, changeOrigin: true } }

  return {
    plugins: [vue()],
    css: { postcss: { plugins: [tailwindcss()] } },
    server: { host: '127.0.0.1', port: 5180, strictPort: true, proxy },
    preview: { host: '127.0.0.1', port: 4180, strictPort: true, proxy },
  }
})
